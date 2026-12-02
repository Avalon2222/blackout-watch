"""Laporan dan pemeriksaan kualitas data.

APA: fungsi murni untuk memeriksa kesehatan tabel pemutusan, menyusun laporan Markdown, dan membuat
teks ringkas yang siap dibagikan. MENGAPA: angka di dashboard hanya bisa dipercaya kalau datanya
diperiksa dulu, dan hasil analisis sering perlu dibawa keluar aplikasi (laporan, pesan, catatan).
"""
from __future__ import annotations

import pandas as pd

from src import analisis


def cek_kualitas(df: pd.DataFrame) -> pd.DataFrame:
    """Daftar pemeriksaan kualitas data: kolom pemeriksaan, nilai, status ("ok" / "perhatian")."""
    baris: list[tuple[str, str, str]] = []

    def catat(nama: str, nilai: int | float | str, bermasalah: bool) -> None:
        baris.append((nama, str(nilai), "perhatian" if bermasalah else "ok"))

    catat("Jumlah baris", len(df), len(df) == 0)
    if df.empty:
        return pd.DataFrame(baris, columns=["pemeriksaan", "nilai", "status"])

    dobel = int(df["id"].duplicated().sum()) if "id" in df.columns else 0
    catat("ID ganda", dobel, dobel > 0)

    negara_kosong = int(df["negara"].fillna("").astype(str).str.strip().eq("").sum())
    catat("Negara kosong", negara_kosong, negara_kosong > 0)

    tanpa_selesai = int(df["selesai"].isna().sum())
    catat("Tanpa tanggal selesai", f"{tanpa_selesai} ({tanpa_selesai / len(df) * 100:.0f}%)", tanpa_selesai / len(df) > 0.5)

    terbalik = int((df["selesai"] < df["mulai"]).sum())
    catat("Selesai sebelum mulai", terbalik, terbalik > 0)

    durasi_negatif = int((df["durasi_hari"] < 0).sum())
    catat("Durasi negatif", durasi_negatif, durasi_negatif > 0)

    tahun_mulai = pd.to_datetime(df["mulai"]).dt.year
    tahun_beda = int((tahun_mulai.notna() & (tahun_mulai != df["tahun"])).sum())
    catat("Tahun tidak cocok dengan tanggal mulai", tahun_beda, tahun_beda > 0)

    return pd.DataFrame(baris, columns=["pemeriksaan", "nilai", "status"])


def _ribuan(angka: float) -> str:
    return f"{int(round(angka)):,}".replace(",", ".")


def laporan_markdown(df: pd.DataFrame, tahun_awal: int, tahun_akhir: int, n_teratas: int = 5) -> str:
    """Laporan ringkas berformat Markdown untuk data sesuai filter (siap ditempel ke catatan atau email)."""
    ring = analisis.ringkasan(df)
    judul = f"# Blackout Watch: pemutusan internet {tahun_awal}–{tahun_akhir}"
    baris = [
        judul,
        "",
        f"- Pemutusan tercatat: **{_ribuan(ring['jumlah'])}** di **{ring['negara']}** negara",
        f"- Total hari gelap: **{_ribuan(ring['hari'])}** (median {ring['median_hari']:.0f} hari)",
        f"- Terkait kerusuhan: **{ring['persen_kerusuhan']:.0f}%**",
        f"- Masih berlangsung: **{ring['berlangsung']}**",
    ]
    if not df.empty:
        teratas = analisis.top_negara(df, n_teratas)
        baris += ["", f"## {min(n_teratas, len(teratas))} negara terbanyak", "", "| Negara | Pemutusan |", "|---|---|"]
        baris += [f"| {r.negara} | {_ribuan(r.jumlah)} |" for r in teratas.itertuples()]
        pemicu = df["pemicu"].value_counts()
        baris += ["", "## Pemicu", "", "| Pemicu | Jumlah |", "|---|---|"]
        baris += [f"| {nama} | {_ribuan(jumlah)} |" for nama, jumlah in pemicu.items()]
    baris += ["", "_Sumber: Access Now #KeepItOn, diolah di Blackout Watch._"]
    return "\n".join(baris)


def teks_bagikan(df: pd.DataFrame, tahun_awal: int, tahun_akhir: int, batas: int = 280) -> str:
    """Satu paragraf pendek (maks. `batas` karakter) yang merangkum data sesuai filter, siap ditempel ke media sosial."""
    ring = analisis.ringkasan(df)
    if ring["jumlah"] == 0:
        return f"Blackout Watch {tahun_awal}–{tahun_akhir}: tidak ada pemutusan internet yang cocok dengan filter."
    teks = (
        f"Blackout Watch {tahun_awal}–{tahun_akhir}: {_ribuan(ring['jumlah'])} pemutusan internet di {ring['negara']} negara, "
        f"total {_ribuan(ring['hari'])} hari gelap. Terbanyak: {ring['negara_teratas']} ({_ribuan(ring['jumlah_teratas'])} kali). "
        f"{ring['persen_kerusuhan']:.0f}% terkait kerusuhan. #KeepItOn"
    )
    if len(teks) > batas:
        teks = teks[: batas - 1].rstrip() + "…"
    return teks


def kamus_kolom(df: pd.DataFrame, keterangan: dict[str, str] | None = None) -> pd.DataFrame:
    """Kamus kolom otomatis: nama, tipe data, persentase terisi, contoh nilai, dan keterangan (jika ada)."""
    keterangan = keterangan or {}
    baris = []
    for kolom in df.columns:
        seri = df[kolom]
        terisi = seri.notna() & ~seri.astype(str).str.strip().eq("")
        contoh = seri[terisi]
        baris.append(
            {
                "kolom": kolom,
                "tipe": str(seri.dtype),
                "terisi_persen": round(float(terisi.mean() * 100), 1) if len(seri) else 0.0,
                "contoh": str(contoh.iloc[0]) if len(contoh) else "",
                "keterangan": keterangan.get(kolom, ""),
            }
        )
    return pd.DataFrame(baris, columns=["kolom", "tipe", "terisi_persen", "contoh", "keterangan"])
