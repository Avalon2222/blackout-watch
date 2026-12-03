"""Glosarium istilah pemutusan internet.

APA: daftar istilah yang sering muncul di aplikasi beserta penjelasan singkatnya, plus pencarian yang
tidak peka huruf besar dan aksen. MENGAPA: banyak singkatan teknis di grafik dan tabel; pembaca baru
bisa langsung mencari artinya tanpa meninggalkan aplikasi.
"""
from __future__ import annotations

import unicodedata
from collections.abc import Mapping

GLOSARIUM: dict[str, str] = {
    'Pemutusan internet (shutdown)': (
        'Akses internet sengaja dimatikan oleh pemerintah atau pihak berwenang untuk wilayah atau kelompok tertentu.'
    ),
    'Pelambatan (throttling)': (
        'Koneksi tidak diputus total, tetapi kecepatannya ditekan sampai hampir tidak bisa dipakai, misalnya untuk mengirim video.'
    ),
    'Pemblokiran platform': (
        'Hanya layanan tertentu yang diblokir (misalnya WhatsApp atau X), sementara internet lainnya tetap jalan.'
    ),
    'Pemutusan seluruh jaringan': (
        'Semua akses internet di suatu wilayah hilang, bukan hanya satu aplikasi.'
    ),
    '#KeepItOn': (
        'Kampanye dan basis data Access Now yang mencatat pemutusan internet di seluruh dunia sejak 2016.'
    ),
    'Access Now': (
        'Organisasi hak digital internasional yang memelihara data #KeepItOn, sumber utama tabel pemutusan di aplikasi ini.'
    ),
    'IODA': (
        'Internet Outage Detection and Analysis dari Georgia Tech: mendeteksi gangguan konektivitas hampir real-time dari beberapa sinyal teknis.'
    ),
    'BGP': (
        'Border Gateway Protocol, protokol yang mengumumkan rute jaringan antar-ISP. Jumlah rute yang hilang adalah tanda awal pemutusan besar.'
    ),
    'Active probing': (
        'Sinyal IODA yang mengirim ping ke banyak alamat IP dan menghitung berapa yang masih menjawab.'
    ),
    'Network telescope': (
        "Ruang alamat IP kosong yang menangkap lalu lintas 'nyasar'. Jika lalu lintas dari suatu negara mendadak hilang, ada kemungkinan internet di sana padam."
    ),
    'UCDP': (
        'Uppsala Conflict Data Program, basis data korban konflik bersenjata yang dipakai untuk membandingkan pemutusan dengan kekerasan.'
    ),
    'Pemicu': (
        'Alasan nyata di balik pemutusan menurut dokumentasi Access Now, misalnya unjuk rasa, ujian sekolah, atau pemilu.'
    ),
}


def normalkan(teks: str) -> str:
    """Huruf kecil, tanpa aksen, spasi dirapikan: "  Café " -> "cafe"."""
    teks = unicodedata.normalize("NFKD", str(teks or ""))
    teks = "".join(c for c in teks if not unicodedata.combining(c))
    return " ".join(teks.casefold().split())


def cari_istilah(kueri: str, glosarium: Mapping[str, str] | None = None) -> list[tuple[str, str]]:
    """Istilah yang cocok dengan kueri, sebagai daftar (istilah, penjelasan).

    Cocok di nama istilah didahulukan, lalu cocok di penjelasan; masing-masing urut abjad.
    Kueri kosong mengembalikan seluruh glosarium dalam urutan abjad.
    """
    glosarium = GLOSARIUM if glosarium is None else glosarium
    urut = sorted(glosarium.items(), key=lambda kv: normalkan(kv[0]))
    k = normalkan(kueri)
    if not k:
        return urut
    di_nama = [kv for kv in urut if k in normalkan(kv[0])]
    di_arti = [kv for kv in urut if k not in normalkan(kv[0]) and k in normalkan(kv[1])]
    return di_nama + di_arti


def glosarium_markdown(glosarium: Mapping[str, str] | None = None, judul: str = "Glosarium istilah") -> str:
    """Seluruh glosarium sebagai Markdown (urut abjad), siap diunduh atau ditempel ke catatan."""
    baris = [f"# {judul}", ""]
    for istilah, arti in cari_istilah("", glosarium):
        baris.append(f"- **{istilah}**: {arti}")
    return "\n".join(baris) + "\n"
