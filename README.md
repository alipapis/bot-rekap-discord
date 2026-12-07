# Bot Rekap Chart Bulanan Discord

Bot otomatis berbasis Python dan GitHub Actions untuk merekap jumlah chart di Discord Forum Channel secara berkala (Bulanan, Kuartalan, dan Tahunan) tanpa perlu server 24 jam.

## Patokan Waktu & Jadwal Otomatis
Bot ini menggunakan zona waktu **New York (`America/New_York`)** untuk seluruh batas pergantian hari, bulan, kuartal, tahun, maupun jadwal pengirimannya. Perubahan jam musim panas dan musim dingin terdeteksi otomatis:
- **EST (`UTC-5` • Standard Time):** berlaku sekitar November–Maret (terkirim pukul **00:01 NY** ≈ **12:01 WIB**).
- **EDT (`UTC-4` • Daylight Saving):** berlaku sekitar Maret–November (terkirim pukul **00:01 NY** ≈ **11:01 WIB**).
- Status zona waktu aktif otomatis ditampilkan pada setiap pesan rekap.

### Periode Rekap
1. **Bulanan:** Setiap tanggal **1** tiap bulan (merekap 1 bulan sebelumnya).
2. **Kuartalan (per 3 bulan):** Setiap **1 April** (Q1), **1 Juli** (Q2), **1 Oktober** (Q3), dan **1 Januari** (Q4).
3. **Tahunan:** Setiap **1 Januari** (merekap penuh Januari–Desember tahun sebelumnya).

## Fitur & Aturan Hitung
- **Otomatis Membaca Semua Thread Forum:** Mendeteksi seluruh post/thread jurnal yang aktif maupun terarsip di dalam Forum Channel (termasuk thread baru yang dibuat di kemudian hari).
- **Filter Pembuat Thread (OP Only):** Di setiap thread jurnal, bot hanya menghitung pesan yang dikirim oleh pembuat thread tersebut (`owner_id`). Komentar atau gambar chart dari orang lain otomatis diabaikan.
- **Hitung 1 per Pesan:**
  - Menghitung **1** untuk setiap pesan yang memuat gambar (`.png`, `.jpg`, `.jpeg`, `.webp`), embed gambar, atau link `tradingview.com`.
  - Banyak gambar/link dalam 1 kali kirim tetap dihitung **1**.
  - Pesan teks biasa, pesan bot, dan **GIF** (`.gif`, Tenor, Giphy) otomatis diabaikan.
- **Deteksi Win / Loss / BE & Win Rate (khusus Rekap Per Jurnal):**
  - **Win:** Reaksi emoji `✅` / `🟢` atau kata kunci `win`, `tp`, `w` (pakai `#` maupun tidak).
  - **Loss:** Reaksi emoji `❌` / `🔴` atau kata kunci `loss`, `sl`, `ls`, `los` (pakai `#` maupun tidak).
  - **BE:** Reaksi emoji `➖` / `⚪` atau kata kunci `be`, `bep`, `breakeven` (pakai `#` maupun tidak).
- **Pembagian Output & Auto-Pin:**
  - **Rekap Per Jurnal:** Dikirim langsung ke dalam masing-masing thread jurnal (memuat Total Chart + Win/Loss/BE/WR) dan otomatis di-pin.
  - **Rekap General:** Dipisah ke 3 thread berderet (**`Rekap Bulanan`**, **`Rekap Kuartalan`**, **`Rekap Tahunan`**) yang hanya menampilkan Total Chart keseluruhan + rincian jumlah chart per jurnal (tanpa Win/Loss/WR), lalu otomatis di-pin.

## Contoh Tampilan Pesan di Discord

### 1. Rekap Per Jurnal (Jika Ada Data Win / Loss / BE)
```text
━━━━━━━━━━━━━━━━━━━━━━━━
📅 1 Januari 2027
🕒 Patokan waktu: New York (EST, UTC-5 • Standard Time)
📊 Rekap Bulanan Jurnal A (Desember 2026): 12 kali
✅ Win: 7 | ❌ Loss: 3 | ➖ BE: 2 (WR: 70.0%)
━━━━━━━━━━━━━━━━━━━━━━━━
```

### 2. Rekap Per Jurnal (Jika Belum Ada Data Win / Loss / BE)
```text
━━━━━━━━━━━━━━━━━━━━━━━━
📅 1 Januari 2027
🕒 Patokan waktu: New York (EST, UTC-5 • Standard Time)
📊 Rekap Bulanan Jurnal B (Desember 2026): 0 kali
━━━━━━━━━━━━━━━━━━━━━━━━
```

### 3. Rekap General (`Rekap Bulanan`, `Rekap Kuartalan`, `Rekap Tahunan`)
```text
━━━━━━━━━━━━━━━━━━━━━━━━
📅 Selamat Datang Bulan Januari 2027!

🕒 Patokan waktu: New York (EST, UTC-5 • Standard Time)
Rekap jurnal chart Desember 2026:
📊 Total chart terkirim: 28 kali

Rincian per Jurnal:
- Jurnal A: 15
- Jurnal B: 12
- Jurnal C: 1

Semangat evaluasi dan tetap konsisten! 🚀
━━━━━━━━━━━━━━━━━━━━━━━━
```
*(Untuk `Rekap Kuartalan` dan `Rekap Tahunan`, judul atas otomatis berubah menjadi `📅 Rekap Kuartalan — Q4 2026 (Oktober–Desember)` atau `📅 Rekap Tahunan — Tahun 2026`.)*

## Kenapa Data Win / Loss / BE Tidak Muncul di Suatu Thread?
Jika baris `✅ Win | ❌ Loss | ➖ BE (WR)` tidak muncul di hasil rekap suatu thread, penyebabnya adalah salah satu dari kondisi berikut:
1. **Belum ada tanda outcome (nilai masih 0 semua):** Jika belum ada satu pun chart yang diberi reaksi emoji (`✅`/`❌`/`➖`) atau kata kunci Win/Loss/BE pada periode tersebut, baris tersebut memang otomatis disembunyikan agar pesan tetap rapi.
2. **Kata kunci ditulis di pesan terpisah:** Kata kunci (`win`, `w`, `loss`, `ls`, `los`, `be`, dll.) harus berada **di pesan yang sama** dengan gambar/link chart, atau diberikan lewat **reaksi emoji** langsung pada pesan chart-nya. Menulis kata `win` di pesan teks baru yang terpisah tidak akan terbaca sebagai hasil chart sebelumnya.
3. **Pesan dikirim oleh orang lain (bukan pembuat thread):** Bot hanya membaca chart dan outcome dari pembuat thread (`owner_id`). Pesan atau chart dari anggota lain otomatis diabaikan.
4. **Di Rekap General memang tidak ditampilkan:** Thread `Rekap Bulanan`, `Rekap Kuartalan`, dan `Rekap Tahunan` hanya menampilkan total chart terkirim agar data antar jurnal yang berbeda pemilik tidak tercampur.

## Struktur File
- `rekap.py` — Script utama untuk membaca riwayat pesan, menyaring pembuat thread, menghitung chart & outcome, mengirim rekap, dan menge-pin pesan.
- `.github/workflows/rekap-bulanan.yml` — Jadwal otomatis GitHub Actions (`cron: "1 4,5 1 * *"`) untuk menangani 00:01 EDT/EST serta tombol pemicu manual.

## Konfigurasi yang Dibutuhkan

### 1. GitHub Secrets (`Settings -> Secrets and variables -> Actions`)
- `DISCORD_BOT_TOKEN` — Token bot dari Discord Developer Portal.
- `DISCORD_CHANNEL_ID` — ID Forum Channel jurnal utama.
- `DISCORD_REKAP_CHANNEL_ID` *(opsional)* — ID channel lain jika ingin rekap general dikirim terpisah dari forum utama.

### 2. Izin Bot di Discord
- **Privileged Gateway Intent:** Aktifkan `Message Content Intent` di Discord Developer Portal.
- **Role Permissions di Server:** `View Channels`, `Read Message History`, `Send Messages`, `Send Messages in Threads`, `Create Public Threads`, dan `Manage Messages` (untuk fitur auto-pin).

## Cara Tes Manual
1. Buka tab **Actions** di repository ini.
2. Pilih workflow **Rekap Chart Bulanan Discord**.
3. Klik **Run workflow** -> **Run workflow**.

> **Catatan:** GitHub otomatis menjeda jadwal `cron` jika repository tidak memiliki aktivitas commit selama 60 hari. Jika menerima email pengingat dari GitHub, cukup buka tab **Actions** lalu klik **Enable workflow**.

link installasi bot : https://discord.com/oauth2/authorize?client_id=1579418995226972160&permissions=76800&integration_type=0&scope=bot
