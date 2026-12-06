"""Trình kiểm của Bisa Store. Chạy trước mỗi lần đẩy, CI chạy lại đúng lệnh này.

    python tools/kiem_tra.py

Kiểm những gì:
- index.json đúng định dạng `javis-pack-index` v1 mà Bisa OS đọc.
- Mỗi thư mục trong packs/ có đúng một mục trong index và ngược lại.
- Manifest: id trùng tên thư mục, có tiền tố `bisa.`, đúng format/spec, có version và tên tiếng Việt.
- Tệp zip trong dist/ có thật, sha256 và size khớp index, và ĐÓNG GÓI LẠI từ nguồn ra đúng từng byte.
  Đây là luật quan trọng nhất: thứ người review đọc (packs/) phải chính là thứ máy khách tải (dist/).
- Bậc quyền (`tier`) khai trong index khớp với cái tính được từ tệp.
- Plugin: slug trùng tên thư mục, tool mang tiền tố `bisa_`, có `min_mode` hợp lệ.
- Không có tệp nhạy cảm (.env, khoá riêng) và không có symlink.

Thoát mã 1 nếu có lỗi, in từng lỗi một dòng.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dong_goi  # noqa: E402

GOC = dong_goi.GOC
ID_RE = re.compile(r"^bisa\.[a-z0-9][a-z0-9._-]{0,58}$")
VER_RE = re.compile(r"^\d+\.\d+\.\d+$")
TOOL_RE = re.compile(r"^bisa_[a-z0-9_]{2,60}$")
MIN_MODE = {"readonly", "safe", "full"}
KIND = {"agent", "skill", "workflow", "tool", "connector", "bundle"}
TOP_CHO_PHEP = {"javis-pack.yaml", "connectors", "plugins", "assets", "pages", "docs",
                "skills", "agents", "workflows", "README.md", "LICENSE"}
TEN_CAM = (".env", ".git", "id_rsa", "id_dsa", "id_ecdsa", "id_ed25519")
DUOI_CAM = (".pem", ".p12", ".pfx", ".key", ".ppk")


def kiem() -> list[str]:
    loi: list[str] = []
    idx = json.loads((GOC / "index.json").read_text(encoding="utf-8"))
    if idx.get("format") != "javis-pack-index" or idx.get("format_version") != 1:
        loi.append("index.json: format phải là javis-pack-index, format_version 1")
    muc = {m.get("id"): m for m in idx.get("packs") or []}
    thu_muc = {p.name for p in (GOC / "packs").iterdir() if p.is_dir()}

    for pid in sorted(set(muc) - thu_muc):
        loi.append(f"{pid}: có trong index.json nhưng không có packs/{pid}/")
    for pid in sorted(thu_muc - set(muc)):
        loi.append(f"{pid}: có thư mục nhưng chưa có trong index.json (chạy tools/dong_goi.py {pid})")

    for pid in sorted(thu_muc & set(muc)):
        loi += [f"{pid}: {x}" for x in kiem_goi(pid, muc[pid])]
    return loi


def kiem_goi(pid: str, m_idx: dict) -> list[str]:
    loi = []
    goc = GOC / "packs" / pid
    if not ID_RE.match(pid):
        loi.append("id phải dạng bisa.<tên-tiếng-anh>, chữ thường")
    try:
        m = dong_goi.doc_manifest(goc)
    except (OSError, yaml.YAMLError) as e:
        return [f"không đọc được javis-pack.yaml: {e}"]
    if m.get("format") != "javis-pack" or m.get("spec") != 1:
        loi.append("manifest phải có format: javis-pack và spec: 1")
    if m.get("id") != pid:
        loi.append(f"id trong manifest ({m.get('id')!r}) khác tên thư mục")
    if not VER_RE.match(str(m.get("version") or "")):
        loi.append("version phải dạng X.Y.Z")
    if not (m.get("name") or {}).get("vi"):
        loi.append("thiếu name.vi")
    if not (m.get("description") or {}).get("vi"):
        loi.append("thiếu description.vi")
    if str(m_idx.get("version")) != str(m.get("version")):
        loi.append(f"index ghi version {m_idx.get('version')}, manifest ghi {m.get('version')}: đóng gói lại")
    if m_idx.get("kind") not in KIND:
        loi.append(f"kind phải là một trong {sorted(KIND)}")

    for p in goc.rglob("*"):
        rel = p.relative_to(goc)
        if p.is_symlink():
            loi.append(f"{rel}: symlink bị cấm")
        if any(x.startswith(TEN_CAM) or x.endswith(DUOI_CAM) for x in rel.parts):
            loi.append(f"{rel}: tên tệp nhạy cảm bị cấm")
        if len(rel.parts) == 1 and rel.parts[0] not in TOP_CHO_PHEP and rel.parts[0] != "__pycache__":
            loi.append(f"{rel}: thư mục cấp một lạ, Bisa OS sẽ bỏ qua")

    tier = dong_goi.bac_quyen(goc)
    if m_idx.get("tier") != tier:
        loi.append(f"index khai tier {m_idx.get('tier')!r}, tệp thật là {tier!r}")

    loi += kiem_plugin(goc)

    tai = m_idx.get("download") or {}
    zp = GOC / str(tai.get("url") or "")
    if not str(tai.get("url") or "").startswith("dist/") or not zp.is_file():
        loi.append(f"không thấy tệp zip {tai.get('url')!r}")
        return loi
    du_lieu = zp.read_bytes()
    if hashlib.sha256(du_lieu).hexdigest() != tai.get("sha256"):
        loi.append("sha256 trong index không khớp tệp zip")
    if len(du_lieu) != tai.get("size"):
        loi.append("size trong index không khớp tệp zip")
    if dong_goi.nen(goc) != du_lieu:
        loi.append("zip trong dist/ KHÁC mã nguồn trong packs/. Lên version rồi chạy tools/dong_goi.py")
    icon = m_idx.get("icon")
    if icon and (icon.startswith(("http:", "https:", "/")) or not (GOC / icon).is_file()
                 or icon.lower().endswith(".svg")):
        loi.append("icon phải là ảnh png/webp/jpg nằm trong repo, đường dẫn tương đối")
    return loi


def kiem_plugin(goc: Path) -> list[str]:
    loi = []
    pl = goc / "plugins"
    if not pl.is_dir():
        return loi
    for d in sorted(x for x in pl.iterdir() if x.is_dir() and x.name != "__pycache__"):
        y = d / "plugin.yaml"
        if not y.is_file():
            loi.append(f"plugins/{d.name}: thiếu plugin.yaml")
            continue
        cfg = yaml.safe_load(y.read_text(encoding="utf-8")) or {}
        if cfg.get("slug") != d.name:
            loi.append(f"plugins/{d.name}: slug trong plugin.yaml phải trùng tên thư mục")
        if not d.name.startswith("bisa-"):
            loi.append(f"plugins/{d.name}: tên plugin phải bắt đầu bằng bisa- để không đụng plugin có sẵn")
        if cfg.get("min_mode") not in MIN_MODE:
            loi.append(f"plugins/{d.name}: min_mode phải là {sorted(MIN_MODE)}")
        for t in cfg.get("tools") or []:
            if not TOOL_RE.match(str(t)):
                loi.append(f"plugins/{d.name}: tool {t!r} phải mang tiền tố bisa_")
        if not (d / "plugin.py").is_file():
            loi.append(f"plugins/{d.name}: thiếu plugin.py")
    return loi


if __name__ == "__main__":
    ds = kiem()
    for x in ds:
        print("LỖI", x)
    if ds:
        sys.exit(1)
    print("Kho hợp lệ.")
