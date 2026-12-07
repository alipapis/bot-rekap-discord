# Bot Rekap Chart Bulanan Discord

Bot otomatis berbasis Python dan GitHub Actions untuk merekap jumlah chart serta performa (Win, Loss, BE, dan Win Rate) di **Discord Forum Channel** secara berkala (Bulanan, Kuartalan, dan Tahunan) tanpa perlu server 24 jam. Mendukung **satu maupun banyak server/forum sekaligus**.

## Rekomendasi Penerapan (Gunakan Forum Channel)
Bot ini sangat direkomendasikan diterapkan pada channel bertipe **Forum** (`Create Channel -> Channel Type: Forum`), bukan Text Channel biasa, karena:
1. **Jurnal Terpisah & Rapi:** Setiap topik, kategori, atau anggota bisa memiliki 1 post/thread jurnal sendiri sehingga riwayat chart tidak saling bercampur.
2. **Diskusi Aman Tanpa Merusak Data:** Fitur filter **Pembuat Thread (`owner_id`)** bekerja optimal di Forum—anggota lain tetap bebas berkomentar atau mengirim gambar chart untuk bertanya tanpa ikut terhitung ke data pemilik thread.
3. **Rekap Terstruktur Otomatis:** Bot otomatis membuat dan mengisi 3 thread khusus (**`Rekap Bulanan`**, **`Rekap Kuartalan`**, **`Rekap Tahunan`**) secara berderet, serta otomatis membaca maupun membuka arsip thread lama saat waktu rekap tiba.
4. **Fleksibel:** Bebas menambah, menghapus, atau mengganti nama post/thread maupun mengganti nama Forum Channel kapan saja tanpa perlu mengubah kode (ID channel hanya berubah jika Forum Channel utamanya dihapus).

## Patokan Waktu & Jadwal Otomatis
Bot menggunakan zona waktu **New York (`America/New_York`)** untuk batas pergantian hari, bulan, kuartal, tahun, serta jadwal pengirimannya. Perubahan jam musim panas/dingin terdeteksi otomatis:
- **EST (`UTC-5` • Standard Time):** berlaku sekitar November–Maret (terkirim pukul **00:01 NY** ≈ **12:01 WIB**).
- **EDT (`UTC-4` • Daylight Saving):** berlaku sekitar Maret–November (terkirim pukul **00:01 NY** ≈ **11:01 WIB**).
- Status zona waktu aktif otomatis ditampilkan pada setiap pesan rekap.

### Periode Rekap
1. **Bulanan:** Setiap tanggal **1** tiap bulan (merekap 1 bulan sebelumnya).
2. **Kuartalan (per 3 bulan):** Setiap **1 April** (Q1), **1 Juli** (Q2), **1 Oktober** (Q3), dan **1 Januari** (Q4).
3. **Tahunan:** Setiap **1 Januari** (merekap penuh Januari–Desember tahun sebelumnya).

## Fitur & Aturan Hitung
- **Dukungan Multi-Server:** Satu bot dapat merekap banyak Forum Channel dari server berbeda sekaligus cukup dengan memisahkan ID channel menggunakan koma di secret `DISCORD_CHANNEL_ID`. Jika satu server gagal/error, server lain tetap berjalan normal.
- **Filter Pembuat Thread (OP Only):** Di setiap thread jurnal, bot hanya menghitung pesan yang dikirim oleh pembuat thread tersebut (`owner_id`).
- **Hitung 1 per Pesan:**
  - Menghitung **1** untuk setiap pesan yang memuat gambar (`.png`, `.jpg`, `.jpeg`, `.webp`), embed gambar, atau link `tradingview.com`.
  - Banyak gambar/link dalam 1 kali kirim tetap dihitung **1**.
  - Pesan teks biasa, pesan bot, dan **GIF** (`.gif`, Tenor, Giphy) otomatis diabaikan.
- **Deteksi Win / Loss / BE & Win Rate (tidak sensitif huruf besar/kecil):**
  - **Win:** Reaksi emoji `✅` / `🟢` atau kata kunci `win`, `tp`, `w`, `W` (pakai `#` maupun tidak).
  - **Loss:** Reaksi emoji `❌` / `🔴` atau kata kunci `loss`, `sl`, `ls`, `los`, `l`, `L` (pakai `#` maupun tidak).
  - **BE:** Reaksi emoji `➖` / `⚪` atau kata kunci `be`, `bep`, `breakeven` (pakai `#` maupun tidak).
- **Pembagian Output & Auto-Pin:**
  - **Rekap Per Jurnal:** Dikirim langsung ke dalam masing-masing thread jurnal (Total Chart + Win/Loss/BE/WR) dan otomatis di-pin.
  - **Rekap General:** Dipisah ke 3 thread berderet (**`Rekap Bulanan`**, **`Rekap Kuartalan`**, **`Rekap Tahunan`**). Bagian atas menampilkan total chart keseluruhan (tanpa menggabungkan Win/Loss antar jurnal), lalu di bawahnya menampilkan rincian tiap jurnal lengkap dengan Win/Loss/BE/WR masing-masing, dan otomatis di-pin.

## Cara Menggunakan Bot Ini

### Opsi 1: Pakai Langsung Bot Saya (Tanpa Setup GitHub)
Cocok kalau kamu ingin langsung pakai tanpa perlu bikin bot atau akun GitHub sendiri:
1. Undang bot ke server Discord kamu melalui link ini: **[Invite Bot](MASUKKAN_LINK_INVITE_BOT_DISINI)**
2. Buat **Forum Channel** khusus jurnal di server kamu.
3. Aktifkan **Developer Mode** di Discord (`Settings -> Advanced -> Developer Mode`), lalu klik kanan Forum Channel tersebut -> **Copy Channel ID**.
4. Kirim **Channel ID** tersebut ke **`@username_kamu`** untuk aktivasi jadwal rekap otomatis.

> **Catatan:** Setelah invite, bot belum otomatis merekap sebelum Channel ID forum kamu didaftarkan.

### Opsi 2: Pasang Mandiri di GitHub Pribadi (Self-Host Gratis)
Cocok kalau kamu ingin menjalankan bot atas nama sendiri dengan kontrol penuh:
1. **Buat Bot di Discord Developer Portal:**
   - Buat aplikasi baru -> menu **Bot** -> salin **Bot Token** dan aktifkan **`Message Content Intent`**.
   - Masuk ke **OAuth2 -> URL Generator** -> centang scope `bot` dan izin: `View Channels`, `Read Message History`, `Send Messages`, `Send Messages in Threads`, `Create Public Threads`, `Manage Messages` -> buka link untuk mengundang bot ke server kamu.
2. **Fork Repository Ini:**
   - Klik tombol **Fork** di pojok kanan atas halaman ini untuk menyalin kode ke akun GitHub kamu.
3. **Isi GitHub Secrets:**
   - Di repo hasil Fork, buka **Settings -> Secrets and variables -> Actions -> New repository secret**.
   - Tambahkan `DISCORD_BOT_TOKEN` (isi Bot Token) dan `DISCORD_CHANNEL_ID` (isi ID Forum Channel; jika lebih dari satu, pisahkan dengan koma).
   - *(Opsional, khusus mode 1 channel)* Tambahkan `DISCORD_REKAP_CHANNEL_ID` jika ingin rekap general dikirim ke channel terpisah.
4. **Aktifkan & Tes:**
   - Buka tab **Actions** -> aktifkan workflow -> pilih **Rekap Chart Bulanan Discord** -> klik **Run workflow** untuk mengetes langsung.

> **Catatan GitHub Actions:** GitHub otomatis menjeda jadwal `cron` jika repository tidak memiliki aktivitas commit selama 60 hari. Jika menerima email pengingat dari GitHub, cukup buka tab **Actions** lalu klik **Enable workflow**.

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
- Jurnal A: 15 (✅ 9 | ❌ 4 | ➖ 2 | WR 69.2%)
- Jurnal B: 12 (✅ 7 | ❌ 4 | ➖ 1 | WR 63.6%)
- Jurnal C: 1

Semangat evaluasi dan tetap konsisten! 🚀
━━━━━━━━━━━━━━━━━━━━━━━━
```
*(Untuk `Rekap Kuartalan` dan `Rekap Tahunan`, judul atas otomatis berubah menjadi `📅 Rekap Kuartalan — Q4 2026 (Oktober–Desember)` atau `📅 Rekap Tahunan — Tahun 2026`.)*

## Kenapa Data Win / Loss / BE Tidak Muncul di Suatu Thread?
Jika baris `✅ Win | ❌ Loss | ➖ BE (WR)` tidak muncul di hasil rekap suatu thread, penyebabnya adalah salah satu dari kondisi berikut:
1. **Belum ada tanda outcome (nilai masih 0 semua):** Jika belum ada satu pun chart yang diberi reaksi emoji (`✅`/`❌`/`➖`) atau kata kunci Win/Loss/BE pada periode tersebut, baris tersebut otomatis disembunyikan agar pesan tetap rapi.
2. **Kata kunci ditulis di pesan terpisah:** Kata kunci (`win`, `w`, `loss`, `l`, `ls`, `los`, `be`, dll.) harus berada **di pesan yang sama** dengan gambar/link chart, atau diberikan lewat **reaksi emoji** langsung pada pesan chart-nya. Menulis kata `win` di pesan teks baru yang terpisah tidak akan terbaca sebagai hasil chart sebelumnya.
3. **Pesan dikirim oleh orang lain (bukan pembuat thread):** Bot hanya membaca chart dan outcome dari pembuat thread (`owner_id`). Pesan atau chart dari anggota lain otomatis diabaikan.

## Struktur File
- `rekap.py` — Script utama untuk membaca riwayat pesan, menyaring pembuat thread, menghitung chart & outcome, mengirim rekap, dan menge-pin pesan.
- `.github/workflows/rekap-bulanan.yml` — Jadwal otomatis GitHub Actions (`cron: "1 4,5 1 * *"`) untuk menangani 00:01 EDT/EST serta tombol pemicu manual.
