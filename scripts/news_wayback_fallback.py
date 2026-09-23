"""For press pages that failed live (block/403), save the latest Wayback capture instead."""
import csv
from urllib.parse import quote, unquote, urlsplit

from common import ARCHIVE, FAILED, LOGS, ROOT, append_row, get, safe_name, session, sha256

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
    host = urlsplit(url).netloc.removeprefix("www.")
    dest = ARCHIVE / "_raw" / "news" / host / (safe_name(unquote(urlsplit(url).path).strip("/").replace("/", "_"))[:120] + f"_wayback{snap['timestamp']}.html")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(resp.content)
    append_row(LOGS / "news_wayback.csv", HEADER, ["", "wayback:" + wb, url, str(dest.relative_to(ROOT)), sha256(dest), len(resp.content), resp.status_code])
    print(resp.status_code, url[:80])
