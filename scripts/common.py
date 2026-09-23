"""Shared helpers: polite HTTP session, provenance logging, failure logging."""
import csv
import hashlib
import os
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
ARCHIVE = ROOT / "archive"
LOGS = ROOT / "logs"
FAILED = ROOT / "failed.csv"
UA = "Mozilla/5.0 (academic research archiver; contact: repo owner)"


def session():
    s = requests.Session()
    s.headers["User-Agent"] = UA
    return s


def get(s, url, delay=1.5, tries=5, **kw):
    """GET with fixed delay and exponential backoff on 429/5xx/network errors."""
    for attempt in range(tries):
        time.sleep(delay)
        try:
            r = s.get(url, timeout=90, **kw)
            if r.status_code in (429, 502, 503, 504):
                raise requests.HTTPError(f"HTTP {r.status_code}")
            return r
        except (requests.RequestException, requests.HTTPError) as e:
            err = e
            time.sleep(min(300, 10 * 2 ** attempt))
    raise RuntimeError(f"gave up after {tries} tries: {err}")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def append_row(path, header, row):
    path = Path(path)
    new = not path.exists()
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(header)
        w.writerow(row)


def fail(url, reason, stream):
    append_row(FAILED, ["url", "reason", "stream", "time"],
               [url, str(reason)[:300], stream, time.strftime("%Y-%m-%dT%H:%M:%S")])


def safe_name(s, maxlen=150):
    keep = "".join(c if c.isalnum() or c in "-_." else "_" for c in s)
    return keep[:maxlen] or "index"


os.makedirs(LOGS, exist_ok=True)
