"""Đóng gói một app thành .zip cho Bisa Store và cập nhật mục của nó trong index.json.

    python tools/dong_goi.py bisa.table-billing

Làm ba việc:
1. Nén `packs/<id>/` thành `dist/<id có gạch>-<version>.zip`, mỗi lần nén ra ĐÚNG MỘT sha256:
   tệp xếp theo tên, giờ cố định 1980-01-01, quyền 0644. Nhờ vậy CI đóng gói lại được và so
   từng byte với tệp trong repo.
2. Không bao giờ ghi đè một zip đã phát hành mà nội dung khác. Đổi mã thì phải lên version.
   Máy khách đã ghi sha256 của bản cũ, ghi đè là làm hỏng việc đối chiếu của họ.
3. Ghi lại `version`, `download`, `tier`, `updated`, tên và mô tả vào index.json. Các trường
   trưng bày (`kind`, `category`, `category_label`) do người phát hành tự sửa trong index.

Cần: Python 3.10+, PyYAML (`pip install pyyaml`).
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path

import yaml

GOC = Path(__file__).resolve().parents[1]
PACKS = GOC / "packs"
DIST = GOC / "dist"
INDEX = GOC / "index.json"

BO_QUA = {"__pycache__", ".DS_Store", "Thumbs.db"}
GIO_CO_DINH = (1980, 1, 1, 0, 0, 0)


def doc_manifest(thu_muc: Path) -> dict:
    return yaml.safe_load((thu_muc / "javis-pack.yaml").read_text(encoding="utf-8")) or {}


def cac_tep(thu_muc: Path) -> list[Path]:
    ra = []
    for p in sorted(thu_muc.rglob("*")):
        rel = p.relative_to(thu_muc)
        if any(phan in BO_QUA or phan.endswith(".pyc") for phan in rel.parts):
            continue
        if p.is_symlink():
            raise SystemExit(f"LỖI: {rel} là symlink. Bisa OS từ chối gói có symlink.")
        if p.is_file():
            ra.append(p)
    return ra


def nen(thu_muc: Path) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for p in cac_tep(thu_muc):
            info = zipfile.ZipInfo(p.relative_to(thu_muc).as_posix(), GIO_CO_DINH)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, p.read_bytes())
    return buf.getvalue()


def bac_quyen(thu_muc: Path) -> str:
    """`code` nếu gói chạy được mã: có tệp .py, hoặc connector khai lệnh chạy (stdio)."""
    if any(thu_muc.rglob("*.py")):
        return "code"
    for c in (thu_muc / "connectors").glob("*.json") if (thu_muc / "connectors").is_dir() else []:
        d = json.loads(c.read_text(encoding="utf-8"))
        if d.get("command") or d.get("args") or d.get("env") or d.get("transport") == "stdio":
            return "code"
    return "data"


def ten_tep(pid: str, version: str) -> str:
    return f"{pid.replace('.', '-')}-{version}.zip"


def dong_goi(pid: str) -> dict:
    thu_muc = PACKS / pid
    if not (thu_muc / "javis-pack.yaml").is_file():
        raise SystemExit(f"LỖI: không thấy packs/{pid}/javis-pack.yaml")
    m = doc_manifest(thu_muc)
    if m.get("id") != pid:
        raise SystemExit(f"LỖI: id trong manifest ({m.get('id')!r}) khác tên thư mục ({pid!r})")
    version = str(m.get("version") or "")
    if not version:
        raise SystemExit("LỖI: manifest thiếu version")

    du_lieu = nen(thu_muc)
    sha = hashlib.sha256(du_lieu).hexdigest()
    DIST.mkdir(exist_ok=True)
    dich = DIST / ten_tep(pid, version)
    if dich.is_file() and hashlib.sha256(dich.read_bytes()).hexdigest() != sha:
        raise SystemExit(f"LỖI: {dich.name} đã phát hành với nội dung khác. Lên version trong "
                         "javis-pack.yaml rồi đóng gói lại.")
    dich.write_bytes(du_lieu)

    idx = json.loads(INDEX.read_text(encoding="utf-8"))
    muc = next((x for x in idx["packs"] if x.get("id") == pid), None)
    if muc is None:
        muc = {"id": pid, "kind": "bundle", "category": "khac",
               "category_label": {"vi": "Khác", "en": "Other"}}
        idx["packs"].append(muc)
        print(f"Thêm mục mới cho {pid}. Nhớ sửa kind/category trong index.json cho đúng.")
    hom_nay = _dt.date.today().isoformat()
    doi = (muc.get("download") or {}).get("sha256") != sha
    muc.update({
        "name": m.get("name") or {},
        "description": m.get("description") or {},
        "version": version,
        "author": m.get("author") or {},
        "tier": bac_quyen(thu_muc),
        "updated": hom_nay if doi else muc.get("updated", hom_nay),
        "download": {"url": f"dist/{dich.name}", "sha256": sha, "size": len(du_lieu)},
    })
    idx["packs"].sort(key=lambda x: x.get("id", ""))
    if doi:
        idx["updated"] = hom_nay
    INDEX.write_text(json.dumps(idx, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return {"zip": str(dich.relative_to(GOC)), "sha256": sha, "size": len(du_lieu)}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Cách dùng: python tools/dong_goi.py <id gói>")
    kq = dong_goi(sys.argv[1])
    print(kq["zip"])
    print(kq["sha256"])
