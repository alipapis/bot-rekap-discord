import os
import re
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import requests

BOT_TOKEN = os.environ["DISCORD_BOT_TOKEN"].strip()
RAW_CHANNEL_IDS = os.environ["DISCORD_CHANNEL_ID"]
CHANNEL_IDS = [cid.strip() for cid in re.split(r"[,\s]+", RAW_CHANNEL_IDS) if cid.strip()]
CUSTOM_REKAP_ID = (os.environ.get("DISCORD_REKAP_CHANNEL_ID") or "").strip()

HANYA_GAMBAR_ATAU_LINK = True
KIRIM_PER_JURNAL = True          # Kirim pembatas tanggal + rekap (+ WR) ke tiap thread jurnal
KIRIM_REKAP_KESELURUHAN = True   # Kirim rekap total chart + rincian WR per jurnal ke 3 thread terpisah
PIN_PESAN_REKAP = True           # Otomatis pin pesan rekap yang baru dikirim

NAMA_THREAD_BULANAN = "Rekap Bulanan"
NAMA_THREAD_KUARTALAN = "Rekap Kuartalan"
NAMA_THREAD_TAHUNAN = "Rekap Tahunan"
SEMUA_NAMA_REKAP = {NAMA_THREAD_BULANAN, NAMA_THREAD_KUARTALAN, NAMA_THREAD_TAHUNAN}
PREFIX_THREAD_DIABAIKAN = ("Rekap Chart ", "📌", "Panduan", "Info", "Rules")

NY_TZ = ZoneInfo("America/New_York")
BULAN_ID = [
    "", "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember"
]
IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp")
BASE_URL = "https://discord.com/api/v10"

WIN_EMOJIS = {"✅", "🟢", "💚", "☑️", "✔️"}
LOSS_EMOJIS = {"❌", "🔴", "✖️", "❎"}
BE_EMOJIS = {"➖", "⚪", "🟡", "⚖️"}

WIN_REGEX = re.compile(r"(?:^|\s)#?(win|tp|w)\b", re.IGNORECASE)
LOSS_REGEX = re.compile(r"(?:^|\s)#?(loss|sl|ls|los|l)\b", re.IGNORECASE)
BE_REGEX = re.compile(r"(?:^|\s)#?(be|bep|breakeven)\b", re.IGNORECASE)


def format_ny_tz_label(dt: datetime) -> str:
    tz_abbr = dt.tzname() or "NY"
    offset = dt.utcoffset()
    offset_hours = int(offset.total_seconds() // 3600) if offset else -5
    sign = "+" if offset_hours >= 0 else ""
    dst = dt.dst()
    dst_info = "Daylight Saving" if dst and dst.total_seconds() != 0 else "Standard Time"
    return f"New York ({tz_abbr}, UTC{sign}{offset_hours} • {dst_info})"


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


def detect_outcome(msg: dict) -> str | None:
    for reaction in msg.get("reactions", []):
        emoji_name = (reaction.get("emoji") or {}).get("name") or ""
        if emoji_name in WIN_EMOJIS:
            return "win"
        if emoji_name in LOSS_EMOJIS:
            return "loss"
        if emoji_name in BE_EMOJIS:
            return "be"

    content = msg.get("content") or ""
    if WIN_REGEX.search(content):
        return "win"
    if LOSS_REGEX.search(content):
        return "loss"
    if BE_REGEX.search(content):
        return "be"

    return None


def format_wr(win: int, loss: int) -> str:
    decided = win + loss
    if decided == 0:
        return "-"
    return f"{(win / decided) * 100:.1f}%"


def build_active_periods(now: datetime) -> list[dict]:
    awal_bulan_ini = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    awal_bulan_lalu = (awal_bulan_ini - timedelta(days=1)).replace(
        day=1, hour=0, minute=0, second=0, microsecond=0
    )

    periods = [
        {
            "key": "bulanan",
            "judul": "Bulanan",
            "thread_name": NAMA_THREAD_BULANAN,
            "label": f"{BULAN_ID[awal_bulan_lalu.month]} {awal_bulan_lalu.year}",
            "start": awal_bulan_lalu,
            "end": awal_bulan_ini,
        }
    ]

    if now.month in (1, 4, 7, 10):
        if now.month == 1:
            q_start = datetime(now.year - 1, 10, 1, tzinfo=NY_TZ)
            q_label = f"Q4 {now.year - 1} (Oktober–Desember)"
        elif now.month == 4:
            q_start = datetime(now.year, 1, 1, tzinfo=NY_TZ)
            q_label = f"Q1 {now.year} (Januari–Maret)"
        elif now.month == 7:
            q_start = datetime(now.year, 4, 1, tzinfo=NY_TZ)
            q_label = f"Q2 {now.year} (April–Juni)"
        else:
            q_start = datetime(now.year, 7, 1, tzinfo=NY_TZ)
            q_label = f"Q3 {now.year} (Juli–September)"

        periods.append(
            {
                "key": "kuartalan",
                "judul": "Kuartalan",
                "thread_name": NAMA_THREAD_KUARTALAN,
                "label": q_label,
                "start": q_start,
                "end": awal_bulan_ini,
            }
        )

    if now.month == 1:
        y_start = datetime(now.year - 1, 1, 1, tzinfo=NY_TZ)
        periods.append(
            {
                "key": "tahunan",
                "judul": "Tahunan",
                "thread_name": NAMA_THREAD_TAHUNAN,
                "label": f"Tahun {now.year - 1}",
                "start": y_start,
                "end": awal_bulan_ini,
            }
        )

    return periods


def count_charts_multi_period(
    channel_id: str,
    headers: dict,
    periods: list[dict],
    owner_id: str | None = None,
) -> dict:
    earliest_start = min(p["start"] for p in periods)
    latest_end = max(p["end"] for p in periods)
    results = {p["key"]: {"total": 0, "win": 0, "loss": 0, "be": 0} for p in periods}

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
            msg_time = datetime.fromisoformat(msg["timestamp"]).astimezone(NY_TZ)
            if msg_time >= latest_end:
                continue
            if msg_time < earliest_start:
                selesai = True
                break

            if owner_id and (msg.get("author") or {}).get("id") != owner_id:
                continue

            if is_chart_message(msg):
                outcome = detect_outcome(msg)
                for p in periods:
                    if p["start"] <= msg_time < p["end"]:
                        st = results[p["key"]]
                        st["total"] += 1
                        if outcome:
                            st[outcome] += 1

        before_id = messages[-1]["id"]
        if len(messages) < 100:
            break
        time.sleep(0.3)

    return results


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
        print(f"Gagal pin pesan {message_id} (cek izin Manage Messages):", resp.status_code, resp.text)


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


def send_general_recap(
    target_info: dict,
    target_id: str,
    thread_name: str,
    existing_threads_by_name: dict,
    content: str,
    headers: dict,
):
    if target_info.get("type") == 15:
        target_thread = existing_threads_by_name.get(thread_name)
        if target_thread is not None:
            send_to_thread(target_thread, content, headers, pin=PIN_PESAN_REKAP)
        else:
            post_resp = requests.post(
                f"{BASE_URL}/channels/{target_id}/threads",
                headers=headers,
                json={
                    "name": thread_name,
                    "message": {"content": content},
                },
                timeout=15,
            )
            if not post_resp.ok:
                print(f"Detail error Discord ({thread_name}):", post_resp.status_code, post_resp.text)
            post_resp.raise_for_status()
            data = post_resp.json()
            existing_threads_by_name[thread_name] = data
            if PIN_PESAN_REKAP:
                msg_id = (data.get("message") or {}).get("id") or data.get("id")
                pin_message(data["id"], msg_id, headers)
    else:
        post_resp = requests.post(
            f"{BASE_URL}/channels/{target_id}/messages",
            headers=headers,
            json={"content": content},
            timeout=15,
        )
        if not post_resp.ok:
            print("Detail error Discord:", post_resp.status_code, post_resp.text)
        post_resp.raise_for_status()
        if PIN_PESAN_REKAP:
            msg_id = post_resp.json().get("id")
            if msg_id:
                pin_message(target_id, msg_id, headers)


def process_channel(
    channel_id: str,
    target_rekap_id: str,
    headers: dict,
    periods: list[dict],
    tanggal_sekarang: str,
    nama_bulan_ini: str,
    label_tz: str,
):
    ch_resp = requests.get(f"{BASE_URL}/channels/{channel_id}", headers=headers, timeout=15)
    ch_resp.raise_for_status()
    ch_info = ch_resp.json()

    rekap_threads_by_name = {}
    rincian_per_period = {p["key"]: [] for p in periods}
    total_chart_per_period = {p["key"]: 0 for p in periods}

    if ch_info.get("type") == 15:
        threads = get_forum_threads(channel_id, ch_info["guild_id"], headers)

        for t in threads:
            nama = t.get("name", "Tanpa Nama")
            if nama in SEMUA_NAMA_REKAP:
                rekap_threads_by_name[nama] = t
                continue
            if nama.startswith(PREFIX_THREAD_DIABAIKAN):
                continue

            hasil_thread = count_charts_multi_period(
                t["id"], headers, periods, owner_id=t.get("owner_id")
            )

            for p in periods:
                pk = p["key"]
                st = hasil_thread[pk]
                total_chart_per_period[pk] += st["total"]
                rincian_per_period[pk].append((nama, st))

                if KIRIM_PER_JURNAL:
                    baris_jurnal = [
                        "━━━━━━━━━━━━━━━━━━━━━━━━",
                        f"📅 **{tanggal_sekarang}**",
                        f"🕒 Patokan waktu: {label_tz}",
                        f"📊 Rekap {p['judul']} **{nama}** ({p['label']}): **{st['total']} kali**",
                    ]
                    if st["win"] + st["loss"] + st["be"] > 0:
                        wr = format_wr(st["win"], st["loss"])
                        baris_jurnal.append(
                            f"✅ Win: **{st['win']}** | ❌ Loss: **{st['loss']}** | ➖ BE: **{st['be']}** (WR: **{wr}**)"
                        )
                    baris_jurnal.append("━━━━━━━━━━━━━━━━━━━━━━━━")
                    send_to_thread(t, "\n".join(baris_jurnal), headers, pin=PIN_PESAN_REKAP)
                    time.sleep(0.5)

        for p in periods:
            rincian_per_period[p["key"]].sort(key=lambda x: x[1]["total"], reverse=True)
    else:
        hasil = count_charts_multi_period(channel_id, headers, periods)
        for p in periods:
            total_chart_per_period[p["key"]] = hasil[p["key"]]["total"]

    if KIRIM_REKAP_KESELURUHAN:
        target_resp = requests.get(f"{BASE_URL}/channels/{target_rekap_id}", headers=headers, timeout=15)
        target_resp.raise_for_status()
        target_info = target_resp.json()

        if target_info.get("type") == 15 and target_rekap_id != channel_id:
            target_threads = get_forum_threads(target_rekap_id, target_info["guild_id"], headers)
            for t in target_threads:
                if t.get("name") in SEMUA_NAMA_REKAP:
                    rekap_threads_by_name[t["name"]] = t

        for p in periods:
            pk = p["key"]
            total_chart = total_chart_per_period[pk]
            rincian = rincian_per_period[pk]

            header_pembuka = (
                f"📅 **Selamat Datang Bulan {nama_bulan_ini}!**\n"
                if pk == "bulanan"
                else f"📅 **Rekap {p['judul']} — {p['label']}**\n"
            )

            baris_pesan = [
                "━━━━━━━━━━━━━━━━━━━━━━━━",
                header_pembuka,
                f"🕒 Patokan waktu: {label_tz}",
                f"Rekap jurnal chart **{p['label']}**:",
                f"📊 Total chart terkirim: **{total_chart} kali**",
            ]

            if rincian:
                baris_pesan.append("\n**Rincian per Jurnal:**")
                for nama, st in rincian:
                    if st["win"] + st["loss"] + st["be"] > 0:
                        wr = format_wr(st["win"], st["loss"])
                        baris_pesan.append(
                            f"- {nama}: **{st['total']}** (✅ {st['win']} | ❌ {st['loss']} | ➖ {st['be']} | WR {wr})"
                        )
                    else:
                        baris_pesan.append(f"- {nama}: **{st['total']}**")

            baris_pesan.append("\nSemangat evaluasi dan tetap konsisten! 🚀")
            baris_pesan.append("━━━━━━━━━━━━━━━━━━━━━━━━")

            send_general_recap(
                target_info=target_info,
                target_id=target_rekap_id,
                thread_name=p["thread_name"],
                existing_threads_by_name=rekap_threads_by_name,
                content="\n".join(baris_pesan),
                headers=headers,
            )
            time.sleep(0.5)

    print(f"Berhasil memproses channel #{ch_info.get('name', channel_id)} ({channel_id})")


def main():
    headers = {"Authorization": f"Bot {BOT_TOKEN}"}
    now = datetime.now(NY_TZ)

    if os.environ.get("GITHUB_EVENT_NAME") == "schedule" and not (now.day == 1 and now.hour == 0):
        print(f"Sekarang {now.strftime('%d %b %Y %H:%M %Z')} (bukan tgl 1 jam 00 NY), skip dulu.")
        return

    periods = build_active_periods(now)
    tanggal_sekarang = f"{now.day} {BULAN_ID[now.month]} {now.year}"
    nama_bulan_ini = f"{BULAN_ID[now.month]} {now.year}"
    label_tz = format_ny_tz_label(now)

    for cid in CHANNEL_IDS:
        target_id = CUSTOM_REKAP_ID if (len(CHANNEL_IDS) == 1 and CUSTOM_REKAP_ID) else cid
        try:
            process_channel(cid, target_id, headers, periods, tanggal_sekarang, nama_bulan_ini, label_tz)
        except Exception as e:
            print(f"ERROR di channel {cid}: {e}")
        time.sleep(1)

    print("Selesai! Periode aktif:", ", ".join(p["label"] for p in periods))


if __name__ == "__main__":
    main()
