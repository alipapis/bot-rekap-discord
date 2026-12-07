import os
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import requests

BOT_TOKEN = os.environ["DISCORD_BOT_TOKEN"].strip()
CHANNEL_CHART_ID = os.environ["DISCORD_CHANNEL_ID"].strip()
# Opsional: isi dengan ID text channel biasa (misal #chat atau #rekap)
# kalau mau hasil rekap dikirim ke sana. Kalau kosong, bot otomatis
# bikin post baru di dalam Forum #jurnal-mmxm-qt.
CHANNEL_REKAP_ID = (os.environ.get("DISCORD_REKAP_CHANNEL_ID") or "").strip() or CHANNEL_CHART_ID

HANYA_GAMBAR_ATAU_LINK = True

WIB = ZoneInfo("Asia/Jakarta")
BULAN_ID = [
    "", "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember"
]
IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".gif")
BASE_URL = "https://discord.com/api/v10"


def is_chart_message(msg: dict) -> bool:
    if msg.get("author", {}).get("bot"):
        return False

    if not HANYA_GAMBAR_ATAU_LINK:
        return True

    for att in msg.get("attachments", []):
        ctype = (att.get("content_type") or "").lower()
        fname = (att.get("filename") or "").lower()
        if ctype.startswith("image/") or fname.endswith(IMAGE_EXTS):
            return True

    content = (msg.get("content") or "").lower()
    if "tradingview.com" in content:
        return True

    for embed in msg.get("embeds", []):
        if embed.get("image") or embed.get("thumbnail"):
            return True

    return False


def count_charts_in_channel(channel_id: str, headers: dict, start_dt: datetime, end_dt: datetime) -> int:
    jumlah = 0
    before_id = None
    selesai = False

    while not selesai:
        params = {"limit": 100}
        if before_id:
            params["before"] = before_id

        resp = requests.get(
            f"{BASE_URL}/channels/{channel_id}/messages",
            headers=headers,
            params=params,
            timeout=15,
        )
        if not resp.ok:
            print(f"Gagal baca channel {channel_id}:", resp.status_code, resp.text)
            resp.raise_for_status()

        messages = resp.json()
        if not messages:
            break

        for msg in messages:
            msg_time = datetime.fromisoformat(msg["timestamp"]).astimezone(WIB)
            if msg_time >= end_dt:
                continue
            if msg_time < start_dt:
                selesai = True
                break
            if is_chart_message(msg):
                jumlah += 1

        before_id = messages[-1]["id"]
        if len(messages) < 100:
            break
        time.sleep(0.3)

    return jumlah


def get_forum_threads(forum_id: str, guild_id: str, headers: dict) -> list[dict]:
    threads = {}

    # 1. Ambil semua thread yang masih aktif di server, filter milik forum ini
    resp = requests.get(
        f"{BASE_URL}/guilds/{guild_id}/threads/active",
        headers=headers,
        timeout=15,
    )
    resp.raise_for_status()
    for t in resp.json().get("threads", []):
        if t.get("parent_id") == forum_id:
            threads[t["id"]] = t

    # 2. Ambil semua thread yang sudah terarsip di forum ini
    before_ts = None
    while True:
        params = {"limit": 100}
        if before_ts:
            params["before"] = before_ts

        arch_resp = requests.get(
            f"{BASE_URL}/channels/{forum_id}/threads/archived/public",
            headers=headers,
            params=params,
            timeout=15,
        )
        if not arch_resp.ok:
            break

        data = arch_resp.json()
        batch = data.get("threads", [])
        for t in batch:
            threads[t["id"]] = t

        if not data.get("has_more") or not batch:
            break
        before_ts = batch[-1].get("thread_metadata", {}).get("archive_timestamp")
        if not before_ts:
            break
        time.sleep(0.3)

    return list(threads.values())


def main():
    headers = {"Authorization": f"Bot {BOT_TOKEN}"}

    now = datetime.now(WIB)
    awal_bulan_ini = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    awal_bulan_lalu = (awal_bulan_ini - timedelta(days=1)).replace(
        day=1, hour=0, minute=0, second=0, microsecond=0
    )

    # Cek tipe channel sumber (15 = Forum Channel)
    ch_resp = requests.get(f"{BASE_URL}/channels/{CHANNEL_CHART_ID}", headers=headers, timeout=15)
    ch_resp.raise_for_status()
    ch_info = ch_resp.json()

    rincian = []
    if ch_info.get("type") == 15:
        threads = get_forum_threads(CHANNEL_CHART_ID, ch_info["guild_id"], headers)
        total_chart = 0
        for t in threads:
            nama = t.get("name", "Tanpa Nama")
            if nama.startswith("Rekap Chart "):
                continue
            jml = count_charts_in_channel(t["id"], headers, awal_bulan_lalu, awal_bulan_ini)
            total_chart += jml
            rincian.append((nama, jml))
        rincian.sort(key=lambda x: x[1], reverse=True)
    else:
        total_chart = count_charts_in_channel(CHANNEL_CHART_ID, headers, awal_bulan_lalu, awal_bulan_ini)

    nama_bulan_ini = f"{BULAN_ID[now.month]} {now.year}"
    nama_bulan_lalu = f"{BULAN_ID[awal_bulan_lalu.month]} {awal_bulan_lalu.year}"

    baris_pesan = [
        f"📅 **Selamat Datang Bulan {nama_bulan_ini}!**\n",
        f"Rekap jurnal chart bulan **{nama_bulan_lalu}**:",
        f"📊 Total chart terkirim: **{total_chart} kali**",
    ]
    if rincian:
        baris_pesan.append("\n**Rincian per Cycle:**")
        for nama, jml in rincian:
            baris_pesan.append(f"- {nama}: **{jml}**")

    baris_pesan.append("\nSemangat evaluasi dan tetap konsisten di bulan baru! 🚀")
    pesan = "\n".join(baris_pesan)

    # Cek tipe channel tujuan pengiriman rekap
    target_resp = requests.get(f"{BASE_URL}/channels/{CHANNEL_REKAP_ID}", headers=headers, timeout=15)
    target_resp.raise_for_status()
    target_info = target_resp.json()

    if target_info.get("type") == 15:
        # Kalau tujuan adalah Forum Channel, buat Post/Thread baru
        post_resp = requests.post(
            f"{BASE_URL}/channels/{CHANNEL_REKAP_ID}/threads",
            headers=headers,
            json={
                "name": f"Rekap Chart {nama_bulan_lalu}",
                "message": {"content": pesan},
            },
            timeout=15,
        )
    else:
        # Kalau tujuan adalah Text Channel biasa
        post_resp = requests.post(
            f"{BASE_URL}/channels/{CHANNEL_REKAP_ID}/messages",
            headers=headers,
            json={"content": pesan},
            timeout=15,
        )

    if not post_resp.ok:
        print("Detail error Discord:", post_resp.status_code, post_resp.text)
    post_resp.raise_for_status()
    print(f"Rekap terkirim: {total_chart} chart untuk {nama_bulan_lalu}")


if __name__ == "__main__":
    main()
