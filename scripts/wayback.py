"""Fetch (text only) the latest Wayback capture (within a date range) of every URL on a domain.

Usage: python scripts/wayback.py DOMAIN [FROM=2015] [TO=2016]
Resumable: URLs already in logs/wayback_<domain>.csv are skipped.
"""
import csv
import sys

from common import LOGS, append_row, fail, get, session
from textstore import TEXT, append_jsonl, extract_main, page_title

HEADER = ["domain", "original", "timestamp", "mimetype", "wayback_url", "local_path", "sha256", "bytes"]


def main(domain, frm="2015", to="2016"):
    s = session()
    log = LOGS / f"wayback_{domain}.csv"
    done = set()
    if log.exists():
        done = {r["original"] for r in csv.DictReader(open(log, encoding="utf-8"))}

    cdx = (f"https://web.archive.org/cdx/search/cdx?url={domain}/*&from={frm}&to={to}"
           "&output=json&fl=urlkey,timestamp,original,mimetype,statuscode&filter=statuscode:200&filter=mimetype:text/html")
    rows = get(s, cdx, delay=2).json()[1:]
    latest = {}
    for urlkey, ts, orig, mime, _ in rows:
        if urlkey not in latest or ts > latest[urlkey][0]:
            latest[urlkey] = (ts, orig, mime)
    todo = [v for v in latest.values() if v[1] not in done]
    print(f"{domain}: {len(latest)} unique URLs, {len(todo)} to fetch", flush=True)

    for i, (ts, orig, mime) in enumerate(sorted(todo)):
        wb = f"https://web.archive.org/web/{ts}id_/{orig}"
        try:
            r = get(s, wb)
            if r.status_code != 200:
                fail(wb, f"HTTP {r.status_code}", f"wayback:{domain}")
                continue
            append_jsonl(TEXT / "wayback" / f"{domain}.jsonl", {
                "url": orig, "timestamp": ts, "wayback_url": wb,
                "title": page_title(r.content), "text": extract_main(r.content, orig)})
            append_row(log, HEADER, [domain, orig, ts, mime, wb, f"archive/text/wayback/{domain}.jsonl", "", len(r.content)])
        except Exception as e:  # keep going; failure is logged
            fail(wb, e, f"wayback:{domain}")
        if i % 200 == 0:
            print(f"{domain}: {i}/{len(todo)}", flush=True)
    print(f"{domain}: finished", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
