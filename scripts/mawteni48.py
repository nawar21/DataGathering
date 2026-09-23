"""Download all Mawteni48 posts (text + metadata) through the public WordPress REST API.

Saves one JSON file per API page under archive/_raw/mawteni48/. Resumable.
"""
import json
import sys

from common import ARCHIVE, fail, get, session

BASE = "https://www.mawteni48.com/wp-json/wp/v2/posts"
OUT = ARCHIVE / "_raw" / "mawteni48" / "posts"


def main():
    s = session()
    OUT.mkdir(parents=True, exist_ok=True)
    # oldest first so page numbers stay stable as new posts are published
    params = "per_page=100&orderby=date&order=asc&_embed=author,wp:term"
    first = get(s, f"{BASE}?{params}&page=1", delay=2)
    pages = int(first.headers.get("X-WP-TotalPages", 1))
    print(f"mawteni48: {first.headers.get('X-WP-Total')} posts, {pages} pages", flush=True)
    for p in range(1, pages + 1):
        dest = OUT / f"page_{p:05d}.json"
        if dest.exists():
            continue
        url = f"{BASE}?{params}&page={p}"
        try:
            r = first if p == 1 else get(s, url, delay=2)
            if r.status_code != 200:
                fail(url, f"HTTP {r.status_code}", "mawteni48")
                continue
            data = r.json()
            dest.write_text(json.dumps({"source_url": url, "posts": data}, ensure_ascii=False), encoding="utf-8")
        except Exception as e:
            fail(url, e, "mawteni48")
        if p % 50 == 0:
            print(f"mawteni48: page {p}/{pages}", flush=True)
    print("mawteni48: finished", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
