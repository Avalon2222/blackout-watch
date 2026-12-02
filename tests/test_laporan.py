"""Tes untuk src/laporan.py: pemeriksaan kualitas data, laporan Markdown, teks bagikan."""
from __future__ import annotations

import pandas as pd

from src import analisis, laporan
from tests.test_analisis import df_kecil  # noqa: F401  (fixture)


def _status(hasil: pd.DataFrame, nama: str) -> str:
    return hasil.set_index("pemeriksaan").loc[nama, "status"]


def test_cek_kualitas_data_bersih(df_kecil):
    hasil = laporan.cek_kualitas(df_kecil)
    assert list(hasil.columns) == ["pemeriksaan", "nilai", "status"]
    assert _status(hasil, "ID ganda") == "ok"
    assert _status(hasil, "Selesai sebelum mulai") == "ok"
    assert _status(hasil, "Durasi negatif") == "ok"
    # 1 dari 6 tanpa tanggal selesai: tercatat tetapi belum jadi "perhatian".
    assert hasil.set_index("pemeriksaan").loc["Tanpa tanggal selesai", "nilai"] == "1 (17%)"
    assert _status(hasil, "Tanpa tanggal selesai") == "ok"


def test_cek_kualitas_menangkap_masalah(df_kecil):
    rusak = df_kecil.copy()
    rusak.loc[1, "id"] = 1
    rusak.loc[2, "selesai"] = pd.Timestamp("2019-01-01")
    rusak.loc[3, "durasi_hari"] = -4
    rusak.loc[4, "negara"] = " "
    rusak.loc[5, "tahun"] = 2020
    hasil = laporan.cek_kualitas(rusak).set_index("pemeriksaan")
    assert hasil.loc["ID ganda", "nilai"] == "1" and hasil.loc["ID ganda", "status"] == "perhatian"
    assert hasil.loc["Selesai sebelum mulai", "status"] == "perhatian"
    assert hasil.loc["Durasi negatif", "nilai"] == "1"
    assert hasil.loc["Negara kosong", "status"] == "perhatian"
    assert hasil.loc["Tahun tidak cocok dengan tanggal mulai", "nilai"] == "1"


def test_cek_kualitas_kosong():
    hasil = laporan.cek_kualitas(pd.DataFrame())
    assert len(hasil) == 1
    assert hasil.iloc[0]["status"] == "perhatian"


def test_laporan_markdown_berisi_angka_utama(df_kecil):
    teks = laporan.laporan_markdown(df_kecil, 2019, 2023)
    assert teks.startswith("# Blackout Watch: pemutusan internet 2019–2023")
    assert "**6** di **4** negara" in teks
    assert "| India | 2 |" in teks
    assert "| Unjuk rasa | 3 |" in teks
    assert "Masih berlangsung: **1**" in teks


def test_laporan_markdown_kosong_tetap_valid():
    teks = laporan.laporan_markdown(pd.DataFrame(columns=["negara", "durasi_hari", "kekerasan", "pemicu", "status"]), 2016, 2025)
    assert "**0** di **0** negara" in teks
    assert "negara terbanyak" not in teks


def test_teks_bagikan_padat_dan_lengkap(df_kecil):
    teks = laporan.teks_bagikan(df_kecil, 2019, 2023)
    assert teks.startswith("Blackout Watch 2019–2023: 6 pemutusan internet di 4 negara")
    assert "Terbanyak: India (2 kali)" in teks
    assert teks.endswith("#KeepItOn")
    assert len(teks) <= 280


def test_teks_bagikan_dipotong_sesuai_batas(df_kecil):
    teks = laporan.teks_bagikan(df_kecil, 2019, 2023, batas=60)
    assert len(teks) == 60 and teks.endswith("…")


def test_teks_bagikan_kosong():
    kosong = pd.DataFrame(columns=["negara", "durasi_hari", "kekerasan", "pemicu", "status"])
    assert "tidak ada pemutusan" in laporan.teks_bagikan(kosong, 2016, 2025)


def test_kamus_kolom_menghitung_terisi_dan_contoh(df_kecil):
    kamus = laporan.kamus_kolom(df_kecil, {"negara": "Nama negara"}).set_index("kolom")
    assert kamus.loc["negara", "keterangan"] == "Nama negara"
    assert kamus.loc["negara", "contoh"] == "India"
    assert kamus.loc["selesai", "terisi_persen"] == 83.3  # 1 dari 6 NaT
    assert kamus.loc["platform", "terisi_persen"] == 50.0  # string kosong dihitung belum terisi
    assert kamus.loc["platform", "contoh"] == "WhatsApp; Facebook"
    assert kamus.loc["keterangan", "contoh"] == ""


def test_kamus_kolom_kosong():
    kamus = laporan.kamus_kolom(pd.DataFrame(columns=["a", "b"]))
    assert list(kamus["kolom"]) == ["a", "b"]
    assert (kamus["terisi_persen"] == 0.0).all()
