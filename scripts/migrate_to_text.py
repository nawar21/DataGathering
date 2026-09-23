"""One-time conversion of archive/_raw (media + HTML + full JSON) into the text-only store (archive/text)."""
import csv
import glob
import json
import shutil

from bs4 import BeautifulSoup

from textstore import ROOT, TEXT, append_jsonl, extract_main, html_text, page_title, save_youtube, youtube_record

RAW = ROOT / "archive" / "_raw"


def youtube():
    n = 0
    for p in glob.glob(str(RAW / "youtube" / "*" / "*.info.json")):
        info = json.load(open(p, encoding="utf-8"))
        if info.get("_type") == "playlist":
            continue
        vtts = glob.glob(glob.escape(p[: -len(".info.json")]) + ".ar*.vtt")
        save_youtube(youtube_record(info, open(vtts[0], encoding="utf-8").read() if vtts else ""))
        n += 1
    print("youtube", n)


def mawteni48():
    out = TEXT / "mawteni48.jsonl.gz"
    out.unlink(missing_ok=True)
    seen = set()
    for f in sorted(glob.glob(str(RAW / "mawteni48" / "posts" / "*.json"))):
        for p in json.load(open(f, encoding="utf-8"))["posts"]:
            if p["id"] in seen:
                continue
            seen.add(p["id"])
            cats = p.get("category_name") or ""
            append_jsonl(out, {
                "id": p["id"], "date": p["date"], "url": p["link"],
                "title": BeautifulSoup(p["title"]["rendered"], "html.parser").get_text(),
                "author": p.get("author_name") or (p.get("yoast_head_json") or {}).get("author"),
                "categories": ", ".join(map(str, cats)) if isinstance(cats, list) else cats,
                "text": html_text(p["content"]["rendered"]),
            })
    print("mawteni48", len(seen))


def wayback():
    n = 0
    for log in glob.glob(str(ROOT / "logs" / "wayback_*.csv")):
        for r in csv.DictReader(open(log, encoding="utf-8")):
            p = ROOT / r["local_path"]
            if "html" not in (r["mimetype"] or "") or not p.exists():
                continue
            raw = p.read_bytes()
            append_jsonl(TEXT / "wayback" / f"{r['domain']}.jsonl", {
                "url": r["original"], "timestamp": r["timestamp"], "wayback_url": r["wayback_url"],
                "title": page_title(raw), "text": extract_main(raw, r["original"])})
            n += 1
    print("wayback", n)


def news():
    out = TEXT / "news.jsonl"
    out.unlink(missing_ok=True)
    n = 0
    for log, arch in [(ROOT / "logs" / "news.csv", "live"), (ROOT / "logs" / "news_wayback.csv", "wayback")]:
        if not log.exists():
            continue
        for r in csv.DictReader(open(log, encoding="utf-8")):
            if not r["local_path"] or r["http_status"] != "200":
                continue
            raw = (ROOT / r["local_path"]).read_bytes()
            append_jsonl(out, {"url": r["url"], "archived_from": arch,
                               "wayback_url": r["outlet"].removeprefix("wayback:") if arch == "wayback" else None,
                               "title": page_title(raw), "text": extract_main(raw, r["url"])})
            n += 1
    print("news", n)


def telegram():
    (TEXT / "telegram").mkdir(parents=True, exist_ok=True)
    for f in glob.glob(str(RAW / "telegram" / "*.jsonl")):
        shutil.copy(f, TEXT / "telegram")
    print("telegram copied")


if __name__ == "__main__":
    for d in ("wayback",):
        shutil.rmtree(TEXT / d, ignore_errors=True)
    youtube(); mawteni48(); wayback(); news(); telegram()
