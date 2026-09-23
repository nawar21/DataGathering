"""Fetch individual press / web pages listed in sources.csv (non-Wayback, non-social); keep text only.

Also records login-only platforms in failed.csv so every source has a disposition.
"""
import csv
from urllib.parse import urlsplit

from common import LOGS, ROOT, append_row, fail, get, session
from textstore import TEXT, append_jsonl, extract_main, page_title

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
        try:
            resp = get(s, url, delay=2)
            if resp.status_code == 200:
                append_jsonl(TEXT / "news.jsonl", {"url": url, "archived_from": "live", "wayback_url": None,
                                                   "title": page_title(resp.content), "text": extract_main(resp.content, url)})
            append_row(log, HEADER, [r["person"], r["outlet"], url, "archive/text/news.jsonl", "", len(resp.content), resp.status_code])
            if resp.status_code != 200:
                fail(url, f"HTTP {resp.status_code}", "news")
        except Exception as e:
            fail(url, e, "news")


if __name__ == "__main__":
    main()
