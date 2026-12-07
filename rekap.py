import os
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import requests

BOT_TOKEN = os.environ["DISCORD_BOT_TOKEN"]
CHANNEL_CHART_ID = os.environ["DISCORD_CHANNEL_ID"]
# Opsional: kalau mau kirim rekap ke channel berbeda, isi secret ini.
# Kalau kosong, rekap dikirim ke channel chart yang sama.
CHANNEL_REKAP_ID = os.environ.get("DISCORD_REKAP_CHANNEL_ID") or CHANNEL_CHART_ID

# Set False kalau mau hitung SEMUA pesan non-bot di channel tersebut
HANYA_GAMBAR_ATAU_LINK = True

WIB = ZoneInfo("Asia/Jakarta")
BULAN_ID = [
    "", "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember"
]
IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".gif")


def is_chart_message(msg: dict) -> bool:
    if msg.get("author", {}).get("bot"):
        return False

    if not HANYA_GAMBAR_ATAU_LINK:
        return True

    # Cek apakah ada lampiran gambar
    for att in msg.get("attachments", []):
        ctype = (att.get("content_type") or "").lower()
        fname = (att.get("filename") or "").lower()
        if ctype.startswith("image/") or fname.endswith(IMAGE_EXTS):
            return True

    # Cek apakah ada link TradingView atau embed gambar
    content = (msg.get("content") or "").lower()
    if "tradingview.com" in content:
        return True

    for embed in msg.get("embeds", []):
        if embed.get("image") or embed.get("thumbnail"):
            return True

    return False


def main():
    headers = {"Authorization": f"Bot {BOT_TOKEN}"}

    now = datetime.now(WIB)
    awal_bulan_ini = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    awal_bulan_lalu = (awal_bulan_ini - timedelta(days=1)).replace(
        day=1, hour=0, minute=0, second=0, microsecond=0
    )

    jumlah_chart = 0
    before_id = None
    selesai = False

    while not selesai:
        params = {"limit": 100}
        if before_id:
            params["before"] = before_id

        resp = requests.get(
            f"https://discord.com/api/v10/channels/{CHANNEL_CHART_ID}/messages",
            headers=headers,
            params=params,
            timeout=15,
        )
        resp.raise_for_status()
        messages = resp.json()

        if not messages:
            break

        for msg in messages:
            msg_time = datetime.fromisoformat(msg["timestamp"]).astimezone(WIB)

            if msg_time >= awal_bulan_ini:
                continue
            if msg_time < awal_bulan_lalu:
                selesai = True
                break

            if is_chart_message(msg):
                jumlah_chart += 1

        before_id = messages[-1]["id"]
        if len(messages) < 100:
            break
        time.sleep(0.3)

    nama_bulan_ini = f"{BULAN_ID[now.month]} {now.year}"
    nama_bulan_lalu = f"{BULAN_ID[awal_bulan_lalu.month]} {awal_bulan_lalu.year}"

    pesan = (
        f"📅 **Selamat Datang Bulan {nama_bulan_ini}!**\n\n"
        f"Rekap jurnal chart bulan **{nama_bulan_lalu}**:\n"
        f"📊 Total chart terkirim: **{jumlah_chart} kali**\n\n"
        f"Semangat evaluasi dan tetap konsisten di bulan baru! 🚀"
    )

    post_resp = requests.post(
        f"https://discord.com/api/v10/channels/{CHANNEL_REKAP_ID}/messages",
        headers=headers,
        json={"content": pesan},
        timeout=15,
    )
    post_resp.raise_for_status()
    print(f"Rekap terkirim: {jumlah_chart} chart untuk {nama_bulan_lalu}")


if __name__ == "__main__":
    main()
