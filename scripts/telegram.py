"""Scrape a public Telegram channel through its public web preview (t.me/s/<channel>).

No login. Saves posts (text, date, media links) to archive/_raw/telegram/<channel>.jsonl.
Usage: python scripts/telegram.py kamalkhatib
"""
import json
import re
import sys

from bs4 import BeautifulSoup

from common import fail, get, session
from textstore import TEXT


def main(channel):
    s = session()
    out = TEXT / "telegram" / f"{channel}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    seen = set()
    if out.exists():
        seen = {json.loads(l)["id"] for l in open(out, encoding="utf-8")}
    before = None
    with open(out, "a", encoding="utf-8") as f:
        while True:
            url = f"https://t.me/s/{channel}" + (f"?before={before}" if before else "")
            try:
                r = get(s, url, delay=3)
            except Exception as e:
                fail(url, e, f"telegram:{channel}")
                break
            soup = BeautifulSoup(r.text, "html.parser")
            msgs = soup.select("div.tgme_widget_message[data-post]")
            if not msgs:
                break
            ids = []
            for m in msgs:
                pid = int(m["data-post"].split("/")[-1])
                ids.append(pid)
                if pid in seen:
                    continue
                t = m.select_one(".tgme_widget_message_text")
                d = m.select_one("time[datetime]")
                media = [a.get("href") for a in m.select("a.tgme_widget_message_photo_wrap, a.tgme_widget_message_video_player")]
                media += [v.get("src") for v in m.select("video[src]")]
                rec = {
                    "id": pid,
                    "url": f"https://t.me/{channel}/{pid}",
                    "date": d["datetime"] if d else None,
                    "text": t.get_text("\n", strip=True) if t else "",
                    "media": [x for x in media if x],
                    "views": (m.select_one(".tgme_widget_message_views") or {}).get_text() if m.select_one(".tgme_widget_message_views") else None,
                    "source_url": url,
                }
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                seen.add(pid)
            f.flush()
            nxt = min(ids)
            if before is not None and nxt >= before:
                break
            before = nxt
            if before <= 1:
                break
    print(f"telegram {channel}: {len(seen)} posts", flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
