# Bot Rekap Chart Bulanan Discord

Bot otomatis berbasis Python dan GitHub Actions untuk merekap jumlah chart jurnal trading di Discord Forum Channel setiap pergantian bulan.

## Fitur Utama
- **Jadwal Otomatis:** Berjalan setiap tanggal **1 pukul 00:01 WIB** (`Asia/Jakarta`) tanpa perlu server 24 jam.
- **Membaca Semua Thread Forum:** Otomatis mendeteksi seluruh post/thread aktif maupun terarsip di dalam Forum Channel jurnal (termasuk thread baru yang ditambahkan nanti).
- **Aturan Hitung Akurat (1 per Pesan):**
  - Menghitung **1** untuk setiap pesan yang memuat gambar (`.png`, `.jpg`, `.jpeg`, `.webp`), embed gambar, atau link `tradingview.com`.
  - Pesan berisi banyak gambar/link dalam 1 kali kirim tetap dihitung **1**.
  - Pesan teks biasa (catatan/pembatas), pesan bot, dan file/link **GIF** otomatis diabaikan.
- **Rekap Per Jurnal + Rekap Keseluruhan:**
  - Mengirim pembatas tanggal awal bulan beserta jumlah chart bulan kemarin langsung di masing-masing thread jurnal.
  - Mengirim rekap gabungan semua cycle secara berderet di satu thread khusus bernama **`Rekap Bulanan`**.
- **Auto-Pin:** Otomatis menge-pin pesan rekap terbaru di setiap thread agar mudah dicari kembali.

## Struktur File
- `rekap.py` — Script utama untuk membaca riwayat pesan bulan sebelumnya, menghitung chart, mengirim rekap, dan menge-pin pesan.
- `.github/workflows/rekap-bulanan.yml` — Pengaturan jadwal otomatis GitHub Actions (`cron: "1 17 28-31 * *"`) serta tombol pemicu manual.

## Konfigurasi yang Dibutuhkan

### 1. GitHub Secrets (`Settings -> Secrets and variables -> Actions`)
- `DISCORD_BOT_TOKEN` — Token bot dari Discord Developer Portal.
- `DISCORD_CHANNEL_ID` — ID Forum Channel jurnal utama.
- `DISCORD_REKAP_CHANNEL_ID` *(opsional)* — ID channel lain jika ingin rekap keseluruhan dikirim terpisah dari forum utama.

### 2. Izin Bot di Discord
- **Privileged Gateway Intent:** Aktifkan `Message Content Intent` di Discord Developer Portal.
- **Role Permissions di Server:** `View Channels`, `Read Message History`, `Send Messages`, `Send Messages in Threads`, `Create Public Threads`, dan `Manage Messages` (untuk fitur auto-pin).

## Cara Tes Manual
1. Buka tab **Actions** di repository ini.
2. Pilih workflow **Rekap Chart Bulanan Discord**.
3. Klik **Run workflow** -> **Run workflow**.

> **Catatan:** GitHub otomatis menjeda jadwal `cron` jika repository tidak memiliki aktivitas commit selama 60 hari. Jika menerima email pengingat dari GitHub, cukup buka tab **Actions** lalu klik **Enable workflow**.

link installasi bot : https://discord.com/oauth2/authorize?client_id=1579418995226972160&permissions=76800&integration_type=0&scope=bot
