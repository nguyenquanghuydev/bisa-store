"""Xưởng video ngắn: bốn tool quanh ffmpeg cho Bisa OS.

    bisa_video_thong_tin  đọc độ dài, khung hình, có tiếng hay không của một clip   (readonly)
    bisa_video_dung       cắt nhiều đoạn từ nhiều clip, đổi khung, ghép nhạc, xuất mp4 (safe)
    bisa_video_phu_de     viết file phụ đề .srt từ danh sách câu thoại              (safe)
    bisa_video_anh_bia    cắt một khung hình làm ảnh bìa                              (safe)

Nguyên tắc an toàn
------------------
- Không bao giờ gọi shell. ffmpeg chạy bằng danh sách tham số (`subprocess.run([...])`), nên
  tên file có dấu cách, dấu nháy hay ký tự lạ cũng không thành lệnh.
- Chỉ ĐỌC file người dùng chỉ ra; chỉ GHI vào một thư mục riêng (`Video/` trong bộ não, hoặc
  thư mục dữ liệu của plugin khi không có bộ não). Không ghi đè file đã có.
- Không gửi file đi đâu. Đăng lên TikTok hay YouTube là việc của người dùng.

Vì sao dựng bằng MỘT lệnh ffmpeg
--------------------------------
Clip quay từ điện thoại, camera club và màn hình livestream có khung, fps và tiếng khác nhau.
Ghép thẳng bằng concat demuxer thì hay lệch tiếng hoặc lỗi. Ở đây mọi đoạn đi qua cùng một
filter: scale + crop về đúng khung, ép 30 fps, tiếng về 48 kHz stereo (đoạn không có tiếng thì
chèn khoảng lặng đúng độ dài), rồi mới `concat`. Chậm hơn copy luồng một chút nhưng lần nào cũng ra.
"""
from __future__ import annotations

import asyncio
import json
import re
import shutil
import subprocess
import time
import unicodedata
from pathlib import Path

KHUNG = {"9:16": (1080, 1920), "16:9": (1920, 1080), "1:1": (1080, 1080), "4:5": (1080, 1350)}
DUOI_VIDEO = {".mp4", ".mov", ".m4v", ".mkv", ".avi", ".webm", ".mts", ".ts"}
DUOI_AM_THANH = {".mp3", ".m4a", ".aac", ".wav", ".ogg", ".flac"}
MAX_DOAN = 50
MAX_TONG_GIAY = 15 * 60
TIMEOUT_DUNG = 30 * 60
FPS = 30


# ───────────────────────── tiện ích thuần (test được không cần ffmpeg) ─────────────────────────

def doc_thoi_gian(v, ten):
    """12.5 | "12.5" | "01:05" | "00:01:05.5" -> (giây, lỗi)."""
    if v is None or v == "":
        return None, f"ERROR: thiếu '{ten}'."
    if isinstance(v, (int, float)):
        return (float(v), None) if v >= 0 else (None, f"ERROR: '{ten}' không âm được.")
    s = str(v).strip().replace(",", ".")
    try:
        phan = [float(x) for x in s.split(":")]
    except ValueError:
        return None, f"ERROR: '{ten}' = {v!r} không đọc được. Dùng giây (12.5) hoặc mm:ss (01:05)."
    if len(phan) > 3 or any(x < 0 for x in phan):
        return None, f"ERROR: '{ten}' = {v!r} không hợp lệ."
    giay = 0.0
    for x in phan:
        giay = giay * 60 + x
    return giay, None


def ten_file_an_toan(ten, duoi):
    s = unicodedata.normalize("NFKD", str(ten or "video")).encode("ascii", "ignore").decode()
    s = re.sub(r"[^A-Za-z0-9]+", "-", s).strip("-").lower()[:60] or "video"
    return f"{s}-{time.strftime('%Y%m%d-%H%M%S')}{duoi}"


def srt(dong):
    """[{tu, den, chu}] -> nội dung .srt. Trả (chuỗi, lỗi)."""
    if not isinstance(dong, list) or not dong:
        return None, "ERROR: 'dong' phải là danh sách {tu, den, chu}."

    def mot(t):
        ms = int(round(t * 1000))
        h, ms = divmod(ms, 3_600_000)
        m, ms = divmod(ms, 60_000)
        s, ms = divmod(ms, 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

    ra = []
    for i, d in enumerate(dong[:500], 1):
        if not isinstance(d, dict):
            return None, f"ERROR: dòng {i} phải là object."
        tu, loi = doc_thoi_gian(d.get("tu"), f"dong[{i - 1}].tu")
        if loi:
            return None, loi
        den, loi = doc_thoi_gian(d.get("den"), f"dong[{i - 1}].den")
        if loi:
            return None, loi
        if den <= tu:
            return None, f"ERROR: dòng {i}: 'den' phải sau 'tu'."
        chu = str(d.get("chu") or "").strip()
        if not chu:
            return None, f"ERROR: dòng {i} thiếu 'chu'."
        ra.append(f"{i}\n{mot(tu)} --> {mot(den)}\n{chu}\n")
    return "\n".join(ra), None


def lenh_dung(ffmpeg, doan, khung, ra, nhac=None, am_luong_nhac=0.15):
    """Dựng danh sách tham số ffmpeg. `doan`: [{tep, tu, dai, co_tieng}]. Không chạy gì cả."""
    w, h = KHUNG[khung]
    lenh = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error"]
    for d in doan:
        lenh += ["-ss", f"{d['tu']:.3f}", "-t", f"{d['dai']:.3f}", "-i", str(d["tep"])]
    if nhac:
        lenh += ["-stream_loop", "-1", "-i", str(nhac)]
    loc, noi = [], ""
    for i, d in enumerate(doan):
        loc.append(f"[{i}:v]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},"
                   f"setsar=1,fps={FPS},format=yuv420p,setpts=PTS-STARTPTS[v{i}]")
        if d["co_tieng"]:
            loc.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,"
                       f"atrim=0:{d['dai']:.3f},asetpts=PTS-STARTPTS[a{i}]")
        else:
            loc.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{d['dai']:.3f}[a{i}]")
        noi += f"[v{i}][a{i}]"
    loc.append(f"{noi}concat=n={len(doan)}:v=1:a=1[v][a]")
    nhan_tieng = "[a]"
    if nhac:
        tong = sum(d["dai"] for d in doan)
        loc.append(f"[{len(doan)}:a]aresample=48000,aformat=channel_layouts=stereo,"
                   f"volume={am_luong_nhac:.2f},atrim=0:{tong:.3f},asetpts=PTS-STARTPTS[m]")
        loc.append("[a][m]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[am]")
        nhan_tieng = "[am]"
    lenh += ["-filter_complex", ";".join(loc), "-map", "[v]", "-map", nhan_tieng,
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
             "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(ra)]
    return lenh


# ───────────────────────── phần chạm máy ─────────────────────────

def _ffmpeg():
    return shutil.which("ffmpeg"), shutil.which("ffprobe")


def _thieu_ffmpeg():
    a, b = _ffmpeg()
    if a and b:
        return None
    return ("Máy chưa có ffmpeg. Cài một lần rồi khởi động lại Bisa OS: Windows chạy "
            "'winget install Gyan.FFmpeg', macOS 'brew install ffmpeg', Linux 'apt install ffmpeg'.")


def _goc(ctx):
    v = getattr(ctx, "vault_root", None)
    return Path(v) if v else None


def _thu_muc_ra(ctx):
    goc = _goc(ctx)
    d = (goc / "Video") if goc else (Path(ctx.data_dir) / "renders")
    d.mkdir(parents=True, exist_ok=True)
    return d


def _tep_vao(ctx, duong, ten, duoi_hop_le):
    """Đường dẫn file đầu vào: phải có thật, đúng loại. Đường tương đối tính từ bộ não."""
    s = str(duong or "").strip().strip('"')
    if not s:
        return None, f"ERROR: thiếu '{ten}'."
    p = Path(s).expanduser()
    if not p.is_absolute() and _goc(ctx):
        p = _goc(ctx) / p
    if not p.is_file():
        return None, f"ERROR: không thấy file '{s}'."
    if p.suffix.lower() not in duoi_hop_le:
        return None, f"ERROR: '{p.name}' không phải loại file hỗ trợ ({', '.join(sorted(duoi_hop_le))})."
    return p, None


def _probe(tep):
    _, ffprobe = _ffmpeg()
    r = subprocess.run([ffprobe, "-v", "error", "-print_format", "json", "-show_format",
                        "-show_streams", str(tep)], capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        raise RuntimeError((r.stderr or "ffprobe lỗi").strip()[:300])
    d = json.loads(r.stdout or "{}")
    v = next((s for s in d.get("streams", []) if s.get("codec_type") == "video"), None)
    a = next((s for s in d.get("streams", []) if s.get("codec_type") == "audio"), None)
    fps = 0.0
    if v and "/" in str(v.get("avg_frame_rate", "")):
        tu, mau = v["avg_frame_rate"].split("/")
        fps = round(float(tu) / float(mau), 2) if float(mau) else 0.0
    return {
        "tep": str(tep),
        "dai_giay": round(float((d.get("format") or {}).get("duration") or 0), 2),
        "rong": int(v["width"]) if v else 0,
        "cao": int(v["height"]) if v else 0,
        "fps": fps,
        "co_hinh": bool(v),
        "co_tieng": bool(a),
        "dung_luong_mb": round(int((d.get("format") or {}).get("size") or 0) / 1_048_576, 1),
    }


def thong_tin(args, ctx):
    tep, loi = _tep_vao(ctx, (args or {}).get("tep"), "tep", DUOI_VIDEO | DUOI_AM_THANH)
    if loi:
        return loi
    try:
        return json.dumps(_probe(tep), ensure_ascii=False)
    except Exception as e:  # noqa: BLE001
        return f"ERROR: không đọc được '{tep.name}': {e}"


def phu_de(args, ctx):
    args = args or {}
    noi_dung, loi = srt(args.get("dong"))
    if loi:
        return loi
    ra = _thu_muc_ra(ctx) / ten_file_an_toan(args.get("ten") or "phu-de", ".srt")
    ra.write_text(noi_dung, encoding="utf-8")
    return json.dumps({"tep_srt": str(ra), "so_dong": noi_dung.count(" --> ")}, ensure_ascii=False)


def anh_bia(args, ctx):
    args = args or {}
    tep, loi = _tep_vao(ctx, args.get("tep"), "tep", DUOI_VIDEO)
    if loi:
        return loi
    t, loi = doc_thoi_gian(args.get("thoi_diem", 0), "thoi_diem")
    if loi:
        return loi
    khung = str(args.get("khung") or "9:16")
    if khung not in KHUNG:
        return f"ERROR: 'khung' là một trong {', '.join(KHUNG)}."
    w, h = KHUNG[khung]
    ffmpeg, _ = _ffmpeg()
    ra = _thu_muc_ra(ctx) / ten_file_an_toan(args.get("ten") or tep.stem + "-bia", ".jpg")
    r = subprocess.run([ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", str(tep),
                        "-frames:v", "1", "-vf", f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}",
                        "-q:v", "2", str(ra)], capture_output=True, text=True, timeout=120)
    if r.returncode != 0 or not ra.is_file():
        return f"ERROR: không cắt được ảnh bìa: {(r.stderr or '').strip()[:300]}"
    return json.dumps({"anh_bia": str(ra)}, ensure_ascii=False)


def _chuan_bi_dung(args, ctx):
    """Kiểm toàn bộ bản dựng TRƯỚC khi chạy ffmpeg. Trả (kế hoạch, lỗi)."""
    khung = str(args.get("khung") or "9:16")
    if khung not in KHUNG:
        return None, f"ERROR: 'khung' là một trong {', '.join(KHUNG)}."
    ds = args.get("doan")
    if isinstance(ds, str):
        try:
            ds = json.loads(ds)
        except ValueError:
            ds = None
    if not isinstance(ds, list) or not ds:
        return None, "ERROR: 'doan' phải là danh sách {tep, tu, den}."
    if len(ds) > MAX_DOAN:
        return None, f"ERROR: tối đa {MAX_DOAN} đoạn một video."
    doan, cache = [], {}
    for i, d in enumerate(ds):
        if not isinstance(d, dict):
            return None, f"ERROR: đoạn {i + 1} phải là object."
        tep, loi = _tep_vao(ctx, d.get("tep"), f"doan[{i}].tep", DUOI_VIDEO)
        if loi:
            return None, loi
        if tep not in cache:
            try:
                cache[tep] = _probe(tep)
            except Exception as e:  # noqa: BLE001
                return None, f"ERROR: không đọc được '{tep.name}': {e}"
        info = cache[tep]
        tu, loi = doc_thoi_gian(d.get("tu", 0), f"doan[{i}].tu")
        if loi:
            return None, loi
        den, loi = doc_thoi_gian(d.get("den", info["dai_giay"]), f"doan[{i}].den")
        if loi:
            return None, loi
        den = min(den, info["dai_giay"]) if info["dai_giay"] else den
        if den <= tu:
            return None, (f"ERROR: đoạn {i + 1} ('{tep.name}'): 'den' phải sau 'tu' và trong độ dài clip "
                          f"({info['dai_giay']} giây).")
        doan.append({"tep": tep, "tu": tu, "dai": den - tu, "co_tieng": info["co_tieng"]})
    tong = sum(d["dai"] for d in doan)
    if tong > MAX_TONG_GIAY:
        return None, f"ERROR: video dài {tong:.0f} giây, quá {MAX_TONG_GIAY // 60} phút."
    nhac = None
    if args.get("nhac"):
        nhac, loi = _tep_vao(ctx, args.get("nhac"), "nhac", DUOI_AM_THANH | DUOI_VIDEO)
        if loi:
            return None, loi
    am_luong = args.get("am_luong_nhac", 0.15)
    try:
        am_luong = max(0.0, min(1.0, float(am_luong)))
    except (TypeError, ValueError):
        return None, "ERROR: 'am_luong_nhac' là số từ 0 đến 1."
    return {"khung": khung, "doan": doan, "tong": tong, "nhac": nhac, "am_luong": am_luong}, None


async def dung(args, ctx):
    args = args or {}
    kh, loi = _chuan_bi_dung(args, ctx)
    if loi:
        return loi
    ffmpeg, _ = _ffmpeg()
    ra = _thu_muc_ra(ctx) / ten_file_an_toan(args.get("ten") or "video", ".mp4")
    lenh = lenh_dung(ffmpeg, kh["doan"], kh["khung"], ra, kh["nhac"], kh["am_luong"])
    bat_dau = time.time()
    try:
        r = await asyncio.to_thread(subprocess.run, lenh, capture_output=True, text=True, timeout=TIMEOUT_DUNG)
    except subprocess.TimeoutExpired:
        return f"ERROR: dựng quá {TIMEOUT_DUNG // 60} phút, đã dừng."
    if r.returncode != 0 or not ra.is_file():
        return "ERROR: ffmpeg báo lỗi: " + (r.stderr or "").strip()[-600:]
    ket_qua = {
        "video": str(ra),
        "khung": kh["khung"],
        "so_doan": len(kh["doan"]),
        "dai_giay": round(kh["tong"], 1),
        "dung_luong_mb": round(ra.stat().st_size / 1_048_576, 1),
        "thoi_gian_dung_giay": round(time.time() - bat_dau, 1),
    }
    if args.get("phu_de"):
        noi_dung, loi = srt(args.get("phu_de"))
        if loi:
            ket_qua["canh_bao"] = "Video đã xong nhưng phụ đề lỗi: " + loi
        else:
            p = ra.with_suffix(".srt")
            p.write_text(noi_dung, encoding="utf-8")
            ket_qua["phu_de"] = str(p)
    return json.dumps(ket_qua, ensure_ascii=False)


def register(ctx):
    ctx.register_tool(
        name="bisa_video_thong_tin",
        description="Đọc thông tin một file video hoặc âm thanh: độ dài (giây), khung hình, fps, có tiếng không, dung lượng. Tham số: tep (đường dẫn).",
        handler=thong_tin, min_mode="readonly", emoji="🎞️", check_fn=_thieu_ffmpeg,
        schema={"type": "object", "properties": {"tep": {"type": "string"}}, "required": ["tep"]},
    )
    ctx.register_tool(
        name="bisa_video_dung",
        description=(
            "Dựng một video từ nhiều đoạn clip: cắt từng đoạn (tep, tu, den theo giây hoặc mm:ss), đổi về "
            "khung 9:16 (mặc định), 16:9, 1:1 hoặc 4:5 bằng cách phóng và cắt giữa, ghép theo thứ tự, thêm "
            "nhạc nền tuỳ chọn (nhac, am_luong_nhac 0-1, mặc định 0.15), và phụ đề tuỳ chọn (phu_de: danh "
            "sách {tu, den, chu}) xuất thành file .srt cạnh video. Ghi mp4 H.264 vào thư mục Video của bộ "
            "não, không ghi đè file nào. Trả về đường dẫn video."
        ),
        handler=dung, min_mode="safe", emoji="🎬", check_fn=_thieu_ffmpeg,
        schema={
            "type": "object",
            "properties": {
                "ten": {"type": "string", "description": "Tên video, dùng đặt tên file"},
                "khung": {"type": "string", "enum": list(KHUNG)},
                "doan": {
                    "type": "array",
                    "items": {"type": "object", "properties": {
                        "tep": {"type": "string"}, "tu": {"type": "string"}, "den": {"type": "string"}},
                        "required": ["tep"]},
                },
                "nhac": {"type": "string", "description": "File nhạc nền, lặp lại nếu ngắn hơn video"},
                "am_luong_nhac": {"type": "number"},
                "phu_de": {"type": "array", "items": {"type": "object", "properties": {
                    "tu": {"type": "string"}, "den": {"type": "string"}, "chu": {"type": "string"}}}},
            },
            "required": ["doan"],
        },
    )
    ctx.register_tool(
        name="bisa_video_phu_de",
        description="Viết file phụ đề .srt từ danh sách câu: dong = [{tu, den, chu}], thời gian theo giây hoặc mm:ss. Tham số ten để đặt tên file.",
        handler=phu_de, min_mode="safe", emoji="💬",
        schema={"type": "object", "properties": {
            "ten": {"type": "string"},
            "dong": {"type": "array", "items": {"type": "object", "properties": {
                "tu": {"type": "string"}, "den": {"type": "string"}, "chu": {"type": "string"}}}}},
            "required": ["dong"]},
    )
    ctx.register_tool(
        name="bisa_video_anh_bia",
        description="Cắt một khung hình từ video làm ảnh bìa (jpg), đổi về khung 9:16 mặc định. Tham số: tep, thoi_diem (giây hoặc mm:ss), khung, ten.",
        handler=anh_bia, min_mode="safe", emoji="🖼️", check_fn=_thieu_ffmpeg,
        schema={"type": "object", "properties": {
            "tep": {"type": "string"}, "thoi_diem": {"type": "string"},
            "khung": {"type": "string", "enum": list(KHUNG)}, "ten": {"type": "string"}},
            "required": ["tep"]},
    )
