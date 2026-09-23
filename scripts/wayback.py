"""Download the latest Wayback capture (within a date range) of every URL on a domain.

Usage: python scripts/wayback.py DOMAIN [FROM=2015] [TO=2016]
Resumable: URLs already in logs/wayback_<domain>.csv are skipped.
"""
import csv
import sys
from urllib.parse import urlsplit

from common import ARCHIVE, LOGS, append_row, fail, get, safe_name, session, sha256

HEADER = ["domain", "original", "timestamp", "mimetype", "wayback_url", "local_path", "sha256", "bytes"]
MAX_BYTES = 200 * 1024 * 1024


def main(domain, frm="2015", to="2016"):
    s = session()
    log = LOGS / f"wayback_{domain}.csv"
    done = set()
    if log.exists():
        done = {r["original"] for r in csv.DictReader(open(log, encoding="utf-8"))}

    cdx = (f"https://web.archive.org/cdx/search/cdx?url={domain}/*&from={frm}&to={to}"
           "&output=json&fl=urlkey,timestamp,original,mimetype,statuscode&filter=statuscode:200")
    rows = get(s, cdx, delay=2).json()[1:]
    latest = {}
    for urlkey, ts, orig, mime, _ in rows:
        if urlkey not in latest or ts > latest[urlkey][0]:
            latest[urlkey] = (ts, orig, mime)
    todo = [v for v in latest.values() if v[1] not in done]
    print(f"{domain}: {len(latest)} unique URLs, {len(todo)} to fetch", flush=True)

    for i, (ts, orig, mime) in enumerate(sorted(todo)):
        wb = f"https://web.archive.org/web/{ts}id_/{orig}"
        parts = urlsplit(orig)
        name = safe_name((parts.path.strip("/") or "index") + ("_" + parts.query if parts.query else ""))
        dest = ARCHIVE / "_raw" / "wayback" / domain / ts[:4] / f"{ts}_{name}"
        try:
            r = get(s, wb, stream=True)
            if r.status_code != 200:
                fail(wb, f"HTTP {r.status_code}", f"wayback:{domain}")
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            n = 0
            with open(dest, "wb") as f:
                for chunk in r.iter_content(1 << 16):
                    n += len(chunk)
                    if n > MAX_BYTES:
                        break
                    f.write(chunk)
            if n > MAX_BYTES:
                dest.unlink()
                fail(wb, "exceeds 200MB cap", f"wayback:{domain}")
                continue
            append_row(log, HEADER, [domain, orig, ts, mime, wb, str(dest.relative_to(ARCHIVE.parent)), sha256(dest), n])
        except Exception as e:  # keep going; failure is logged
            fail(wb, e, f"wayback:{domain}")
        if i % 200 == 0:
            print(f"{domain}: {i}/{len(todo)}", flush=True)
    print(f"{domain}: finished", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
