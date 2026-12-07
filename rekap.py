import os
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import requests

BOT_TOKEN = os.environ["DISCORD_BOT_TOKEN"].strip()
CHANNEL_CHART_ID = os.environ["DISCORD_CHANNEL_ID"].strip()
CHANNEL_REKAP_ID = (os.environ.get("DISCORD_REKAP_CHANNEL_ID") or "").strip() or CHANNEL_CHART_ID

HANYA_GAMBAR_ATAU_LINK = True
KIRIM_PER_JURNAL = True          # Kirim pembatas tanggal + rekap ke tiap thread jurnal
KIRIM_REKAP_KESELURUHAN = True   # Kirim rekap gabungan semua cycle
PIN_PESAN_REKAP = True           # Otomatis pin pesan rekap yang baru dikirim
NAMA_THREAD_REKAP = "Rekap Bulanan"

WIB = ZoneInfo("Asia/Jakarta")
BULAN_ID = [
    "", "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember"
]
IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp")
BASE_URL = "https://discord.com/api/v10"


def is_chart_message(msg: dict) -> bool:
    if msg.get("author", {}).get("bot"):
        return False

    if not HANYA_GAMBAR_ATAU_LINK:
        return True

    for att in msg.get("attachments", []):
        ctype = (att.get("content_type") or "").lower()
        fname = (att.get("filename") or "").lower()
        if ctype == "image/gif" or fname.endswith(".gif"):
            continue
        if ctype.startswith("image/") or fname.endswith(IMAGE_EXTS):
            return True

    content = (msg.get("content") or "").lower()
    if "tradingview.com" in content:
        return True

    for embed in msg.get("embeds", []):
        if embed.get("type") == "gifv":
            continue
        url = (embed.get("url") or "").lower()
        if any(g in url for g in ("tenor.com", "giphy.com", ".gif")):
            continue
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

    resp = requests.get(
        f"{BASE_URL}/guilds/{guild_id}/threads/active",
        headers=headers,
        timeout=15,
    )
    resp.raise_for_status()
    for t in resp.json().get("threads", []):
        if t.get("parent_id") == forum_id:
            threads[t["id"]] = t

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


def pin_message(channel_id: str, message_id: str, headers: dict):
    resp = requests.put(
        f"{BASE_URL}/channels/{channel_id}/pins/{message_id}",
        headers=headers,
        timeout=15,
    )
    if not resp.ok:
        print(f"Gagal pin pesan {message_id} (pastikan bot punya izin Manage Messages):", resp.status_code, resp.text)


def send_to_thread(thread: dict, content: str, headers: dict, pin: bool = False):
    thread_id = thread["id"]
    if thread.get("thread_metadata", {}).get("archived"):
        requests.patch(
            f"{BASE_URL}/channels/{thread_id}",
            headers=headers,
            json={"archived": False},
            timeout=15,
        )

    resp = requests.post(
        f"{BASE_URL}/channels/{thread_id}/messages",
        headers=headers,
        json={"content": content},
        timeout=15,
    )
    if not resp.ok:
        print(f"Gagal kirim ke thread {thread.get('name')}:", resp.status_code, resp.text)
    resp.raise_for_status()

    if pin:
        msg_id = resp.json().get("id")
        if msg_id:
            pin_message(thread_id, msg_id, headers)


def main():
    headers = {"Authorization": f"Bot {BOT_TOKEN}"}
    now = datetime.now(WIB)

    # Kalau dipicu oleh jadwal otomatis (cron), pastikan sekarang benar-benar tanggal 1 WIB.
    # Kalau dijalankan manual lewat tombol "Run workflow", tetap langsung jalan buat tes.
    if os.environ.get("GITHUB_EVENT_NAME") == "schedule" and now.day != 1:
        print(f"Sekarang tanggal {now.day} WIB (bukan tanggal 1), skip dulu.")
        return

    awal_bulan_ini = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    awal_bulan_lalu = (awal_bulan_ini - timedelta(days=1)).replace(
        day=1, hour=0, minute=0, second=0, microsecond=0
    )

    tanggal_sekarang = f"{now.day} {BULAN_ID[now.month]} {now.year}"
    nama_bulan_ini = f"{BULAN_ID[now.month]} {now.year}"
    nama_bulan_lalu = f"{BULAN_ID[awal_bulan_lalu.month]} {awal_bulan_lalu.year}"

    ch_resp = requests.get(f"{BASE_URL}/channels/{CHANNEL_CHART_ID}", headers=headers, timeout=15)
    ch_resp.raise_for_status()
    ch_info = ch_resp.json()

    threads = []
    thread_rekap_lama = None
    rincian = []

    if ch_info.get("type") == 15:
        threads = get_forum_threads(CHANNEL_CHART_ID, ch_info["guild_id"], headers)
        total_chart = 0

        for t in threads:
            nama = t.get("name", "Tanpa Nama")
            if nama == NAMA_THREAD_REKAP:
                thread_rekap_lama = t
                continue
            if nama.startswith("Rekap Chart "):
                continue

            jml = count_charts_in_channel(t["id"], headers, awal_bulan_lalu, awal_bulan_ini)
            total_chart += jml
            rincian.append((nama, jml))

            if KIRIM_PER_JURNAL:
                pesan_jurnal = (
                    f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    f"📅 **{tanggal_sekarang}**\n"
                    f"📊 Rekap **{nama}** ({nama_bulan_lalu}): **{jml} kali**\n"
                    f"━━━━━━━━━━━━━━━━━━━━━━━━"
                )
                send_to_thread(t, pesan_jurnal, headers, pin=PIN_PESAN_REKAP)
                time.sleep(0.5)

        rincian.sort(key=lambda x: x[1], reverse=True)
    else:
        total_chart = count_charts_in_channel(CHANNEL_CHART_ID, headers, awal_bulan_lalu, awal_bulan_ini)

    if KIRIM_REKAP_KESELURUHAN:
        baris_pesan = [
            f"━━━━━━━━━━━━━━━━━━━━━━━━",
            f"📅 **Selamat Datang Bulan {nama_bulan_ini}!**\n",
            f"Rekap jurnal chart bulan **{nama_bulan_lalu}**:",
            f"📊 Total chart terkirim: **{total_chart} kali**",
        ]
        if rincian:
            baris_pesan.append("\n**Rincian per Cycle:**")
            for nama, jml in rincian:
                baris_pesan.append(f"- {nama}: **{jml}**")

        baris_pesan.append("\nSemangat evaluasi dan tetap konsisten di bulan baru! 🚀")
        baris_pesan.append("━━━━━━━━━━━━━━━━━━━━━━━━")
        pesan = "\n".join(baris_pesan)

        target_resp = requests.get(f"{BASE_URL}/channels/{CHANNEL_REKAP_ID}", headers=headers, timeout=15)
        target_resp.raise_for_status()
        target_info = target_resp.json()

        if target_info.get("type") == 15:
            target_thread = thread_rekap_lama
            if target_thread is None and CHANNEL_REKAP_ID != CHANNEL_CHART_ID:
                target_threads = get_forum_threads(CHANNEL_REKAP_ID, target_info["guild_id"], headers)
                target_thread = next((t for t in target_threads if t.get("name") == NAMA_THREAD_REKAP), None)

            if target_thread is not None:
                send_to_thread(target_thread, pesan, headers, pin=PIN_PESAN_REKAP)
            else:
                post_resp = requests.post(
                    f"{BASE_URL}/channels/{CHANNEL_REKAP_ID}/threads",
                    headers=headers,
                    json={
                        "name": NAMA_THREAD_REKAP,
                        "message": {"content": pesan},
                    },
                    timeout=15,
                )
                if not post_resp.ok:
                    print("Detail error Discord:", post_resp.status_code, post_resp.text)
                post_resp.raise_for_status()
                if PIN_PESAN_REKAP:
                    data = post_resp.json()
                    msg_id = (data.get("message") or {}).get("id") or data.get("id")
                    pin_message(data["id"], msg_id, headers)
        else:
            post_resp = requests.post(
                f"{BASE_URL}/channels/{CHANNEL_REKAP_ID}/messages",
                headers=headers,
                json={"content": pesan},
                timeout=15,
            )
            if not post_resp.ok:
                print("Detail error Discord:", post_resp.status_code, post_resp.text)
            post_resp.raise_for_status()
            if PIN_PESAN_REKAP:
                msg_id = post_resp.json().get("id")
                if msg_id:
                    pin_message(CHANNEL_REKAP_ID, msg_id, headers)

    print(f"Selesai! Total {total_chart} chart untuk {nama_bulan_lalu}")


if __name__ == "__main__":
    main()
