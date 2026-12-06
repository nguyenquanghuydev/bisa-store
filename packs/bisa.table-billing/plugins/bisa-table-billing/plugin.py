"""Tính tiền bàn bida theo khung giờ. Thuần stdlib, chỉ đọc, không chạm mạng.

Hợp đồng với Bisa OS
--------------------
`register(ctx)` là toàn bộ hợp đồng. Handler nhận `(args: dict, ctx)` và trả về CHUỖI. Sai đầu
vào thì trả chuỗi bắt đầu bằng `ERROR:` chứ không ném exception, để trợ lý đọc được và tự sửa
tham số ở lượt sau.

Chỗ hay tính sai ngoài quầy
---------------------------
1. **Ca chơi vắt qua hai khung giá.** Khách vào 16:30, ra 18:15, mà 17:00 là lúc lên giá giờ
   vàng. Tính cả ca theo giá lúc vào hay lúc ra đều sai. Tool chia từng phút vào đúng khung của
   nó rồi mới cộng.
2. **Qua nửa đêm.** Vào 22:00 ra 01:30 thì giờ ra NHỎ HƠN giờ vào. Chỉ đưa giờ (không ngày) mà
   giờ ra <= giờ vào thì hiểu là sang ngày hôm sau.
3. **Làm tròn phút.** Nhiều club tính theo block (5, 10, 15 phút). Phần phút làm tròn thêm vào
   được tính theo giá của khung lúc khách RA, vì đó là phút cuối cùng khách giữ bàn.
4. **Giảm giá thành viên** thường chỉ áp vào tiền giờ, không áp vào đồ uống. Mặc định là vậy,
   muốn áp cả hoá đơn thì truyền `giam_gia_ap_dung: "tat_ca"`.
"""
from __future__ import annotations

import json
import math
import re
from datetime import datetime, timedelta

PHUT_NGAY = 24 * 60
MAX_PHUT = 48 * 60  # một ca dài hơn 48 giờ gần như chắc chắn là nhập nhầm ngày

_GIO_RE = re.compile(r"^\s*(\d{1,2})[:hH](\d{2})(?::\d{2})?\s*$")


def _so(v, ten, mac_dinh=None):
    """Đọc một số. Chấp "50.000" và "50000" vì người ta dán từ bảng giá ra là có dấu chấm."""
    if v is None or v == "":
        return mac_dinh, None
    try:
        if isinstance(v, str):
            v = v.replace(".", "").replace(",", ".").replace("đ", "").strip()
        return float(v), None
    except (TypeError, ValueError):
        return None, f"ERROR: '{ten}' phải là số."


def _phut_trong_ngay(s, ten):
    """'17:00' hoặc '17h00' -> 1020. Trả (phút, lỗi)."""
    m = _GIO_RE.match(str(s or ""))
    if not m:
        return None, f"ERROR: '{ten}' phải có dạng HH:MM, ví dụ 17:00."
    h, p = int(m.group(1)), int(m.group(2))
    if h == 24 and p == 0:
        return PHUT_NGAY, None
    if h > 23 or p > 59:
        return None, f"ERROR: '{ten}' = {s!r} không phải giờ hợp lệ."
    return h * 60 + p, None


def _thoi_diem(s, ten):
    """Trả (datetime hoặc None, phút trong ngày hoặc None, lỗi).

    Nhận 'HH:MM' (chỉ giờ) hoặc kèm ngày: 'YYYY-MM-DD HH:MM', 'YYYY-MM-DDTHH:MM', 'DD/MM/YYYY HH:MM'."""
    s = str(s or "").strip()
    if not s:
        return None, None, f"ERROR: thiếu '{ten}'."
    if _GIO_RE.match(s):
        p, loi = _phut_trong_ngay(s, ten)
        return None, p, loi
    for dang in ("%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S",
                 "%d/%m/%Y %H:%M", "%d/%m/%Y %H:%M:%S"):
        try:
            return datetime.strptime(s, dang), None, None
        except ValueError:
            continue
    return None, None, (f"ERROR: '{ten}' = {s!r} không đọc được. Dùng HH:MM, "
                        "hoặc YYYY-MM-DD HH:MM, hoặc DD/MM/YYYY HH:MM.")


def _hh_mm(phut):
    phut %= PHUT_NGAY
    return f"{phut // 60:02d}:{phut % 60:02d}"


def _doc_bang_gia(raw):
    """Chuẩn hoá bảng giá. Trả (danh sách khung, lỗi)."""
    if raw in (None, "", []):
        return [], None
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except ValueError:
            return None, "ERROR: 'bang_gia' phải là danh sách JSON các khung {tu, den, gia_gio}."
    if not isinstance(raw, list):
        return None, "ERROR: 'bang_gia' phải là danh sách các khung {tu, den, gia_gio}."
    ra = []
    for i, k in enumerate(raw[:24]):
        if not isinstance(k, dict):
            return None, f"ERROR: khung thứ {i + 1} trong 'bang_gia' phải là object."
        tu, loi = _phut_trong_ngay(k.get("tu"), f"bang_gia[{i}].tu")
        if loi:
            return None, loi
        den, loi = _phut_trong_ngay(k.get("den"), f"bang_gia[{i}].den")
        if loi:
            return None, loi
        gia, loi = _so(k.get("gia_gio"), f"bang_gia[{i}].gia_gio")
        if loi:
            return None, loi
        if gia is None or gia < 0:
            return None, f"ERROR: khung thứ {i + 1} thiếu 'gia_gio' hoặc giá âm."
        ten = str(k.get("ten") or f"{_hh_mm(tu)}-{_hh_mm(den)}")[:40]
        ra.append({"ten": ten, "tu": tu % PHUT_NGAY, "den": den, "gia_gio": gia})
    return ra, None


def _trong_khung(tod, k):
    tu, den = k["tu"], k["den"]
    if den == PHUT_NGAY:
        den = 0 if tu else PHUT_NGAY
    if tu == den or (tu == 0 and den == PHUT_NGAY):
        return True  # cả ngày
    if tu < den:
        return tu <= tod < den
    return tod >= tu or tod < den  # khung vắt qua nửa đêm, ví dụ 22:00-06:00


def _vnd(x):
    """150000 -> '150.000đ', cách viết tiền quen thuộc ngoài quầy."""
    return f"{x:,.0f}".replace(",", ".") + "đ"


def _lam_tron_tien(x, buoc, kieu):
    if not buoc or buoc <= 0:
        return x
    if kieu == "len":
        return math.ceil(x / buoc - 1e-9) * buoc
    if kieu == "xuong":
        return math.floor(x / buoc + 1e-9) * buoc
    return math.floor(x / buoc + 0.5) * buoc


def tinh(args, ctx=None):
    args = args or {}

    # 1. Thời gian chơi
    dt_vao, p_vao, loi = _thoi_diem(args.get("gio_vao"), "gio_vao")
    if loi:
        return loi
    dt_ra, p_ra, loi = _thoi_diem(args.get("gio_ra"), "gio_ra")
    if loi:
        return loi
    if (dt_vao is None) != (dt_ra is None):
        return "ERROR: 'gio_vao' và 'gio_ra' phải cùng kiểu: cùng chỉ có giờ, hoặc cùng có ngày."
    if dt_vao is not None:
        tong_phut = int((dt_ra - dt_vao).total_seconds() // 60)
        if tong_phut <= 0:
            return "ERROR: 'gio_ra' phải sau 'gio_vao'."
        bat_dau = dt_vao.hour * 60 + dt_vao.minute
    else:
        p_vao %= PHUT_NGAY
        p_ra %= PHUT_NGAY
        tong_phut = (p_ra - p_vao) % PHUT_NGAY or PHUT_NGAY  # ra <= vào nghĩa là sang hôm sau
        bat_dau = p_vao
    if tong_phut > MAX_PHUT:
        return f"ERROR: ca chơi dài {tong_phut // 60} giờ, quá 48 giờ. Kiểm lại ngày giờ vào ra."

    # 2. Bảng giá
    bang, loi = _doc_bang_gia(args.get("bang_gia"))
    if loi:
        return loi
    gia_mac_dinh, loi = _so(args.get("gia_gio"), "gia_gio")
    if loi:
        return loi
    if not bang and gia_mac_dinh is None:
        return "ERROR: cần 'gia_gio' (một giá cho mọi giờ) hoặc 'bang_gia' (giá theo khung giờ)."

    # 3. Quy tắc làm tròn và giảm giá
    block, loi = _so(args.get("lam_tron_phut"), "lam_tron_phut", 0)
    if loi:
        return loi
    toi_thieu, loi = _so(args.get("phut_toi_thieu"), "phut_toi_thieu", 0)
    if loi:
        return loi
    giam, loi = _so(args.get("giam_gia"), "giam_gia", 0)
    if loi:
        return loi
    if not 0 <= giam <= 100:
        return "ERROR: 'giam_gia' là phần trăm từ 0 đến 100."
    ap_dung = str(args.get("giam_gia_ap_dung") or "gio")
    if ap_dung not in ("gio", "tat_ca"):
        return "ERROR: 'giam_gia_ap_dung' là 'gio' hoặc 'tat_ca'."
    dich_vu, loi = _so(args.get("tien_dich_vu"), "tien_dich_vu", 0)
    if loi:
        return loi
    buoc_tien, loi = _so(args.get("lam_tron_tien"), "lam_tron_tien", 1000)
    if loi:
        return loi
    kieu_tron = str(args.get("kieu_lam_tron") or "gan_nhat")
    if kieu_tron not in ("gan_nhat", "len", "xuong"):
        return "ERROR: 'kieu_lam_tron' là 'gan_nhat', 'len' hoặc 'xuong'."

    phut_tinh = tong_phut
    if block and block > 0:
        phut_tinh = int(math.ceil(phut_tinh / block) * block)
    phut_tinh = max(phut_tinh, int(toi_thieu or 0))

    # 4. Chia từng phút vào khung của nó. Phút làm tròn thêm tính theo khung của phút cuối.
    mac_dinh = {"ten": "Giá chung", "tu": 0, "den": PHUT_NGAY, "gia_gio": gia_mac_dinh}
    dem = {}       # vị trí khung -> số phút
    doan = []      # các đoạn liên tiếp, để hiện cho khách: [khung, phút bắt đầu, số phút]
    thieu = []
    for i in range(phut_tinh):
        tod = (bat_dau + min(i, tong_phut - 1)) % PHUT_NGAY
        vi_tri = next((j for j, k in enumerate(bang) if _trong_khung(tod, k)), None)
        if vi_tri is None:
            if gia_mac_dinh is None:
                thieu.append(tod)
                continue
            vi_tri = -1
        dem[vi_tri] = dem.get(vi_tri, 0) + 1
        if doan and doan[-1][0] == vi_tri:
            doan[-1][2] += 1
        else:
            doan.append([vi_tri, bat_dau + i, 1])
    if thieu:
        return (f"ERROR: bảng giá không phủ giờ {_hh_mm(thieu[0])} và không có 'gia_gio' dự phòng. "
                "Thêm khung cho giờ đó, hoặc truyền 'gia_gio'.")

    def khung(j):
        return mac_dinh if j == -1 else bang[j]

    chi_tiet = []
    for j, bat, so in doan:
        k = khung(j)
        chi_tiet.append({
            "khung": k["ten"], "tu": _hh_mm(bat), "den": _hh_mm(bat + so),
            "so_phut": so, "gia_gio": round(k["gia_gio"]),
            "thanh_tien": round(so * k["gia_gio"] / 60.0),
        })
    tien_gio = sum(dem[j] * khung(j)["gia_gio"] / 60.0 for j in dem)

    co_so_giam = tien_gio + (dich_vu if ap_dung == "tat_ca" else 0)
    tien_giam = co_so_giam * giam / 100.0
    truoc_tron = tien_gio + dich_vu - tien_giam
    tong = _lam_tron_tien(truoc_tron, buoc_tien, kieu_tron)

    ra = {
        "tong_phut_choi": tong_phut,
        "tong_phut_tinh_tien": phut_tinh,
        "chi_tiet": chi_tiet,
        "tien_gio": round(tien_gio),
        "tien_dich_vu": round(dich_vu),
        "giam_gia_phan_tram": giam,
        "tien_giam": round(tien_giam),
        "tong_truoc_lam_tron": round(truoc_tron),
        "tong_thanh_toan": round(tong),
    }
    h, p = divmod(phut_tinh, 60)
    ra["tom_tat"] = (
        f"Chơi {tong_phut} phút, tính {h} giờ {p:02d} phút: tiền giờ {_vnd(ra['tien_gio'])}"
        + (f", dịch vụ {_vnd(ra['tien_dich_vu'])}" if dich_vu else "")
        + (f", giảm {giam:g}% là {_vnd(ra['tien_giam'])}" if giam else "")
        + f". Khách trả {_vnd(ra['tong_thanh_toan'])}."
    )
    return json.dumps(ra, ensure_ascii=False)


def register(ctx):
    ctx.register_tool(
        name="bisa_tinh_tien_ban",
        description=(
            "Tính tiền bàn bida theo giờ chơi. Tham số: gio_vao, gio_ra (HH:MM, hoặc kèm ngày "
            "YYYY-MM-DD HH:MM; chỉ giờ mà ra <= vào thì hiểu là qua đêm), gia_gio (một giá cho mọi "
            "giờ) hoặc bang_gia (danh sách {ten, tu, den, gia_gio}, khung được vắt qua nửa đêm, khung "
            "đứng trước thắng nếu chồng nhau; gia_gio thành giá dự phòng cho giờ không có khung), "
            "lam_tron_phut (block phút, làm tròn lên), phut_toi_thieu, giam_gia (%), "
            "giam_gia_ap_dung ('gio' mặc định hoặc 'tat_ca'), tien_dich_vu, lam_tron_tien (mặc định "
            "1000), kieu_lam_tron ('gan_nhat' mặc định, 'len', 'xuong'). Trả về chi tiết từng khung "
            "và số khách phải trả."
        ),
        handler=tinh,
        min_mode="readonly",
        emoji="🎱",
        schema={
            "type": "object",
            "properties": {
                "gio_vao": {"type": "string", "description": "Giờ mở bàn, HH:MM hoặc YYYY-MM-DD HH:MM"},
                "gio_ra": {"type": "string", "description": "Giờ đóng bàn, cùng kiểu với gio_vao"},
                "gia_gio": {"type": "number", "description": "Giá một giờ chung, hoặc giá dự phòng khi có bang_gia"},
                "bang_gia": {
                    "type": "array",
                    "description": "Giá theo khung giờ",
                    "items": {
                        "type": "object",
                        "properties": {
                            "ten": {"type": "string"},
                            "tu": {"type": "string", "description": "HH:MM"},
                            "den": {"type": "string", "description": "HH:MM, 24:00 là hết ngày"},
                            "gia_gio": {"type": "number"},
                        },
                        "required": ["tu", "den", "gia_gio"],
                    },
                },
                "lam_tron_phut": {"type": "number", "description": "Làm tròn LÊN theo block phút, 0 là tính đúng phút"},
                "phut_toi_thieu": {"type": "number", "description": "Số phút tối thiểu tính tiền"},
                "giam_gia": {"type": "number", "description": "Phần trăm giảm giá, 0 đến 100"},
                "giam_gia_ap_dung": {"type": "string", "enum": ["gio", "tat_ca"]},
                "tien_dich_vu": {"type": "number", "description": "Tiền đồ uống, đồ ăn, thuê cơ..."},
                "lam_tron_tien": {"type": "number", "description": "Bội số làm tròn tổng tiền, mặc định 1000"},
                "kieu_lam_tron": {"type": "string", "enum": ["gan_nhat", "len", "xuong"]},
            },
            "required": ["gio_vao", "gio_ra"],
        },
    )
