"""Test cho app mẫu bisa.table-billing. Chạy: python -m pytest tests/"""
import importlib.util
import json
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "bisa_table_billing", GOC / "packs/bisa.table-billing/plugins/bisa-table-billing/plugin.py")
pl = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pl)

BANG = [
    {"ten": "Giờ thường", "tu": "08:00", "den": "17:00", "gia_gio": 50000},
    {"ten": "Giờ vàng", "tu": "17:00", "den": "23:00", "gia_gio": 70000},
    {"ten": "Qua đêm", "tu": "23:00", "den": "08:00", "gia_gio": 60000},
]


def goi(**kw):
    ra = pl.tinh(kw)
    assert not ra.startswith("ERROR"), ra
    return json.loads(ra)


def test_mot_gia_chung():
    r = goi(gio_vao="14:00", gio_ra="15:30", gia_gio=60000)
    assert r["tong_phut_choi"] == 90
    assert r["tien_gio"] == 90000
    assert r["tong_thanh_toan"] == 90000


def test_vat_qua_hai_khung():
    # 16:30-17:00 giờ thường (30 phút x 50k/h = 25k), 17:00-18:15 giờ vàng (75 phút x 70k/h = 87.5k)
    r = goi(gio_vao="16:30", gio_ra="18:15", bang_gia=BANG)
    assert [c["khung"] for c in r["chi_tiet"]] == ["Giờ thường", "Giờ vàng"]
    assert [c["so_phut"] for c in r["chi_tiet"]] == [30, 75]
    assert r["tien_gio"] == 112500
    assert r["tong_thanh_toan"] == 113000  # làm tròn gần nhất theo 1.000 (112.500 lên 113.000)


def test_qua_nua_dem_chi_co_gio():
    r = goi(gio_vao="22:00", gio_ra="01:30", bang_gia=BANG)
    assert r["tong_phut_choi"] == 210
    assert [c["so_phut"] for c in r["chi_tiet"]] == [60, 150]
    assert r["tien_gio"] == 70000 + 150000


def test_co_ngay():
    r = goi(gio_vao="2026-12-06 23:30", gio_ra="2026-12-07 00:30", gia_gio=60000)
    assert r["tong_phut_choi"] == 60


def test_lam_tron_block_tinh_theo_khung_luc_ra():
    # 16:50-17:07 = 17 phút, block 15 -> 30 phút. 10 phút giờ thường, 20 phút giờ vàng.
    r = goi(gio_vao="16:50", gio_ra="17:07", bang_gia=BANG, lam_tron_phut=15, lam_tron_tien=0)
    assert r["tong_phut_tinh_tien"] == 30
    assert [c["so_phut"] for c in r["chi_tiet"]] == [10, 20]


def test_phut_toi_thieu():
    r = goi(gio_vao="10:00", gio_ra="10:10", gia_gio=60000, phut_toi_thieu=30)
    assert r["tong_phut_tinh_tien"] == 30
    assert r["tien_gio"] == 30000


def test_giam_gia_chi_tien_gio():
    r = goi(gio_vao="10:00", gio_ra="12:00", gia_gio=50000, giam_gia=10, tien_dich_vu=40000)
    assert r["tien_giam"] == 10000
    assert r["tong_thanh_toan"] == 130000


def test_giam_gia_ca_hoa_don():
    r = goi(gio_vao="10:00", gio_ra="12:00", gia_gio=50000, giam_gia=10, tien_dich_vu=40000,
            giam_gia_ap_dung="tat_ca")
    assert r["tien_giam"] == 14000
    assert r["tong_thanh_toan"] == 126000


def test_khung_thieu_khong_co_gia_du_phong():
    ra = pl.tinh({"gio_vao": "06:00", "gio_ra": "09:00", "bang_gia": BANG[:2]})
    assert ra.startswith("ERROR") and "06:00" in ra


def test_gia_du_phong_cho_gio_ngoai_khung():
    r = goi(gio_vao="07:00", gio_ra="09:00", bang_gia=BANG[:1], gia_gio=40000)
    assert [c["khung"] for c in r["chi_tiet"]] == ["Giá chung", "Giờ thường"]
    assert r["tien_gio"] == 90000


def test_khung_den_24h():
    r = goi(gio_vao="23:00", gio_ra="23:30",
            bang_gia=[{"tu": "17:00", "den": "24:00", "gia_gio": 60000}])
    assert r["tien_gio"] == 30000


@pytest.mark.parametrize("kw", [
    {"gio_vao": "25:00", "gio_ra": "10:00", "gia_gio": 1},
    {"gio_vao": "10:00", "gio_ra": "2026-12-06 11:00", "gia_gio": 1},
    {"gio_vao": "10:00", "gio_ra": "11:00"},
    {"gio_vao": "10:00", "gio_ra": "11:00", "gia_gio": 1, "giam_gia": 120},
    {"gio_vao": "2026-12-01 10:00", "gio_ra": "2026-12-05 10:00", "gia_gio": 1},
])
def test_dau_vao_sai_tra_error(kw):
    assert pl.tinh(kw).startswith("ERROR")


def test_register_dang_ky_dung_mot_tool():
    ghi = []

    class Ctx:
        def register_tool(self, **kw):
            ghi.append(kw)

    pl.register(Ctx())
    assert [t["name"] for t in ghi] == ["bisa_tinh_tien_ban"]
    assert ghi[0]["min_mode"] == "readonly"
