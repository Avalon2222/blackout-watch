"""
Pengujian untuk src/analisis.py, src/siapkan_data.py (fungsi murni), src/ioda.py (parser), src/negara.py,
dan konsistensi data di folder data/.
Jalankan:  python -m pytest tests/ -v
"""

from __future__ import annotations

import pandas as pd
import pytest

from src import analisis, ioda, muat_data, siapkan_data
from src.negara import PETA_NEGARA, info_negara, nama_dari_iso2, nama_dari_iso3


# ----------------------------------------------------------------------------
# Data buatan kecil agar pengujian fungsi tidak bergantung pada CSV besar
# ----------------------------------------------------------------------------
@pytest.fixture
def df_kecil() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id": [1, 2, 3, 4, 5, 6],
            "negara": ["India", "India", "Indonesia", "Myanmar", "Myanmar", "Irak"],
            "iso3": ["IND", "IND", "IDN", "MMR", "MMR", "IRQ"],
            "wilayah": ["Asia", "Asia", "Asia", "Asia", "Asia", "Timur Tengah"],
            "tahun": [2019, 2021, 2019, 2021, 2021, 2023],
            "mulai": pd.to_datetime(["2019-08-05", "2021-05-03", "2019-08-22", "2021-02-01", "2021-03-15", "2023-06-10"]),
            "selesai": pd.to_datetime(["2020-03-04", "2021-05-05", "2019-09-05", pd.NaT, "2021-03-15", "2023-06-10"]),
            "durasi_hari": [213.0, 3.0, 15.0, float("nan"), 1.0, 1.0],
            "status": ["Selesai", "Selesai", "Selesai", "Berlangsung", "Selesai", "Selesai"],
            "tahun_laporan_awal": [2019, 2021, 2019, 2021, 2021, 2023],
            "tahun_laporan_akhir": [2020, 2021, 2019, 2025, 2021, 2023],
            "cakupan_wilayah": ["Lintas provinsi / nasional"] * 6,
            "daerah": ["Jammu & Kashmir", "Lakhimpur", "Papua", "Nationwide", "Yangon", "Nationwide"],
            "jenis": ["Pemutusan", "Pemutusan", "Pemutusan", "Pemutusan", "Pelambatan", "Pemutusan"],
            "jaringan": ["Broadband & seluler", "Seluler", "Seluler", "Broadband & seluler", "Seluler", "Seluler"],
            "cakupan_layanan": ["Seluruh jaringan", "Seluruh jaringan", "Seluruh jaringan", "Seluruh jaringan", "Platform tertentu", "Seluruh jaringan"],
            "pemicu": ["Instabilitas politik", "Unjuk rasa", "Unjuk rasa", "Instabilitas politik", "Unjuk rasa", "Ujian sekolah"],
            "alasan_pemerintah": ["Keamanan nasional / terorisme", "Hoaks / ujaran kebencian", "Keamanan / ketertiban umum",
                                  "Tidak disebutkan", "Tidak disebutkan", "Ujian sekolah"],
            "diperintahkan_oleh": ["Pemerintah pusat"] * 6,
            "pemilu": ["Tidak"] * 6,
            "kekerasan": ["Ya", "Ya", "Ya", "Ya", "Tidak", "Tidak diketahui"],
            "pelanggaran_ham": ["Ya", "Tidak diketahui", "Ya", "Ya", "Tidak", "Tidak"],
            "platform": ["", "", "WhatsApp; Facebook", "Facebook; Instagram; Twitter", "Facebook", ""],
            "keterangan": [""] * 6,
            "sumber_url": [""] * 6,
        }
    )


@pytest.fixture
def df_konflik() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "iso3": ["IND", "IND", "MMR", "MEX", "IDN"],
            "negara": ["India", "India", "Myanmar", "Meksiko", "Indonesia"],
            "tahun": [2019, 2021, 2021, 2021, 2019],
            "kejadian": [300, 250, 900, 2000, 22],
            "korban": [600, 400, 5000, 8000, 41],
            "korban_sipil": [50, 30, 1500, 3000, 10],
        }
    )


# ----------------------------------------------------------------------------
# analisis.py
# ----------------------------------------------------------------------------
def test_filter_tahun_mulai(df_kecil):
    hasil = analisis.filter_data(df_kecil, 2021, 2021)
    assert set(hasil["tahun"]) == {2021}
    assert len(hasil) == 3


def test_filter_dasar_aktif_menghitung_pemutusan_lintas_tahun(df_kecil):
    # Myanmar 2021 masih berlangsung sampai 2025 -> ikut terhitung di 2024 meski dimulai 2021
    mulai = analisis.filter_data(df_kecil, 2024, 2024, dasar_tahun="mulai")
    aktif = analisis.filter_data(df_kecil, 2024, 2024, dasar_tahun="aktif")
    assert len(mulai) == 0
    assert aktif["negara"].tolist() == ["Myanmar"]


def test_filter_pemicu_wilayah_jenis_dan_jaringan(df_kecil):
    hasil = analisis.filter_data(df_kecil, 2016, 2025, pemicu=["Unjuk rasa"], wilayah=["Asia"], jenis=["Pelambatan"])
    assert hasil["id"].tolist() == [5]
    penuh = analisis.filter_data(df_kecil, 2016, 2025, hanya_seluruh_jaringan=True)
    assert 5 not in set(penuh["id"])


def test_ringkasan(df_kecil):
    r = analisis.ringkasan(df_kecil)
    assert r["jumlah"] == 6 and r["negara"] == 4
    assert r["hari"] == 233.0
    assert r["negara_teratas"] in {"India", "Myanmar"} and r["jumlah_teratas"] == 2
    assert r["berlangsung"] == 1
    # 4 dari 5 yang diketahui (Ya/Tidak) = kekerasan
    assert r["persen_kekerasan"] == pytest.approx(80.0)
    # 5 dari 6 pemicu termasuk kerusuhan (bukan ujian sekolah)
    assert r["persen_kerusuhan"] == pytest.approx(5 / 6 * 100)


def test_ringkasan_kosong():
    r = analisis.ringkasan(pd.DataFrame(columns=["negara", "durasi_hari", "kekerasan", "pemicu", "status"]))
    assert r["jumlah"] == 0 and r["negara_teratas"] == "-"


def test_per_tahun_dan_aktif(df_kecil):
    pt = analisis.per_tahun(df_kecil, None)
    assert dict(zip(pt["tahun"], pt["jumlah"])) == {2019: 2, 2021: 3, 2023: 1}
    aktif = analisis.aktif_per_tahun(df_kecil, 2019, 2023).set_index("tahun")
    assert aktif.loc[2020, "aktif"] == 1          # India 2019-2020 masih dihitung di 2020
    assert aktif.loc[2020, "dimulai"] == 0
    assert aktif.loc[2021, "aktif"] == 3


def test_per_negara_dan_peringkat(df_kecil):
    tabel = analisis.per_negara(df_kecil)
    india = tabel[tabel["negara"] == "India"].iloc[0]
    assert india["jumlah"] == 2 and india["hari"] == 216.0
    assert india["tahun_awal"] == 2019 and india["tahun_akhir"] == 2021
    myanmar = tabel[tabel["negara"] == "Myanmar"].iloc[0]
    assert myanmar["pemicu_utama"] in {"Instabilitas politik", "Unjuk rasa"}
    peringkat, jumlah = analisis.peringkat_negara(df_kecil, "Indonesia")
    assert jumlah == 1 and peringkat >= 3
    assert analisis.peringkat_negara(df_kecil, "Atlantis") == (0, 0)


def test_per_negara_iso3_dan_pemicu_kosong(df_kecil):
    df = df_kecil.copy()
    df.loc[df["id"] == 6, "iso3"] = None
    df.loc[df["id"] == 6, "pemicu"] = None
    tabel = analisis.per_negara(df)
    assert tabel["jumlah"].sum() == len(df)
    irak = tabel[tabel["negara"] == "Irak"].iloc[0]
    assert irak["jumlah"] == 1
    assert irak["pemicu_utama"] == "Tidak diketahui"


def test_per_kategori_persen(df_kecil):
    pk = analisis.per_kategori(df_kecil, "pemicu").set_index("pemicu")
    assert pk.loc["Unjuk rasa", "jumlah"] == 3
    assert pk.loc["Unjuk rasa", "persen"] == 50.0


def test_pemicu_vs_alasan(df_kecil):
    pasangan = analisis.pemicu_vs_alasan(df_kecil, minimal=1)
    assert pasangan["jumlah"].sum() == 6
    assert set(pasangan.columns) == {"pemicu", "alasan_pemerintah", "jumlah"}
    assert analisis.pemicu_vs_alasan(df_kecil, minimal=3).empty


def test_platform_per_tahun(df_kecil):
    pp = analisis.platform_per_tahun(df_kecil)
    fb_2021 = pp[(pp["tahun"] == 2021) & (pp["platform"] == "Facebook")]["jumlah"].iloc[0]
    assert fb_2021 == 2
    x_2021 = pp[(pp["tahun"] == 2021) & (pp["platform"] == "X/Twitter")]["jumlah"].iloc[0]
    assert x_2021 == 1


@pytest.mark.parametrize(
    "hari,kategori",
    [(float("nan"), "Tidak diketahui"), (1, "≤ 1 hari"), (7, "2–7 hari"), (8, "8–30 hari"), (200, "1–12 bulan"), (400, "> 1 tahun")],
)
def test_kategori_durasi(hari, kategori):
    assert analisis.kategori_durasi(hari) == kategori


def test_sebaran_durasi_urut_dan_lengkap(df_kecil):
    sd = analisis.sebaran_durasi(df_kecil)
    assert sd["kategori"].tolist() == analisis.URUTAN_DURASI
    assert sd["jumlah"].sum() == 6


def test_linimasa_mengisi_tanggal_selesai(df_kecil):
    gantt = analisis.linimasa(df_kecil)
    baris = gantt[gantt["negara"] == "Myanmar"].sort_values("mulai").iloc[0]
    assert baris["akhir_gantt"] == pd.Timestamp("2026-01-01")   # berlangsung: bar sampai akhir tahun laporan 2025 (+1 hari)
    satu_hari = gantt[gantt["id"] == 5].iloc[0]
    assert (satu_hari["akhir_gantt"] - satu_hari["mulai"]).days == 1
    assert gantt["mulai"].is_monotonic_decreasing


def test_linimasa_tahun_laporan_float_dan_kosong(df_kecil):
    df = df_kecil.copy()
    df["tahun_laporan_akhir"] = df["tahun_laporan_akhir"].astype(float)
    df.loc[df["id"] == 6, "tahun_laporan_akhir"] = float("nan")
    gantt = analisis.linimasa(df).set_index("id")
    assert gantt.loc[4, "akhir_gantt"] == pd.Timestamp("2026-01-01")
    assert gantt.loc[6, "akhir_gantt"] == pd.Timestamp("2023-06-11")


def test_linimasa_label_daerah_kosong_jadi_nasional(df_kecil):
    df = df_kecil.copy()
    df["daerah"] = df["daerah"].astype(object)
    df.loc[df["id"] == 3, "daerah"] = None
    df.loc[df["id"] == 6, "daerah"] = "  "
    gantt = analisis.linimasa(df).set_index("id")
    assert gantt.loc[3, "label"] == "Indonesia · nasional"
    assert gantt.loc[6, "label"] == "Irak · nasional"
    assert gantt["label"].notna().all()


def test_profil_negara(df_kecil):
    prof = analisis.profil_negara(df_kecil, "Indonesia")
    assert len(prof["tabel"]) == 1
    assert prof["ringkasan"]["hari"] == 15.0


def test_gabung_konflik_outer_dan_korelasi(df_kecil, df_konflik):
    gab = analisis.gabung_konflik(df_kecil, df_konflik, 2016, 2025)
    meksiko = gab[(gab["iso3"] == "MEX")].iloc[0]
    assert meksiko["shutdown"] == 0 and meksiko["korban"] == 8000          # hanya di UCDP, tetap masuk
    irak = gab[(gab["iso3"] == "IRQ")].iloc[0]
    assert irak["korban"] == 0 and irak["shutdown"] == 1                   # hanya di Access Now
    kor = analisis.korelasi_konflik(gab)
    assert kor["negara_tahun_konflik"] == 5                                # IND19, IND21, MMR21, MEX21, IDN19
    assert kor["dengan_shutdown"] == 4
    assert kor["persen"] == pytest.approx(80.0)


# ----------------------------------------------------------------------------
# siapkan_data.py: fungsi murni
# ----------------------------------------------------------------------------
def test_hitung_durasi():
    assert siapkan_data.hitung_durasi(pd.Timestamp("2019-08-22"), pd.Timestamp("2019-09-05"), None) == 15.0
    assert siapkan_data.hitung_durasi(pd.Timestamp("2019-08-22"), pd.Timestamp("2019-08-22"), None) == 1.0
    assert siapkan_data.hitung_durasi(pd.Timestamp("2019-08-22"), pd.NaT, "3") == 3.0
    assert siapkan_data.hitung_durasi(pd.Timestamp("2019-08-22"), pd.NaT, "0") == 1.0
    assert pd.isna(siapkan_data.hitung_durasi(pd.Timestamp("2019-08-22"), pd.NaT, "abc"))
    assert pd.isna(siapkan_data.hitung_durasi(pd.Timestamp("2019-08-22"), pd.NaT, None))


def test_hitung_durasi_tak_hingga_jadi_kosong():
    assert pd.isna(siapkan_data.hitung_durasi(pd.Timestamp("2019-08-22"), pd.NaT, "inf"))
    assert pd.isna(siapkan_data.hitung_durasi(pd.NaT, pd.NaT, float("inf")))


def test_daftar_platform():
    baris = pd.Series({"facebook_affected": "Yes", "twitter_affected": "No", "whatsapp_affected": "Yes",
                       "instagram_affected": "Unknown", "telegram_affected": "No", "other_affected": "TikTok Live"})
    assert siapkan_data.daftar_platform(baris) == "Facebook; WhatsApp; TikTok Live"
    kosong = pd.Series({"facebook_affected": "No", "other_affected": "None"})
    assert siapkan_data.daftar_platform(kosong) == ""


def _mentah(**ganti):
    dasar = {
        "country": "Indonesia", "start_date": "2016-09-15", "end_date": None, "area_name": "Nationwide",
        "shutdown_type": "Shutdown", "affected_network": "Broadband, Mobile", "shutdown_extent": "Service-based",
        "actual_cause": "Information control", "other_affected": "Grindr", "duration": None, "shutdown_status": "Ongoing",
        "geo_scope": "It affected locations in more than one state, province, or region", "gov_justification": "Other",
        "ordered_by": "Executive government", "election": "No", "violence": "No", "hr_abuse_reported": "No",
        "facebook_affected": "No", "twitter_affected": "No", "whatsapp_affected": "No", "instagram_affected": "No",
        "telegram_affected": "No", "event": "Grindr blocked", "info_source_link": "https://x", "start_date_type": "Estimated",
        "tahun_laporan": 2016,
    }
    dasar.update(ganti)
    return dasar


def test_gabungkan_duplikat_menyatukan_lembar_tahunan():
    mentah = pd.DataFrame([
        _mentah(tahun_laporan=2016), _mentah(tahun_laporan=2017), _mentah(tahun_laporan=2018, shutdown_status="Ended", end_date="2018-02-01"),
        _mentah(area_name="Papua", start_date="2019-08-22", actual_cause="Protests", tahun_laporan=2019),
    ])
    unik = siapkan_data.gabungkan_duplikat(mentah)
    assert len(unik) == 2
    grindr = unik[unik["area_name"] == "Nationwide"].iloc[0]
    assert (grindr["tahun_laporan_awal"], grindr["tahun_laporan_akhir"]) == (2016, 2018)
    assert grindr["shutdown_status"] == "Ended"           # nilai lembar terbaru yang dipakai


def test_rapikan_menerjemahkan_dan_memetakan_negara():
    mentah = pd.DataFrame([_mentah(), _mentah(country="Iran (Islamic Republic of)", area_name="Tehran", start_date="2019-11-16",
                                             end_date="2019-11-23", actual_cause="Protests", shutdown_type="Shutdown",
                                             shutdown_extent="Full network", gov_justification="National security/ Counter-terrorism",
                                             violence="Yes", tahun_laporan=2019)])
    unik = siapkan_data.gabungkan_duplikat(mentah)
    bersih = siapkan_data.rapikan(unik)
    assert bersih.columns.tolist() == siapkan_data.KOLOM_KELUARAN
    iran = bersih[bersih["negara"] == "Iran"].iloc[0]
    assert iran["iso3"] == "IRN" and iran["wilayah"] == "Timur Tengah"
    assert iran["pemicu"] == "Unjuk rasa" and iran["alasan_pemerintah"] == "Keamanan nasional / terorisme"
    assert iran["durasi_hari"] == 8.0 and iran["status"] == "Selesai" and iran["kekerasan"] == "Ya"
    indo = bersih[bersih["negara"] == "Indonesia"].iloc[0]
    assert indo["status"] == "Berlangsung" and indo["platform"] == "Grindr" and bool(indo["tanggal_perkiraan"]) is True
    assert indo["cakupan_layanan"] == "Platform tertentu"


# ----------------------------------------------------------------------------
# ioda.py: parser tanpa jaringan
# ----------------------------------------------------------------------------
def test_urai_ringkasan():
    data = [{"scores": {"bgp.median": 10.5, "overall": 99.0}, "event_cnt": 3, "entity": {"code": "ID", "name": "Indonesia", "type": "country"}}]
    df = ioda.urai_ringkasan(data)
    assert df.iloc[0]["kode"] == "ID" and df.iloc[0]["jumlah_kejadian"] == 3
    assert df.iloc[0]["skor_total"] == 99.0 and df.iloc[0]["skor_ping"] == 0.0
    assert ioda.urai_ringkasan([]).empty


def test_urai_kejadian_urut_terbaru():
    data = [
        {"location": "country/ID", "location_name": "Indonesia", "start": 1700000000, "duration": 600, "datasource": "bgp", "score": 5},
        {"location": "country/ID", "location_name": "Indonesia", "start": 1700100000, "duration": 1800, "datasource": "ping-slash24", "score": 7, "overlaps_window": True},
    ]
    df = ioda.urai_kejadian(data)
    assert df.iloc[0]["sumber"] == "ping-slash24" and df.iloc[0]["durasi_menit"] == 30.0
    assert bool(df.iloc[0]["sedang_berlangsung"]) is True
    assert (df.iloc[0]["selesai"] - df.iloc[0]["mulai"]).total_seconds() == 1800


def test_urai_kejadian_dan_ringkasan_melewati_data_cacat():
    kejadian = ioda.urai_kejadian([
        {"location": "country/ID", "start": None, "duration": 600},
        {"location": "country/ID", "duration": 600},
        {"location": "country/ID", "start": 1_700_000_000, "duration": 600},
    ])
    assert len(kejadian) == 1
    assert kejadian.iloc[0]["mulai"].year == 2023
    ringkas = ioda.urai_ringkasan([{"entity": None, "scores": None, "event_cnt": 2}])
    assert ringkas.iloc[0]["jumlah_kejadian"] == 2
    assert ringkas.iloc[0]["kode"] == ""


def test_urai_sinyal_melewati_sumber_berobjek_dan_normalisasi():
    data = [[
        {"datasource": "bgp", "from": 1700000000, "step": 3600, "values": [100, 50, None, 100]},
        {"datasource": "ping-slash24-loss", "from": 1700000000, "step": 3600, "values": [[{"agg_values": {"loss_pct": 1}}]]},
    ]]
    df = ioda.urai_sinyal(data)
    assert set(df["sumber"]) == {"bgp"} and len(df) == 4
    assert (df["waktu"].iloc[1] - df["waktu"].iloc[0]).total_seconds() == 3600
    norm = ioda.normalisasi_sinyal(df)
    assert norm["relatif"].iloc[1] == pytest.approx(0.5)
    assert ioda.normalisasi_sinyal(pd.DataFrame(columns=["waktu", "sumber", "nilai"])).empty


# ----------------------------------------------------------------------------
# negara.py
# ----------------------------------------------------------------------------
def test_info_negara():
    assert info_negara("Indonesia") == ("IDN", "Indonesia", "Asia")
    assert info_negara("Iran (Islamic Republic of)")[0] == "IRN"
    assert info_negara("Cameroon; Central African Republic")[0] == "CMR"
    assert info_negara("Narnia") == ("", "Narnia", "Lainnya")
    assert nama_dari_iso3("MMR") == "Myanmar" and nama_dari_iso2("ID") == "Indonesia"
    assert nama_dari_iso2("ZZ", "Zeta") == "Zeta"


def test_nama_dari_kode_iso_tidak_peka_huruf():
    assert nama_dari_iso2("id") == "Indonesia"
    assert nama_dari_iso2(" ID ") == "Indonesia"
    assert nama_dari_iso3("mmr") == "Myanmar"
    assert nama_dari_iso2(None, "Cadangan") == "Cadangan"


def test_peta_negara_konsisten():
    for nama, (iso3, nama_id, wilayah) in PETA_NEGARA.items():
        assert len(iso3) == 3 and iso3.isupper(), nama
        assert nama_id and wilayah in {"Asia", "Afrika", "Eropa", "Amerika", "Timur Tengah", "Oseania"}


# ----------------------------------------------------------------------------
# Konsistensi file di data/
# ----------------------------------------------------------------------------
def test_data_shutdown_valid():
    df = muat_data.muat_shutdown()
    assert len(df) > 1500
    assert df["iso3"].str.len().eq(3).all()
    assert df["pemicu"].isin(analisis.URUTAN_PEMICU).all()
    assert df["mulai"].notna().all()
    assert (df["tahun_laporan_awal"] <= df["tahun_laporan_akhir"]).all()
    assert df["id"].is_unique
    assert (df[df["negara"] == "Indonesia"]["pemicu"] == "Unjuk rasa").sum() >= 3     # Papua 2019, 2021, protes 2025
    # hasil penggabungan harus mendekati jumlah laporan tahunan Access Now (2025: 313)
    aktif = analisis.aktif_per_tahun(df, 2025, 2025)
    assert 300 <= aktif.loc[0, "aktif"] <= 330


def test_data_konflik_dan_potret_ioda():
    kf = muat_data.muat_konflik()
    assert {"iso3", "negara", "tahun", "korban"} <= set(kf.columns)
    assert kf["tahun"].min() >= 2016
    ring = muat_data.muat_potret_ioda("ringkasan_30hari")
    assert not ring.empty and "skor_total" in ring.columns
    sinyal = muat_data.muat_potret_ioda("sinyal_indonesia_7hari")
    assert not sinyal.empty and str(sinyal["waktu"].dt.tz) == "UTC"
    assert muat_data.muat_potret_ioda("tidak_ada").empty


def test_daftar_platform_tidak_peka_huruf_dan_lewati_na():
    baris = pd.Series({"facebook_affected": "yes", "twitter_affected": "YES ", "whatsapp_affected": "no",
                       "other_affected": "N/A"})
    assert siapkan_data.daftar_platform(baris) == "Facebook; X/Twitter"
    assert siapkan_data.daftar_platform(pd.Series({"other_affected": "-"})) == ""


def test_info_negara_kosong_tidak_jadi_nan():
    assert info_negara(float("nan")) == ("", "Tidak diketahui", "Lainnya")
    assert info_negara(None) == ("", "Tidak diketahui", "Lainnya")
    assert info_negara("  ") == ("", "Tidak diketahui", "Lainnya")


def test_urai_kejadian_epoch_teks_berdesimal():
    data = [
        {"location": "country/ID", "start": "1731900000.0", "duration": "3600.0", "score": 5},
        {"location": "country/ID", "start": "bukan-angka", "duration": 60},
    ]
    df = ioda.urai_kejadian(data)
    assert len(df) == 1
    assert df.loc[0, "mulai"] == pd.Timestamp(1731900000, unit="s", tz="UTC")
    assert df.loc[0, "durasi_menit"] == 60.0


def test_urai_sinyal_melewati_seri_null():
    data = [[None, {"datasource": "bgp", "from": 0, "step": 300, "values": [10, 12]}], None]
    df = ioda.urai_sinyal(data)
    assert list(df["sumber"]) == ["bgp", "bgp"]
    assert list(df["nilai"]) == [10.0, 12.0]


def test_per_tahun_pemicu_kosong_tetap_terhitung(df_kecil):
    df = df_kecil.copy()
    df.loc[0, "pemicu"] = None
    hasil = analisis.per_tahun(df, "pemicu")
    assert hasil["jumlah"].sum() == len(df)
    assert "Tidak diketahui" in set(hasil["pemicu"])


def test_gabung_konflik_iso3_kosong_tidak_hilang(df_kecil, df_konflik):
    df = df_kecil.copy()
    df.loc[5, "iso3"] = None
    gab = analisis.gabung_konflik(df, df_konflik, 2016, 2025)
    assert gab["shutdown"].sum() == len(df)
    assert "Irak" in set(gab["negara"])


def test_muat_shutdown_tahun_kosong_diisi_dari_tanggal_mulai(tmp_path):
    df = muat_data.muat_shutdown().head(3).copy()
    df["tahun"] = df["tahun"].astype("float")
    df.loc[df.index[0], "tahun"] = None
    df.loc[df.index[1], ["tahun", "mulai"]] = [None, None]
    path = tmp_path / "shutdown.csv"
    df.to_csv(path, index=False)
    hasil = muat_data.muat_shutdown(path)
    assert len(hasil) == 2
    assert hasil["tahun"].iloc[0] == pd.Timestamp(df["mulai"].iloc[0]).year


def test_profil_negara_platform_spasi_tidak_dihitung(df_kecil):
    df = df_kecil.copy()
    df["platform"] = ["", "", "   ", "", "", ""]
    prof = analisis.profil_negara(df, "Indonesia")
    assert prof["platform"].empty


def test_peringkat_negara_seri_berbagi_peringkat():
    df = pd.DataFrame({
        "id": range(5),
        "negara": ["A", "A", "B", "C", "D"],
        "iso3": ["AAA", "AAA", "BBB", "CCC", "DDD"],
        "wilayah": ["Asia"] * 5,
        "durasi_hari": [1.0] * 5,
        "tahun": [2020] * 5,
        "pemicu": ["Pemilu"] * 5,
    })
    assert analisis.peringkat_negara(df, "A") == (1, 2)
    # B, C, dan D sama-sama satu pemutusan: semuanya peringkat 2, bukan 2/3/4 menurut urutan baris.
    assert [analisis.peringkat_negara(df, n)[0] for n in ["B", "C", "D"]] == [2, 2, 2]


def test_urai_ringkasan_angka_teks_dan_sampah():
    ringkas = ioda.urai_ringkasan([
        {"entity": {"code": "ID"}, "scores": {"overall": "1234.5", "bgp.median": "NaN"}, "event_cnt": "3.0"},
        {"entity": {"code": "MM"}, "scores": {"overall": "n/a"}, "event_cnt": "banyak"},
    ])
    assert ringkas["jumlah_kejadian"].tolist() == [3, 0]
    assert ringkas["skor_total"].tolist() == [1234.5, 0.0]
    assert ringkas.iloc[0]["skor_bgp"] == 0.0


def test_urai_kejadian_skor_cacat_tidak_menggagalkan_semua():
    df = ioda.urai_kejadian([
        {"location": "country/ID", "start": 1_700_000_000, "duration": 600, "score": "tinggi"},
        {"location": "country/MM", "start": 1_700_000_600, "duration": 600, "score": "42.5"},
    ])
    assert len(df) == 2
    assert sorted(df["skor"].tolist()) == [0.0, 42.5]


def test_urai_kejadian_durasi_negatif_dan_tak_hingga():
    df = ioda.urai_kejadian([
        {"location": "country/ID", "start": 1_700_000_000, "duration": -600},
        {"location": "country/ID", "start": 1_700_000_000, "duration": "inf"},
    ])
    assert len(df) == 1
    assert df.iloc[0]["durasi_menit"] == 0.0
    assert df.iloc[0]["selesai"] == df.iloc[0]["mulai"]


def test_per_kategori_nilai_kosong_tetap_dihitung():
    df = pd.DataFrame({"pemicu": ["Pemilu", None, "Pemilu", float("nan")]})
    hasil = analisis.per_kategori(df, "pemicu")
    assert hasil["jumlah"].sum() == 4
    assert hasil["persen"].sum() == pytest.approx(100.0)
    assert "Tidak diketahui" in set(hasil["pemicu"])


def test_pemicu_vs_alasan_alasan_kosong_tetap_masuk_sankey():
    df = pd.DataFrame({"pemicu": ["Pemilu"] * 6, "alasan_pemerintah": [None] * 6})
    hasil = analisis.pemicu_vs_alasan(df, minimal=5)
    assert len(hasil) == 1
    assert hasil.loc[0, "alasan_pemerintah"] == "Tidak diketahui"
    assert hasil.loc[0, "jumlah"] == 6


def test_urai_sinyal_langkah_teks_dan_nilai_bool():
    data = [
        [
            {"datasource": "bgp", "from": "0", "step": "300.0", "values": [10, 12]},
            {"datasource": "aneh", "from": 0, "step": 300, "values": [True, False]},
            {"datasource": "ping-slash24", "from": 0, "step": 0, "values": [5, 6]},
        ]
    ]
    df = ioda.urai_sinyal(data)
    assert list(df["sumber"]) == ["bgp", "bgp"]
    assert df["waktu"].iloc[1] - df["waktu"].iloc[0] == pd.Timedelta(seconds=300)


def test_top_negara_dan_linimasa_batas_negatif_kosong(df_kecil):
    assert analisis.top_negara(df_kecil, n=-1).empty
    assert analisis.linimasa(df_kecil, maks=-2).empty
    assert len(analisis.top_negara(df_kecil, n=2)) == 2


def test_per_negara_jumlah_seri_urut_nama():
    baris = []
    for i in range(60):
        for _ in range(i % 3 + 1):
            baris.append({"id": len(baris), "negara": f"N{i:02d}", "iso3": f"X{i:02d}", "wilayah": "Asia",
                          "tahun": 2020, "durasi_hari": 1.0, "pemicu": "Pemilu"})
    hasil = analisis.per_negara(pd.DataFrame(baris))
    teratas = hasil[hasil["jumlah"] == 3]["negara"].tolist()
    assert teratas == sorted(teratas)
    assert hasil["jumlah"].is_monotonic_decreasing


def test_urai_sinyal_nilai_tak_hingga_jadi_kosong():
    data = [[{"datasource": "bgp", "from": 0, "step": 300, "values": [10, float("inf"), float("nan"), 12]}]]
    df = ioda.urai_sinyal(data)
    assert len(df) == 4
    assert df["nilai"].isna().tolist() == [False, True, True, False]
    rel = ioda.normalisasi_sinyal(df)["relatif"].dropna()
    assert rel.between(0, 2).all()


def test_urai_kejadian_bendera_berlangsung_teks():
    data = [
        {"location": "country/ID", "start": 1731900000, "duration": 60, "overlaps_window": "false"},
        {"location": "country/ID", "start": 1731900600, "duration": 60, "overlaps_window": "true"},
        {"location": "country/ID", "start": 1731901200, "duration": 60, "overlaps_window": None},
    ]
    df = ioda.urai_kejadian(data).sort_values("mulai")
    assert df["sedang_berlangsung"].tolist() == [False, True, False]


def test_ringkasan_negara_kosong_semua_tidak_error():
    df = pd.DataFrame({
        "id": [1, 2], "negara": [None, None], "durasi_hari": [1.0, 2.0], "kekerasan": ["Ya", "Tidak"],
        "pemicu": ["Pemilu", "Lainnya"], "status": ["Selesai", "Selesai"],
    })
    hasil = analisis.ringkasan(df)
    assert hasil["jumlah"] == 2
    assert hasil["negara_teratas"] == "-"
    assert hasil["jumlah_teratas"] == 0


def test_pemicu_vs_alasan_seri_urut_nama():
    df = pd.DataFrame({
        "pemicu": [f"P{i % 20:02d}" for i in range(200)],
        "alasan_pemerintah": [f"A{(i // 20) % 3}" for i in range(200)],
    })
    hasil = analisis.pemicu_vs_alasan(df, minimal=1)
    kunci = list(zip(-hasil["jumlah"], hasil["pemicu"], hasil["alasan_pemerintah"]))
    assert kunci == sorted(kunci)


def test_linimasa_label_negara_kosong_tetap_ada(df_kecil):
    df = df_kecil.copy()
    df["negara"] = df["negara"].astype(object)
    df.loc[df["id"] == 3, "negara"] = None
    gantt = analisis.linimasa(df).set_index("id")
    assert gantt.loc[3, "label"].startswith("Tidak diketahui · ")
    assert gantt["label"].notna().all()


def test_nama_negara_cadangan_nan_pakai_kode():
    assert nama_dari_iso3("XYZ", float("nan")) == "XYZ"
    assert nama_dari_iso2("QQ", float("nan")) == "QQ"
    assert nama_dari_iso3("IDN", float("nan")) == "Indonesia"


def test_platform_per_tahun_kosong_tetap_punya_kolom(df_kecil):
    pp = analisis.platform_per_tahun(df_kecil.iloc[0:0])
    assert pp.empty
    assert pp.columns.tolist() == ["tahun", "platform", "jumlah"]


def test_linimasa_durasi_inf_dianggap_satu_hari(df_kecil):
    df = df_kecil.copy()
    df.loc[df["id"] == 6, "durasi_hari"] = float("inf")
    df.loc[df["id"] == 6, "selesai"] = pd.NaT
    gantt = analisis.linimasa(df).set_index("id")
    assert gantt.loc[6, "akhir_gantt"] == pd.Timestamp("2023-06-11")
    assert len(gantt) == 6


def test_gabung_konflik_korban_inf_dan_teks_jadi_nol(df_kecil, df_konflik):
    kf = df_konflik.copy().astype({"korban": object})
    kf.loc[kf["iso3"] == "MEX", "korban"] = float("inf")
    kf.loc[kf["iso3"] == "IDN", "korban"] = "n/a"
    gab = analisis.gabung_konflik(df_kecil, kf, 2016, 2025)
    assert gab.loc[gab["iso3"] == "MEX", "korban"].iloc[0] == 0
    assert gab.loc[gab["iso3"] == "IDN", "korban"].iloc[0] == 0
    assert gab.loc[(gab["iso3"] == "MMR") & (gab["tahun"] == 2021), "korban"].iloc[0] == 5000


def test_urai_ringkasan_lewati_entri_bukan_objek():
    ringkas = ioda.urai_ringkasan([None, "rusak", {"entity": {"code": "ID", "name": "Indonesia"}, "event_cnt": 3}])
    assert ringkas["kode"].tolist() == ["ID"]
    assert ringkas["jumlah_kejadian"].tolist() == [3]


def test_ringkasan_negara_teratas_seri_urut_abjad():
    # 300 negara dengan jumlah 1-3; quicksort bawaan mengacak urutan negara yang jumlahnya sama.
    nama = [f"N{i:03d}" for i in range(300)]
    baris = []
    for i, nm in enumerate(nama):
        baris += [nm] * (3 if i % 4 in (2, 3) else 1 + i % 2)
    df = pd.DataFrame({"negara": baris, "kekerasan": "Ya", "durasi_hari": 1.0, "pemicu": "Pemilu", "status": "Selesai"})
    hasil = analisis.ringkasan(df)
    assert hasil["negara_teratas"] == "N002"
    assert hasil["jumlah_teratas"] == 3


def test_peta_tidak_peka_huruf_besar():
    assert siapkan_data._peta("yes", siapkan_data.YA_TIDAK) == "Ya"
    assert siapkan_data._peta(" NO ", siapkan_data.YA_TIDAK) == "Tidak"
    assert siapkan_data._peta("Lain", siapkan_data.YA_TIDAK) == "Lain"


def test_urai_sinyal_tanpa_waktu_awal_dilewati():
    data = [[
        {"datasource": "bgp", "from": None, "step": 300, "values": [1, 2]},
        {"datasource": "ping-slash24", "step": 300, "values": [3, 4]},
        {"datasource": "merit-nt", "from": 1731900000, "step": 300, "values": [5]},
    ]]
    df = ioda.urai_sinyal(data)
    assert df["sumber"].tolist() == ["merit-nt"]
    assert df["waktu"].min().year >= 2024


def test_urai_kejadian_durasi_nan_tetap_disimpan():
    data = [
        {"location": "country/ID", "start": 1731900000, "duration": float("nan"), "datasource": "bgp"},
        {"location": "country/IR", "start": 1731900600, "duration": None, "datasource": "ping-slash24"},
    ]
    df = ioda.urai_kejadian(data)
    assert len(df) == 2
    assert (df["durasi_menit"] == 0).all()
    assert (df["selesai"] == df["mulai"]).all()


def test_urai_kejadian_mulai_sama_tetap_urutan_api():
    data = [
        {"location": f"country/X{i}", "start": 1_700_000_000 + (i % 3) * 600, "duration": 60}
        for i in range(60)
    ]
    df = ioda.urai_kejadian(data)
    for _, grup in df.groupby("mulai"):
        nomor = [int(x.split("X")[1]) for x in grup["lokasi"]]
        assert nomor == sorted(nomor)


@pytest.mark.parametrize("hari", [-3, -0.5, float("inf")])
def test_kategori_durasi_negatif_atau_tak_hingga(hari):
    assert analisis.kategori_durasi(hari) == "Tidak diketahui"


def test_aktif_per_tahun_rentang_terbalik_tetap_punya_kolom(df_kecil):
    hasil = analisis.aktif_per_tahun(df_kecil, 2025, 2020)
    assert hasil.empty
    assert list(hasil.columns) == ["tahun", "aktif", "dimulai"]


def test_urai_ioda_teks_null_jadi_string_kosong():
    ringkas = ioda.urai_ringkasan([{"entity": {"code": None, "name": None, "type": None}, "scores": {}, "event_cnt": 1}])
    assert ringkas.iloc[0][["kode", "nama_en", "tipe"]].tolist() == ["", "", ""]
    kejadian = ioda.urai_kejadian([{"location": None, "location_name": None, "start": 1700000000, "duration": 60, "datasource": None}])
    assert kejadian.iloc[0][["lokasi", "nama_en", "sumber"]].tolist() == ["", "", ""]
    # kolom teks harus bisa dipakai dengan .str tanpa error
    assert kejadian["lokasi"].str.startswith("country").tolist() == [False]


def test_linimasa_selesai_sebelum_mulai_dianggap_kosong(df_kecil):
    df = df_kecil.copy()
    df.loc[1, "mulai"] = pd.Timestamp("2024-05-10")
    df.loc[1, "selesai"] = pd.Timestamp("2024-05-01")
    df.loc[1, "durasi_hari"] = 3.0
    hasil = analisis.linimasa(df).set_index("id")
    baris = hasil.loc[df.loc[1, "id"]]
    assert baris["akhir_gantt"] > baris["mulai"]
    # selesai dihitung dari durasi: mulai + (3 - 1) hari, lalu +1 hari supaya bar minimal 1 hari
    assert baris["akhir_gantt"] == pd.Timestamp("2024-05-13")


def test_muat_shutdown_angka_teks_jadi_kosong(tmp_path):
    df = muat_data.muat_shutdown().head(3).copy()
    df = df.astype({"durasi_hari": "object", "tahun_laporan_akhir": "object"})
    df.loc[df.index[0], "durasi_hari"] = "-"
    df.loc[df.index[1], "tahun_laporan_akhir"] = "?"
    path = tmp_path / "shutdown.csv"
    df.to_csv(path, index=False)
    hasil = muat_data.muat_shutdown(path)
    assert pd.isna(hasil["durasi_hari"].iloc[0]) and pd.isna(hasil["tahun_laporan_akhir"].iloc[1])
    # kolom angka tetap bisa dijumlahkan dan difilter per tahun aktif
    assert analisis.ringkasan(hasil)["hari"] >= 0
    assert len(analisis.filter_data(hasil, 2000, 2030, dasar_tahun="aktif")) >= 1


def test_info_negara_tidak_peka_huruf():
    assert info_negara("INDIA") == ("IND", "India", "Asia")
    assert info_negara(" indonesia ") == ("IDN", "Indonesia", "Asia")
    assert info_negara("myanmar; Laos")[0] == "MMR"
    assert info_negara("Narnia") == ("", "Narnia", "Lainnya")


def test_filter_data_kategori_kosong_ikut_pilihan_tidak_diketahui(df_kecil):
    df = df_kecil.copy()
    df.loc[df.index[0], "pemicu"] = None
    df.loc[df.index[1], "jenis"] = None
    hasil = analisis.filter_data(df, 2016, 2025, pemicu=["Tidak diketahui"], jenis=["Pemutusan", "Tidak diketahui"])
    assert list(hasil["id"]) == [1]
    hasil = analisis.filter_data(df, 2016, 2025, jenis=["Tidak diketahui"])
    assert list(hasil["id"]) == [2]
    # pilihan lain tetap tidak menyertakan baris kosong
    assert 1 not in set(analisis.filter_data(df, 2016, 2025, pemicu=["Unjuk rasa"])["id"])


def test_muat_shutdown_durasi_inf_dan_negatif_jadi_kosong(tmp_path):
    df = muat_data.muat_shutdown().head(3).copy()
    df.loc[df.index[0], "durasi_hari"] = float("inf")
    df.loc[df.index[1], "durasi_hari"] = -4.0
    df.loc[df.index[2], "durasi_hari"] = 2.0
    path = tmp_path / "shutdown.csv"
    df.to_csv(path, index=False)
    hasil = muat_data.muat_shutdown(path)
    assert pd.isna(hasil["durasi_hari"].iloc[0]) and pd.isna(hasil["durasi_hari"].iloc[1])
    assert hasil["durasi_hari"].iloc[2] == 2.0
    ring = analisis.ringkasan(hasil)
    assert ring["hari"] == 2.0 and ring["median_hari"] == 2.0


def test_urai_sinyal_datasource_null_jadi_string_kosong():
    data = [[{"datasource": None, "values": [10, 20], "step": 300, "from": 1_700_000_000}]]
    df = ioda.urai_sinyal(data)
    assert list(df["sumber"]) == ["", ""]
    hasil = ioda.normalisasi_sinyal(df)
    assert hasil["relatif"].notna().all()


def test_rapikan_tanggal_perkiraan_tidak_peka_huruf():
    mentah = pd.DataFrame([
        _mentah(start_date_type="estimated "),
        _mentah(area_name="Papua", start_date="2019-08-22", start_date_type="ESTIMATED", tahun_laporan=2019),
        _mentah(area_name="Aceh", start_date="2020-01-05", start_date_type="Exact", tahun_laporan=2020),
    ])
    bersih = siapkan_data.rapikan(siapkan_data.gabungkan_duplikat(mentah))
    perkiraan = bersih.set_index("daerah")["tanggal_perkiraan"]
    assert bool(perkiraan["Nationwide"]) is True and bool(perkiraan["Papua"]) is True
    assert bool(perkiraan["Aceh"]) is False


def test_per_bulan_selalu_12_bulan_berurutan(df_kecil):
    hasil = analisis.per_bulan(df_kecil)
    assert list(hasil["bulan"]) == analisis.NAMA_BULAN
    # df_kecil: Agu x2 (2019), Mei, Feb, Mar (2021), Jun (2023)
    assert dict(zip(hasil["bulan"], hasil["jumlah"])) == {
        "Jan": 0, "Feb": 1, "Mar": 1, "Apr": 0, "Mei": 1, "Jun": 1,
        "Jul": 0, "Agu": 2, "Sep": 0, "Okt": 0, "Nov": 0, "Des": 0,
    }


def test_per_bulan_melewati_tanggal_kosong():
    df = pd.DataFrame({"mulai": pd.to_datetime(["2020-01-05", None, "2021-01-09"])})
    hasil = analisis.per_bulan(df)
    assert int(hasil["jumlah"].sum()) == 2
    assert int(hasil.loc[hasil["bulan"] == "Jan", "jumlah"].iloc[0]) == 2


def test_terlama_urut_dari_durasi_terpanjang(df_kecil):
    hasil = analisis.terlama(df_kecil, n=3)
    assert list(hasil["durasi_hari"]) == [213.0, 15.0, 3.0]
    assert hasil["negara"].iloc[0] == "India"


def test_terlama_melewati_durasi_kosong_dan_batas_negatif(df_kecil):
    assert analisis.terlama(df_kecil, n=-1).empty
    semua = analisis.terlama(df_kecil, n=100)
    # satu baris di df_kecil durasinya NaN
    assert len(semua) == len(df_kecil) - 1
    # durasi seri (1 hari) urut menurut tanggal mulai
    satu_hari = semua[semua["durasi_hari"] == 1.0]
    assert list(satu_hari["mulai"]) == sorted(satu_hari["mulai"])


def test_cari_semua_kata_harus_ada(df_kecil):
    df = df_kecil.assign(daerah=["Kashmir", "Manipur", "Papua", "", "Rakhine", ""])
    assert list(analisis.cari(df, "india KASHMIR")["id"]) == [1]
    assert list(analisis.cari(df, "  papua ")["negara"]) == ["Indonesia"]
    assert analisis.cari(df, "india papua").empty


def test_cari_kata_kosong_mengembalikan_semua(df_kecil):
    assert len(analisis.cari(df_kecil, "")) == len(df_kecil)
    assert len(analisis.cari(df_kecil, None)) == len(df_kecil)
    # karakter regex diperlakukan sebagai teks biasa
    assert analisis.cari(df_kecil, "(").empty


def test_bandingkan_negara_dua_kolom_berdampingan(df_kecil):
    hasil = analisis.bandingkan_negara(df_kecil, "India", "Myanmar")
    assert list(hasil.columns) == ["metrik", "India", "Myanmar"]
    baris = hasil.set_index("metrik")
    assert baris.loc["Pemutusan", "India"] == "2"
    assert baris.loc["Total hari gelap", "India"] == "216.0"
    assert baris.loc["Masih berlangsung", "Myanmar"] == "1"
    assert baris.loc["Pemicu utama", "Myanmar"] in {"Instabilitas politik", "Unjuk rasa"}
    assert baris.loc["Tahun pertama", "India"] == "2019"


def test_bandingkan_negara_tanpa_data_tetap_tampil(df_kecil):
    hasil = analisis.bandingkan_negara(df_kecil, "India", "Atlantis").set_index("metrik")
    assert hasil.loc["Pemutusan", "Atlantis"] == "0"
    assert hasil.loc["Pemicu utama", "Atlantis"] == "-"


def test_perubahan_tahunan_isi_tahun_kosong_dan_persen(df_kecil):
    hasil = analisis.perubahan_tahunan(df_kecil)
    assert list(hasil["tahun"]) == [2019, 2020, 2021, 2022, 2023]
    assert list(hasil["jumlah"]) == [2, 0, 3, 0, 1]
    assert pd.isna(hasil.loc[0, "selisih"]) and pd.isna(hasil.loc[0, "persen"])
    assert hasil.loc[1, "persen"] == -100.0
    # Dari 0 ke 3: selisih ada, persen tidak terdefinisi.
    assert hasil.loc[2, "selisih"] == 3 and pd.isna(hasil.loc[2, "persen"])


def test_perubahan_tahunan_data_kosong(df_kecil):
    assert analisis.perubahan_tahunan(df_kecil.iloc[0:0]).empty


def test_pemicu_per_wilayah_tiap_baris_100_persen(df_kecil):
    hasil = analisis.pemicu_per_wilayah(df_kecil)
    assert set(hasil.index) == {"Asia", "Timur Tengah"}
    assert hasil.sum(axis=1).round(0).eq(100).all()
    assert hasil.loc["Asia", "Unjuk rasa"] == 60.0
    assert hasil.loc["Timur Tengah", "Ujian sekolah"] == 100.0
    # Urutan kolom mengikuti URUTAN_PEMICU (Unjuk rasa sebelum Ujian sekolah).
    assert list(hasil.columns).index("Unjuk rasa") < list(hasil.columns).index("Ujian sekolah")


def test_pemicu_per_wilayah_kosong(df_kecil):
    assert analisis.pemicu_per_wilayah(df_kecil.iloc[0:0]).empty


def test_insight_otomatis_isi_kalimat(df_kecil):
    kalimat = analisis.insight_otomatis(df_kecil)
    assert kalimat[0] == "Tahun tersibuk: 2021 dengan 3 pemutusan dimulai."
    assert any(k.startswith("India menyumbang 33%") for k in kalimat)
    assert any("unjuk rasa (3 kasus)" in k for k in kalimat)
    # Durasi diketahui: 213, 3, 15, 1, 1 -> 2 dari 5 lebih dari seminggu.
    assert any(k.startswith("40% pemutusan") for k in kalimat)


def test_insight_otomatis_kosong_dan_tanpa_durasi(df_kecil):
    assert analisis.insight_otomatis(df_kecil.iloc[0:0]) == []
    tanpa_durasi = df_kecil.assign(durasi_hari=float("nan"))
    assert not any("seminggu" in k for k in analisis.insight_otomatis(tanpa_durasi))
