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
