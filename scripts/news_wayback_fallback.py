"""For press pages that failed live (block/403), take the text of the latest Wayback capture instead."""
import csv
from urllib.parse import quote

from common import FAILED, LOGS, append_row, get, session
from textstore import TEXT, append_jsonl, extract_main, page_title

HEADER = ["person", "outlet", "url", "local_path", "sha256", "bytes", "http_status"]
s = session()
done = {r["url"] for r in csv.DictReader(open(LOGS / "news_wayback.csv", encoding="utf-8"))} if (LOGS / "news_wayback.csv").exists() else set()
for r in csv.DictReader(open(FAILED, encoding="utf-8")):
    url = r["url"]
    if r["stream"] != "news" or url in done or url.startswith("http://"):  # bare NGO homepages are in the wayback stream
        continue
    avail = get(s, f"https://archive.org/wayback/available?url={quote(url, safe='')}", delay=2).json()
    snap = avail.get("archived_snapshots", {}).get("closest")
    if not snap:
        append_row(LOGS / "news_wayback.csv", HEADER, ["", "", url, "", "", 0, "no snapshot"])
        continue
    wb = snap["url"].replace(f"/{snap['timestamp']}/", f"/{snap['timestamp']}id_/")
    resp = get(s, wb, delay=2)
    append_jsonl(TEXT / "news.jsonl", {"url": url, "archived_from": "wayback", "wayback_url": wb,
                                       "title": page_title(resp.content), "text": extract_main(resp.content, url)})
    append_row(LOGS / "news_wayback.csv", HEADER, ["", "wayback:" + wb, url, "archive/text/news.jsonl", "", len(resp.content), resp.status_code])
    print(resp.status_code, url[:80])
