"""Test cho bisa.video-studio. Phần dựng thật chỉ chạy khi máy có ffmpeg."""
import asyncio
import importlib.util
import json
import shutil
import subprocess
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "bisa_video_studio", GOC / "packs/bisa.video-studio/plugins/bisa-video-studio/plugin.py")
pl = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pl)

CO_FFMPEG = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))


class Ctx:
    def __init__(self, goc):
        self.vault_root = str(goc)
        self.data_dir = Path(goc) / "_data"


@pytest.mark.parametrize("v,ra", [(12, 12.0), ("12.5", 12.5), ("01:05", 65.0), ("00:01:05,5", 65.5)])
def test_doc_thoi_gian(v, ra):
    assert pl.doc_thoi_gian(v, "t") == (ra, None)


@pytest.mark.parametrize("v", ["abc", "-1", "1:2:3:4"])
def test_doc_thoi_gian_sai(v):
    assert pl.doc_thoi_gian(v, "t")[1].startswith("ERROR")


def test_srt():
    s, loi = pl.srt([{"tu": 0, "den": 1.5, "chu": "Chào anh em"}, {"tu": "00:01.5", "den": 3, "chu": "Bàn mới"}])
    assert loi is None
    assert s.startswith("1\n00:00:00,000 --> 00:00:01,500\nChào anh em\n")
    assert "2\n00:00:01,500 --> 00:00:03,000\nBàn mới" in s


def test_srt_sai():
    assert pl.srt([{"tu": 2, "den": 1, "chu": "x"}])[1].startswith("ERROR")
    assert pl.srt([])[1].startswith("ERROR")


def test_lenh_dung_khong_shell_va_chen_lang():
    doan = [{"tep": Path("a b.mp4"), "tu": 1.0, "dai": 2.0, "co_tieng": True},
            {"tep": Path("c'd.mov"), "tu": 0.0, "dai": 3.0, "co_tieng": False}]
    lenh = pl.lenh_dung("ffmpeg", doan, "9:16", Path("ra.mp4"), Path("nhac.mp3"), 0.2)
    assert isinstance(lenh, list) and "a b.mp4" in lenh and "c'd.mov" in lenh
    loc = lenh[lenh.index("-filter_complex") + 1]
    assert "scale=1080:1920" in loc and "anullsrc" in loc and "concat=n=2" in loc and "amix" in loc
    assert lenh[-1] == "ra.mp4"


def _tao_clip(p, giay, kich_thuoc, co_tieng):
    lenh = ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"testsrc=size={kich_thuoc}:rate=25:duration={giay}"]
    if co_tieng:
        lenh += ["-f", "lavfi", "-i", f"sine=frequency=440:duration={giay}"]
    lenh += ["-c:v", "libx264", "-pix_fmt", "yuv420p"] + (["-c:a", "aac"] if co_tieng else []) + ["-shortest", str(p)]
    subprocess.run(lenh, check=True)


@pytest.mark.skipif(not CO_FFMPEG, reason="máy không có ffmpeg")
def test_dung_that(tmp_path):
    _tao_clip(tmp_path / "thi cong.mp4", 4, "1280x720", True)
    _tao_clip(tmp_path / "tran-dau.mp4", 3, "640x480", False)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=220:duration=2",
                    str(tmp_path / "nhac.m4a")], check=True)
    ctx = Ctx(tmp_path)

    info = json.loads(pl.thong_tin({"tep": "thi cong.mp4"}, ctx))
    assert info["rong"] == 1280 and info["co_tieng"] is True

    ra = asyncio.run(pl.dung({
        "ten": "Thi công Mansion",
        "doan": [{"tep": "thi cong.mp4", "tu": "1", "den": "3"}, {"tep": "tran-dau.mp4", "tu": 0, "den": "00:02"}],
        "nhac": "nhac.m4a",
        "phu_de": [{"tu": 0, "den": 2, "chu": "Ngày 1 thi công"}],
    }, ctx))
    kq = json.loads(ra)
    v = Path(kq["video"])
    assert v.parent == tmp_path / "Video" and v.name.startswith("thi-cong-mansion-")
    out = pl._probe(v)
    assert (out["rong"], out["cao"]) == (1080, 1920)
    assert abs(out["dai_giay"] - 4.0) < 0.3
    assert out["co_tieng"]
    assert Path(kq["phu_de"]).read_text(encoding="utf-8").startswith("1\n")

    bia = json.loads(pl.anh_bia({"tep": str(v), "thoi_diem": 1}, ctx))
    assert Path(bia["anh_bia"]).is_file()


@pytest.mark.skipif(not CO_FFMPEG, reason="máy không có ffmpeg")
def test_dung_bao_loi_ro(tmp_path):
    _tao_clip(tmp_path / "a.mp4", 2, "320x240", True)
    ctx = Ctx(tmp_path)
    assert asyncio.run(pl.dung({"doan": [{"tep": "khong-co.mp4"}]}, ctx)).startswith("ERROR: không thấy")
    assert "phải sau" in asyncio.run(pl.dung({"doan": [{"tep": "a.mp4", "tu": 5, "den": 6}]}, ctx))
    assert asyncio.run(pl.dung({"doan": [{"tep": "a.mp4"}], "khung": "3:2"}, ctx)).startswith("ERROR")


def test_register_bon_tool():
    ghi = []

    class C:
        def register_tool(self, **kw):
            ghi.append(kw)

    pl.register(C())
    assert {t["name"]: t["min_mode"] for t in ghi} == {
        "bisa_video_thong_tin": "readonly", "bisa_video_dung": "safe",
        "bisa_video_phu_de": "safe", "bisa_video_anh_bia": "safe"}
