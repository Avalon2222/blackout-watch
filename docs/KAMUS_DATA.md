# 📒 Kamus data · Blackout Watch

Dibuat otomatis dari isi folder `data/` pada 11 Des 2026 20:02 WIB dengan `python -m src.kamus_data`. 6 berkas data, 61 kolom, 4.955 baris. Jenis kolom: 11 angka bulat, 9 angka desimal, 7 tanggal, 3 boolean, 18 kategori, 13 teks.

| Berkas | Baris | Kolom | Jenis kolom |
|---|---:|---:|---|
| `ioda_kejadian_dunia_30hari.csv` | 500 | 8 | 2 angka desimal, 2 tanggal, 1 boolean, 1 kategori, 2 teks |
| `ioda_kejadian_indonesia.csv` | 24 | 8 | 1 angka bulat, 1 angka desimal, 2 tanggal, 1 boolean, 3 kategori |
| `ioda_ringkasan_30hari.csv` | 155 | 9 | 1 angka bulat, 5 angka desimal, 1 kategori, 2 teks |
| `ioda_sinyal_indonesia_7hari.csv` | 1.682 | 3 | 1 angka desimal, 1 tanggal, 1 kategori |
| `korban_konflik_negara_tahun.csv` | 706 | 6 | 4 angka bulat, 2 teks |
| `shutdown_dunia.csv` | 1.888 | 27 | 5 angka bulat, 2 tanggal, 1 boolean, 12 kategori, 7 teks |

## `ioda_kejadian_dunia_30hari.csv`

500 baris · 8 kolom

| Kolom | Jenis | Terisi | Unik | Min | Maks | Contoh |
|---|---|---:|---:|---|---|---|
| `lokasi` | teks | 500 | 125 |  |  | country/CD · country/LR · country/SS |
| `nama_en` | teks | 500 | 125 |  |  | Democratic Republic Of The Congo · Liberia · South Sudan |
| `mulai` | tanggal | 500 | 187 | 2026-11-04 20:30:00+00:00 | 2026-11-18 22:00:00+00:00 | 2026-11-18 22:00:00+00:00 · 2026-11-18 20:50:00+00:00 · 2026-11-18 20:30:00+00:00 |
| `selesai` | tanggal | 500 | 187 | 2026-11-07 13:40:00+00:00 | 2026-12-07 13:34:39+00:00 | 2026-11-18 23:00:00+00:00 · 2026-11-18 22:25:00+00:00 · 2026-11-18 21:50:00+00:00 |
| `durasi_menit` | angka desimal | 500 | 93 | 6 | 37204.7 | 60 · 25 · 480 |
| `sumber` | kategori | 500 | 4 |  |  | bgp · gtr · merit-nt |
| `skor` | angka desimal | 500 | 443 | 17.05 | 677043.73 | 90.52 · 132.6 · 265.49 |
| `sedang_berlangsung` | boolean | 500 | 2 |  |  | False · True |

## `ioda_kejadian_indonesia.csv`

24 baris · 8 kolom

| Kolom | Jenis | Terisi | Unik | Min | Maks | Contoh |
|---|---|---:|---:|---|---|---|
| `lokasi` | kategori | 24 | 1 |  |  | country/ID |
| `nama_en` | kategori | 24 | 1 |  |  | Indonesia |
| `mulai` | tanggal | 24 | 24 | 2026-01-22 04:25:00+00:00 | 2026-10-18 00:00:00+00:00 | 2026-10-18 00:00:00+00:00 · 2026-09-03 00:10:00+00:00 · 2026-09-02 23:20:00+00:00 |
| `selesai` | tanggal | 24 | 24 | 2026-01-22 04:55:00+00:00 | 2026-10-18 01:00:00+00:00 | 2026-10-18 01:00:00+00:00 · 2026-09-03 04:20:00+00:00 · 2026-09-02 23:50:00+00:00 |
| `durasi_menit` | angka bulat | 24 | 17 | 7 | 20160 | 60 · 250 · 30 |
| `sumber` | kategori | 24 | 4 |  |  | ping-slash24 · gtr · bgp |
| `skor` | angka desimal | 24 | 24 | 85.15 | 525120.55 | 4693.13 · 7193.97 · 647.42 |
| `sedang_berlangsung` | boolean | 24 | 1 |  |  | False |

## `ioda_ringkasan_30hari.csv`

155 baris · 9 kolom

| Kolom | Jenis | Terisi | Unik | Min | Maks | Contoh |
|---|---|---:|---:|---|---|---|
| `kode` | teks | 154 (99.4%) | 154 |  |  | PF · CI · TV |
| `nama_en` | teks | 155 | 155 |  |  | French Polynesia · Cote D Ivoire · Tuvalu |
| `tipe` | kategori | 155 | 1 |  |  | country |
| `jumlah_kejadian` | angka bulat | 155 | 27 | 1 | 97 | 2 · 43 · 10 |
| `skor_total` | angka desimal | 155 | 155 | 17.23 | 1.592e+09 | 1.592e+09 · 5.251e+08 · 5.566e+07 |
| `skor_bgp` | angka desimal | 155 | 111 | 0 | 144141.98 | 0 · 7018.67 · 5135.97 |
| `skor_ping` | angka desimal | 155 | 18 | 0 | 423936.21 | 137223.65 · 4336.41 · 0 |
| `skor_teleskop` | angka desimal | 155 | 18 | 0 | 2.088e+06 | 0 · 1.998e+06 · 5963.64 |
| `skor_google` | angka desimal | 155 | 58 | 0 | 1.019e+06 | 11604.06 · 0 · 675316.28 |

## `ioda_sinyal_indonesia_7hari.csv`

1.682 baris · 3 kolom

| Kolom | Jenis | Terisi | Unik | Min | Maks | Contoh |
|---|---|---:|---:|---|---|---|
| `waktu` | tanggal | 1.682 | 337 | 2026-11-30 13:30:00+00:00 | 2026-12-07 13:30:00+00:00 | 2026-11-30 13:30:00+00:00 · 2026-11-30 14:00:00+00:00 · 2026-11-30 14:30:00+00:00 |
| `sumber` | kategori | 1.682 | 5 |  |  | bgp · gtr · merit-nt |
| `nilai` | angka desimal | 1.659 (98.6%) | 1.363 | 0.27 | 457260656 | 338456562 · 312674041 · 291558677 |

## `korban_konflik_negara_tahun.csv`

706 baris · 6 kolom

| Kolom | Jenis | Terisi | Unik | Min | Maks | Contoh |
|---|---|---:|---:|---|---|---|
| `iso3` | teks | 706 | 110 |  |  | AFG · AGO · ARE |
| `negara` | teks | 706 | 110 |  |  | Afganistan · Angola · Uni Emirat Arab |
| `tahun` | angka bulat | 706 | 11 | 2016 | 2026 | 2016 · 2017 · 2018 |
| `kejadian` | angka bulat | 706 | 296 | 1 | 11102 | 2428 · 2482 · 3724 |
| `korban` | angka bulat | 706 | 417 | 0 | 165025 | 19025 · 19784 · 26895 |
| `korban_sipil` | angka bulat | 706 | 286 | 0 | 65911 | 1086 · 1068 · 1859 |

## `shutdown_dunia.csv`

1.888 baris · 27 kolom

| Kolom | Jenis | Terisi | Unik | Min | Maks | Contoh |
|---|---|---:|---:|---|---|---|
| `id` | angka bulat | 1.888 | 1.888 | 1 | 1888 | 1 · 2 · 3 |
| `negara` | teks | 1.888 | 97 |  |  | Pakistan · Iran · Yaman |
| `iso3` | teks | 1.888 | 97 |  |  | PAK · IRN · YEM |
| `wilayah` | kategori | 1.888 | 6 |  |  | Asia · Timur Tengah · Afrika |
| `negara_en` | teks | 1.888 | 100 |  |  | Pakistan · Iran (Islamic Republic of) · Yemen |
| `tahun` | angka bulat | 1.888 | 13 | 2009 | 2025 | 2009 · 2010 · 2013 |
| `mulai` | tanggal | 1.888 | 1.415 | 2009-01-01 | 2025-12-29 | 2009-01-01 · 2009-05-24 · 2010-05-01 |
| `selesai` | tanggal | 1.366 (72.4%) | 1.083 | 2016-01-26 | 2026-01-08 | 2018-05-05 · 2016-01-26 · 2016-02-21 |
| `durasi_hari` | angka bulat | 1.364 (72.2%) | 92 | 1 | 3412 | 3412 · 1 · 4 |
| `status` | kategori | 1.888 | 3 |  |  | Selesai · Tidak diketahui · Berlangsung |
| `tahun_laporan_awal` | angka bulat | 1.888 | 10 | 2016 | 2025 | 2016 · 2018 · 2017 |
| `tahun_laporan_akhir` | angka bulat | 1.888 | 10 | 2016 | 2025 | 2018 · 2025 · 2016 |
| `cakupan_wilayah` | kategori | 1.888 | 4 |  |  | Satu kota/kabupaten · Lintas provinsi / nasional · Beberapa kota, satu provinsi |
| `daerah` | teks | 1.857 (98.4%) | 984 |  |  | Wana, South Waziristan · Nationwide · Kashmir |
| `jenis` | kategori | 1.888 | 4 |  |  | Pemutusan · Pemutusan & pelambatan · Pelambatan |
| `jaringan` | kategori | 1.888 | 4 |  |  | Broadband & seluler · Seluler · Tidak diketahui |
| `cakupan_layanan` | kategori | 1.888 | 3 |  |  | Seluruh jaringan · Platform tertentu · Jaringan + platform |
| `pemicu` | kategori | 1.888 | 11 |  |  | Unjuk rasa · Konflik bersenjata · Instabilitas politik |
| `alasan_pemerintah` | kategori | 1.888 | 10 |  |  | Tidak disebutkan · Hoaks / ujaran kebencian · Keamanan / ketertiban umum |
| `diperintahkan_oleh` | kategori | 1.888 | 8 |  |  | Pemerintah negara bagian/provinsi · Pemerintah pusat · Pemerintah daerah |
| `pemilu` | kategori | 1.888 | 3 |  |  | Tidak · Tidak diketahui · Ya |
| `kekerasan` | kategori | 1.888 | 3 |  |  | Ya · Tidak diketahui · Tidak |
| `pelanggaran_ham` | kategori | 1.888 | 3 |  |  | Tidak diketahui · Tidak · Ya |
| `platform` | teks | 409 (21.7%) | 141 |  |  | Facebook; X/Twitter · Skype · Grindr |
| `keterangan` | teks | 1.445 (76.5%) | 1.421 |  |  | Facebook and Twitter were banned formal… · Grindr has been blocked in Turkey since… · Republic Day |
| `sumber_url` | teks | 1.863 (98.7%) | 1.831 |  |  | https://nation.com.pk/05-May-2018/govt-… · https://explorer.ooni.org/findings/2732… · https://reliefweb.int/report/yemen/skyp… |
| `tanggal_perkiraan` | boolean | 1.888 | 2 |  |  | False · True |
