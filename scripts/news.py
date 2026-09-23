"""Fetch individual press / web pages listed in sources.csv (non-Wayback, non-social) and save raw HTML.

Also records login-only platforms in failed.csv so every source has a disposition.
"""
import csv
from urllib.parse import unquote, urlsplit

from common import ARCHIVE, LOGS, ROOT, append_row, fail, get, safe_name, session, sha256

LOGIN_ONLY = ("facebook.com", "x.com", "twitter.com", "instagram.com", "threads.com")
HANDLED_ELSEWHERE = ("web.archive.org", "youtube.com", "t.me", "mawteni48.com/archives/author")
HEADER = ["person", "outlet", "url", "local_path", "sha256", "bytes", "http_status"]


def main():
    s = session()
    log = LOGS / "news.csv"
    done = {r["url"] for r in csv.DictReader(open(log, encoding="utf-8"))} if log.exists() else set()
    for r in csv.DictReader(open(ROOT / "sources.csv", encoding="utf-8")):
        url = r["url"].strip()
        if not url or url in done or any(h in url for h in HANDLED_ELSEWHERE):
            continue
        host = urlsplit(url).netloc.lower().removeprefix("www.")
        if any(host.endswith(h) for h in LOGIN_ONLY):
            fail(url, "login required for timeline listing; not collected (no-login rule)", "social")
            continue
        if r["platform"] not in ("Web", "Linktree"):
            continue
        name = safe_name(unquote(urlsplit(url).path).strip("/").replace("/", "_"))[:120]
        dest = ARCHIVE / "_raw" / "news" / host / f"{name}.html"
        try:
            resp = get(s, url, delay=2)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(resp.content)
            append_row(log, HEADER, [r["person"], r["outlet"], url, str(dest.relative_to(ROOT)),
                                     sha256(dest), len(resp.content), resp.status_code])
            if resp.status_code != 200:
                fail(url, f"HTTP {resp.status_code} (saved body anyway)", "news")
        except Exception as e:
            fail(url, e, "news")


if __name__ == "__main__":
    main()
