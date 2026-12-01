"""
analisis.py - Fungsi analisis murni (pandas, tanpa Streamlit) untuk dataset pemutusan internet.

Semua fungsi menerima DataFrame hasil `muat_data.muat_shutdown()` dan mengembalikan DataFrame/dict baru,
tanpa mengubah masukan. Karena tidak menyentuh Streamlit, semuanya dapat diuji dengan pytest (lihat tests/).
"""

from __future__ import annotations

import pandas as pd

URUTAN_PEMICU = [
    "Unjuk rasa", "Konflik bersenjata", "Kekerasan komunal", "Instabilitas politik", "Pemilu",
    "Kontrol informasi", "Ujian sekolah", "Hari besar/peringatan", "Kunjungan pejabat", "Lainnya", "Tidak diketahui",
]
PEMICU_KERUSUHAN = ["Unjuk rasa", "Konflik bersenjata", "Kekerasan komunal", "Instabilitas politik", "Pemilu"]


def filter_data(
    df: pd.DataFrame,
    tahun_awal: int,
    tahun_akhir: int,
    pemicu: list[str] | None = None,
    wilayah: list[str] | None = None,
    jenis: list[str] | None = None,
    hanya_seluruh_jaringan: bool = False,
    dasar_tahun: str = "mulai",
) -> pd.DataFrame:
    """Saring menurut rentang tahun, pemicu, wilayah, jenis.

    dasar_tahun="mulai"  : pemutusan dihitung pada tahun ia dimulai (kolom `tahun`).
    dasar_tahun="aktif"  : pemutusan dihitung jika ia tercatat aktif dalam rentang (laporan tahunan Access Now),
                           yakni rentang tahun_laporan_awal..tahun_laporan_akhir bersinggungan dengan rentang filter.
    """
    if dasar_tahun == "aktif":
        topeng = (df["tahun_laporan_awal"] <= tahun_akhir) & (df["tahun_laporan_akhir"] >= tahun_awal)
    else:
        topeng = df["tahun"].between(tahun_awal, tahun_akhir)
    # Sel kategori kosong ditampilkan sebagai "Tidak diketahui" di grafik; pilihan yang sama di sidebar
    # harus ikut menyaringnya, kalau tidak baris itu hilang diam-diam dari peta dan KPI.
    if pemicu is not None:
        topeng &= df["pemicu"].fillna("Tidak diketahui").isin(pemicu)
    if wilayah is not None:
        topeng &= df["wilayah"].fillna("Tidak diketahui").isin(wilayah)
    if jenis is not None:
        topeng &= df["jenis"].fillna("Tidak diketahui").isin(jenis)
    if hanya_seluruh_jaringan:
        topeng &= df["cakupan_layanan"] != "Platform tertentu"
    return df[topeng].copy()


def ringkasan(df: pd.DataFrame) -> dict:
    """Angka-angka utama untuk baris KPI."""
    if df.empty:
        return {
            "jumlah": 0, "negara": 0, "hari": 0.0, "median_hari": 0.0, "persen_kekerasan": 0.0,
            "persen_kerusuhan": 0.0, "negara_teratas": "-", "jumlah_teratas": 0, "berlangsung": 0,
        }
    # Negara kosong tidak bisa jadi "negara teratas"; kalau semuanya kosong, tampilkan "-" alih-alih IndexError.
    # mergesort: negara dengan jumlah seri tetap urut abjad, jadi "negara teratas" tidak acak.
    per_negara = df.groupby("negara").size().sort_values(ascending=False, kind="mergesort")
    kekerasan_diketahui = df[df["kekerasan"].isin(["Ya", "Tidak"])]
    return {
        "jumlah": len(df),
        "negara": int(df["negara"].nunique()),
        "hari": float(df["durasi_hari"].fillna(0).sum()),
        "median_hari": float(df["durasi_hari"].median()) if df["durasi_hari"].notna().any() else 0.0,
        "persen_kekerasan": float((kekerasan_diketahui["kekerasan"] == "Ya").mean() * 100) if len(kekerasan_diketahui) else 0.0,
        "persen_kerusuhan": float(df["pemicu"].isin(PEMICU_KERUSUHAN).mean() * 100),
        "negara_teratas": str(per_negara.index[0]) if len(per_negara) else "-",
        "jumlah_teratas": int(per_negara.iloc[0]) if len(per_negara) else 0,
        "berlangsung": int((df["status"] == "Berlangsung").sum()),
    }


def per_tahun(df: pd.DataFrame, pecah: str | None = "pemicu") -> pd.DataFrame:
    """Jumlah pemutusan per tahun mulai, opsional dipecah per kolom kategori (pemicu/jenis/wilayah)."""
    if pecah:
        # Kategori kosong diberi label agar total per tahun tetap sama dengan jumlah pemutusan.
        kategori = df[pecah].fillna("Tidak diketahui")
        hasil = df.assign(**{pecah: kategori}).groupby(["tahun", pecah]).size().reset_index(name="jumlah")
    else:
        hasil = df.groupby("tahun").size().reset_index(name="jumlah")
    return hasil.sort_values("tahun").reset_index(drop=True)


def aktif_per_tahun(df: pd.DataFrame, tahun_awal: int = 2016, tahun_akhir: int = 2025) -> pd.DataFrame:
    """Jumlah pemutusan yang tercatat aktif pada tiap tahun (cara Access Now menghitung laporan tahunannya).

    Satu pemutusan yang berlangsung 2019-2021 dihitung di 2019, 2020, dan 2021.
    """
    baris = []
    for th in range(tahun_awal, tahun_akhir + 1):
        aktif = (df["tahun_laporan_awal"] <= th) & (df["tahun_laporan_akhir"] >= th)
        baris.append({"tahun": th, "aktif": int(aktif.sum()), "dimulai": int((df["tahun"] == th).sum())})
    # Rentang terbalik/kosong tetap mengembalikan kolom yang sama, supaya grafik tidak gagal mencari "tahun".
    return pd.DataFrame(baris, columns=["tahun", "aktif", "dimulai"])


def per_negara(df: pd.DataFrame) -> pd.DataFrame:
    """Agregat per negara untuk choropleth: jumlah, total hari, pemicu dominan, tahun pertama/terakhir."""
    if df.empty:
        return pd.DataFrame(columns=["negara", "iso3", "wilayah", "jumlah", "hari", "pemicu_utama", "tahun_awal", "tahun_akhir"])
    # dropna=False: baris dengan iso3/wilayah kosong tetap dihitung, tidak hilang dari peta & peringkat.
    grup = df.groupby(["negara", "iso3", "wilayah"], dropna=False)
    hasil = grup.agg(
        jumlah=("id", "size"),
        hari=("durasi_hari", lambda s: float(s.fillna(0).sum())),
        tahun_awal=("tahun", "min"),
        tahun_akhir=("tahun", "max"),
    ).reset_index()
    utama = grup["pemicu"].agg(
        lambda s: s.value_counts().index[0] if s.notna().any() else "Tidak diketahui"
    ).reset_index(name="pemicu_utama")
    hasil = hasil.merge(utama, on=["negara", "iso3", "wilayah"])
    # Jumlah seri diurutkan menurut nama negara supaya peringkat & grafik tidak acak tiap kali dihitung.
    return hasil.sort_values(["jumlah", "negara"], ascending=[False, True], kind="mergesort").reset_index(drop=True)


def top_negara(df: pd.DataFrame, n: int = 12) -> pd.DataFrame:
    # head(-n) membuang n baris terakhir dan mengembalikan hampir semua negara; batas negatif = nol.
    return per_negara(df).head(max(n, 0))


def peringkat_negara(df: pd.DataFrame, negara: str = "Indonesia") -> tuple[int, int]:
    """(peringkat, jumlah) suatu negara menurut jumlah pemutusan; peringkat 0 jika tidak ada.

    Negara dengan jumlah yang sama berbagi peringkat (gaya kompetisi 1, 2, 2, 4), sehingga hasilnya
    tidak bergantung pada urutan baris yang kebetulan keluar dari pengurutan.
    """
    tabel = per_negara(df)
    if negara not in set(tabel["negara"]):
        return 0, 0
    jumlah = int(tabel.loc[tabel["negara"] == negara, "jumlah"].sum())
    return int((tabel["jumlah"] > jumlah).sum()) + 1, jumlah


def per_kategori(df: pd.DataFrame, kolom: str) -> pd.DataFrame:
    """Jumlah dan persentase per nilai suatu kolom kategori (pemicu, alasan_pemerintah, jaringan, ...)."""
    # Sel kosong diberi label sendiri agar persentasenya tetap berjumlah 100%.
    hasil = df[kolom].fillna("Tidak diketahui").value_counts().reset_index()
    hasil.columns = [kolom, "jumlah"]
    hasil["persen"] = (hasil["jumlah"] / max(len(df), 1) * 100).round(1)
    return hasil


def pemicu_vs_alasan(df: pd.DataFrame, minimal: int = 5) -> pd.DataFrame:
    """Pasangan (pemicu sebenarnya -> alasan resmi pemerintah) untuk diagram Sankey."""
    # groupby membuang NaN; isi dulu agar pemutusan tanpa alasan resmi tetap muncul di Sankey.
    kerja = df[["pemicu", "alasan_pemerintah"]].fillna("Tidak diketahui")
    pasangan = kerja.groupby(["pemicu", "alasan_pemerintah"]).size().reset_index(name="jumlah")
    pasangan = pasangan[pasangan["jumlah"] >= minimal]
    # Jumlah seri diurutkan menurut nama agar urutan aliran Sankey tidak berubah-ubah.
    return pasangan.sort_values(
        ["jumlah", "pemicu", "alasan_pemerintah"], ascending=[False, True, True], kind="mergesort"
    ).reset_index(drop=True)


def platform_per_tahun(df: pd.DataFrame) -> pd.DataFrame:
    """Berapa kali tiap platform besar ikut diblokir per tahun (satu pemutusan bisa memblokir beberapa platform)."""
    nama = ["Facebook", "X/Twitter", "WhatsApp", "Instagram", "Telegram", "TikTok", "YouTube", "Signal", "VPN"]
    baris = []
    for th, grup in df.groupby("tahun"):
        teks = grup["platform"].fillna("").str.lower()
        for p in nama:
            kunci = p.lower().replace("x/twitter", "twitter")
            baris.append({"tahun": th, "platform": p, "jumlah": int(teks.str.contains(kunci, regex=False).sum())})
    # Tanpa baris pun kolomnya tetap ada, supaya grafik tidak gagal mencari kolom "tahun".
    return pd.DataFrame(baris, columns=["tahun", "platform", "jumlah"])


def kategori_durasi(hari: float) -> str:
    """Kelompok durasi agar histogram mudah dibaca."""
    # Durasi negatif (tanggal selesai sebelum mulai) atau tak hingga adalah data rusak, bukan "≤ 1 hari".
    if pd.isna(hari) or hari < 0 or hari == float("inf"):
        return "Tidak diketahui"
    if hari <= 1:
        return "≤ 1 hari"
    if hari <= 7:
        return "2–7 hari"
    if hari <= 30:
        return "8–30 hari"
    if hari <= 365:
        return "1–12 bulan"
    return "> 1 tahun"


URUTAN_DURASI = ["≤ 1 hari", "2–7 hari", "8–30 hari", "1–12 bulan", "> 1 tahun", "Tidak diketahui"]


def sebaran_durasi(df: pd.DataFrame) -> pd.DataFrame:
    kat = df["durasi_hari"].map(kategori_durasi)
    hasil = kat.value_counts().reindex(URUTAN_DURASI, fill_value=0).reset_index()
    hasil.columns = ["kategori", "jumlah"]
    return hasil


def linimasa(df: pd.DataFrame, maks: int = 60) -> pd.DataFrame:
    """Baris untuk grafik Gantt: pemutusan tanpa tanggal selesai diberi selesai = mulai + durasi atau +1 hari."""
    kerja = df.copy()
    # Tanggal selesai yang jatuh sebelum mulai adalah data rusak; bar negatif tidak bisa digambar,
    # jadi perlakukan seperti tanggal selesai kosong.
    akhir = kerja["selesai"].where(kerja["selesai"] >= kerja["mulai"])
    # Durasi inf/teks dianggap tidak diketahui (1 hari); to_timedelta gagal total kalau ada satu saja inf.
    durasi = pd.to_numeric(kerja["durasi_hari"], errors="coerce").replace([float("inf"), float("-inf")], float("nan"))
    dari_durasi = kerja["mulai"] + pd.to_timedelta(durasi.fillna(1).clip(lower=1) - 1, unit="D")
    # Pemutusan yang masih berlangsung tanpa tanggal selesai: bar ditarik sampai akhir tahun laporan terakhirnya
    # tahun_laporan_akhir bisa bertipe float (ada NaN) sehingga astype(str) jadi "2025.0";
    # bangun tanggal dari angka tahunnya langsung.
    tahun_akhir = pd.to_numeric(kerja["tahun_laporan_akhir"], errors="coerce")
    masih = pd.to_datetime(
        pd.DataFrame({"year": tahun_akhir, "month": 12, "day": 31}), errors="coerce"
    )
    dari_durasi = dari_durasi.where((kerja["status"] != "Berlangsung") | masih.isna(), masih)
    kerja["akhir_gantt"] = akhir.where(akhir.notna(), dari_durasi)
    kerja["akhir_gantt"] = kerja["akhir_gantt"] + pd.Timedelta(days=1)  # bar minimal selebar 1 hari
    daerah = kerja["daerah"].fillna("").astype(str).str.strip().str.slice(0, 40)
    # Negara kosong membuat seluruh label jadi NaN dan barnya kehilangan nama di grafik.
    negara = kerja["negara"].fillna("Tidak diketahui").astype(str)
    kerja["label"] = negara + " · " + daerah.replace("", "nasional")
    kerja = kerja.sort_values("mulai", ascending=False).head(max(maks, 0))
    return kerja


def profil_negara(df: pd.DataFrame, negara: str) -> dict:
    """Semua yang dibutuhkan tab satu negara."""
    sub = df[df["negara"] == negara].sort_values("mulai")
    return {
        "tabel": sub,
        "ringkasan": ringkasan(sub),
        "per_tahun": per_tahun(sub, "pemicu"),
        "pemicu": per_kategori(sub, "pemicu"),
        "platform": per_kategori(sub[sub["platform"].fillna("").astype(str).str.strip() != ""], "cakupan_layanan"),
    }


def gabung_konflik(df_shutdown: pd.DataFrame, df_konflik: pd.DataFrame, tahun_awal: int, tahun_akhir: int) -> pd.DataFrame:
    """Satu baris per negara-tahun: jumlah pemutusan vs korban konflik bersenjata (UCDP) pada tahun yang sama.

    Negara yang hanya ada di salah satu sumber tetap disertakan (nilai lain diisi 0) agar terlihat negara yang
    berdarah tetapi tidak memutus internet, dan sebaliknya.
    """
    sd = df_shutdown[df_shutdown["tahun"].between(tahun_awal, tahun_akhir)]
    # dropna=False: pemutusan dengan iso3 kosong tetap dihitung, tidak hilang diam-diam dari total.
    sd = sd.groupby(["iso3", "negara", "tahun"], dropna=False).size().reset_index(name="shutdown")
    kf = df_konflik[df_konflik["tahun"].between(tahun_awal, tahun_akhir)][["iso3", "negara", "tahun", "korban", "kejadian"]]
    gabung = sd.merge(kf, on=["iso3", "tahun"], how="outer", suffixes=("", "_ucdp"))
    gabung["negara"] = gabung["negara"].fillna(gabung["negara_ucdp"])
    gabung = gabung.drop(columns=["negara_ucdp"])
    for k in ["shutdown", "korban", "kejadian"]:
        # Angka inf/teks di CSV UCDP dianggap 0 daripada membuat astype(int) gagal untuk semua negara.
        angka = pd.to_numeric(gabung[k], errors="coerce").replace([float("inf"), float("-inf")], float("nan"))
        gabung[k] = angka.fillna(0).astype(int)
    return gabung.sort_values(["tahun", "shutdown"], ascending=[True, False]).reset_index(drop=True)


def korelasi_konflik(gabung: pd.DataFrame) -> dict:
    """Seberapa sering negara dengan konflik mematikan (≥ 25 korban/tahun) juga memutus internet pada tahun itu."""
    if gabung.empty:
        return {"negara_tahun_konflik": 0, "dengan_shutdown": 0, "persen": 0.0, "shutdown_di_negara_konflik": 0.0}
    konflik = gabung[gabung["korban"] >= 25]
    dengan = konflik[konflik["shutdown"] > 0]
    total_shutdown = gabung["shutdown"].sum()
    return {
        "negara_tahun_konflik": len(konflik),
        "dengan_shutdown": len(dengan),
        "persen": float(len(dengan) / len(konflik) * 100) if len(konflik) else 0.0,
        "shutdown_di_negara_konflik": float(konflik["shutdown"].sum() / total_shutdown * 100) if total_shutdown else 0.0,
    }


NAMA_BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def per_bulan(df: pd.DataFrame) -> pd.DataFrame:
    """Jumlah pemutusan menurut bulan mulai (Jan-Des), untuk melihat pola musiman seperti musim ujian.

    Selalu 12 baris berurutan; bulan tanpa pemutusan tetap muncul dengan jumlah 0, dan baris tanpa tanggal
    mulai dilewati.
    """
    bulan = pd.to_datetime(df["mulai"], errors="coerce").dt.month.dropna().astype(int)
    jumlah = bulan.value_counts().reindex(range(1, 13), fill_value=0)
    return pd.DataFrame({"bulan": NAMA_BULAN, "jumlah": jumlah.to_numpy(dtype=int)})


def terlama(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """n pemutusan dengan durasi terpanjang yang diketahui, untuk tabel "rekor" di tab tren.

    Durasi kosong/inf/teks dilewati; durasi seri diurutkan menurut tanggal mulai paling awal.
    """
    kolom = ["negara", "daerah", "mulai", "selesai", "durasi_hari", "pemicu", "status"]
    durasi = pd.to_numeric(df["durasi_hari"], errors="coerce").replace([float("inf"), float("-inf")], float("nan"))
    kerja = df.assign(durasi_hari=durasi)[durasi.notna()]
    kerja = kerja.sort_values(["durasi_hari", "mulai"], ascending=[False, True], kind="mergesort")
    return kerja.head(max(n, 0))[[k for k in kolom if k in kerja.columns]].reset_index(drop=True)


def cari(df: pd.DataFrame, kata: str, kolom: tuple[str, ...] = ("negara", "daerah", "pemicu", "platform", "keterangan")) -> pd.DataFrame:
    """Baris yang memuat semua kata kunci (tidak peka huruf besar-kecil) di salah satu kolom teks.

    "india kashmir" cocok dengan baris India di daerah Kashmir; kata kosong mengembalikan semua baris.
    """
    potongan = str(kata or "").lower().split()
    if not potongan:
        return df.copy()
    ada = [k for k in kolom if k in df.columns]
    teks = df[ada].fillna("").astype(str).agg(" ".join, axis=1).str.lower() if ada else pd.Series("", index=df.index)
    topeng = pd.Series(True, index=df.index)
    for p in potongan:
        topeng &= teks.str.contains(p, regex=False)
    return df[topeng].copy()


def bandingkan_negara(df: pd.DataFrame, negara_a: str, negara_b: str) -> pd.DataFrame:
    """Tabel perbandingan dua negara berdampingan: jumlah, hari gelap, median durasi, pemicu utama, rentang tahun.

    Baris = metrik, kolom = nama negara. Negara tanpa data tetap muncul dengan angka 0 dan "-".
    """
    metrik = ["Pemutusan", "Total hari gelap", "Median durasi (hari)", "Masih berlangsung", "Pemicu utama",
              "Tahun pertama", "Tahun terakhir"]
    kolom = {}
    for negara in (negara_a, negara_b):
        bagian = df[df["negara"] == negara]
        durasi = pd.to_numeric(bagian["durasi_hari"], errors="coerce")
        pemicu = bagian["pemicu"].dropna()
        kolom[negara] = [
            len(bagian),
            round(float(durasi.fillna(0).sum()), 1),
            round(float(durasi.median()), 1) if durasi.notna().any() else 0.0,
            int((bagian["status"] == "Berlangsung").sum()),
            str(pemicu.value_counts().index[0]) if len(pemicu) else "-",
            int(bagian["tahun"].min()) if len(bagian) else "-",
            int(bagian["tahun"].max()) if len(bagian) else "-",
        ]
    # Dua negara yang sama cukup satu kolom (dict menimpa kunci yang sama).
    return pd.DataFrame(kolom, index=metrik).astype(str).rename_axis("metrik").reset_index()


def perubahan_tahunan(df: pd.DataFrame) -> pd.DataFrame:
    """Jumlah pemutusan per tahun mulai beserta selisih dan persen perubahan dibanding tahun sebelumnya.

    Tahun yang kosong di tengah rentang tetap muncul dengan jumlah 0 agar selisihnya jujur. Persen perubahan
    dari tahun dengan jumlah 0 dibiarkan kosong (NaN), bukan inf.
    """
    tahun = pd.to_numeric(df["tahun"], errors="coerce").dropna().astype(int)
    if tahun.empty:
        return pd.DataFrame(columns=["tahun", "jumlah", "selisih", "persen"])
    jumlah = tahun.value_counts().reindex(range(tahun.min(), tahun.max() + 1), fill_value=0).sort_index()
    sebelumnya = jumlah.shift(1)
    persen = ((jumlah - sebelumnya) / sebelumnya.where(sebelumnya > 0) * 100).round(1)
    return pd.DataFrame({
        "tahun": jumlah.index.astype(int),
        "jumlah": jumlah.to_numpy(dtype=int),
        "selisih": (jumlah - sebelumnya).to_numpy(),
        "persen": persen.to_numpy(),
    })


def pemicu_per_wilayah(df: pd.DataFrame) -> pd.DataFrame:
    """Persentase pemicu di tiap wilayah (baris = wilayah, kolom = pemicu, tiap baris berjumlah 100).

    Dipakai untuk heatmap: apakah Afrika lebih sering karena ujian, Asia karena unjuk rasa, dan seterusnya.
    Kolom mengikuti URUTAN_PEMICU; sel kosong diberi label "Tidak diketahui".
    """
    if df.empty:
        return pd.DataFrame()
    kerja = df.assign(
        wilayah=df["wilayah"].fillna("Tidak diketahui"),
        pemicu=df["pemicu"].fillna("Tidak diketahui"),
    )
    tabel = pd.crosstab(kerja["wilayah"], kerja["pemicu"], normalize="index") * 100
    urutan = [p for p in URUTAN_PEMICU if p in tabel.columns] + [p for p in tabel.columns if p not in URUTAN_PEMICU]
    return tabel[urutan].round(1)


def insight_otomatis(df: pd.DataFrame) -> list[str]:
    """Beberapa kalimat temuan singkat dari data yang sedang difilter, untuk dibaca sebelum melihat grafik.

    Kalimat yang datanya tidak ada (misalnya durasi kosong semua) dilewati, jadi daftar bisa lebih pendek.
    """
    if df.empty:
        return []
    kalimat = []
    tahun = pd.to_numeric(df["tahun"], errors="coerce").dropna().astype(int)
    if len(tahun):
        per_th = tahun.value_counts().sort_index()
        puncak = int(per_th.idxmax())  # idxmax pada indeks terurut -> tahun paling awal jika seri
        kalimat.append(f"Tahun tersibuk: {puncak} dengan {int(per_th.max())} pemutusan dimulai.")
    negara = df["negara"].dropna().value_counts()
    if len(negara):
        porsi = negara.iloc[0] / len(df) * 100
        kalimat.append(f"{negara.index[0]} menyumbang {porsi:.0f}% dari semua pemutusan pada filter ini.")
    pemicu = df["pemicu"].dropna()
    pemicu = pemicu[pemicu != "Tidak diketahui"].value_counts()
    if len(pemicu):
        kalimat.append(f"Pemicu paling umum: {pemicu.index[0].lower()} ({int(pemicu.iloc[0])} kasus).")
    durasi = pd.to_numeric(df["durasi_hari"], errors="coerce")
    if durasi.notna().any():
        lebih_seminggu = (durasi > 7).sum() / durasi.notna().sum() * 100
        kalimat.append(f"{lebih_seminggu:.0f}% pemutusan yang durasinya diketahui berlangsung lebih dari seminggu.")
    return kalimat
