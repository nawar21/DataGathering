"""Discovery pass on YouTube search for broadcast appearances of the primary subjects.

Pass 1 (search): runs every query in QUERIES through yt-dlp's YouTube search, keeps results whose title or channel
names Salah or Khatib, and logs every query (hits and misses) to research/search_log.csv.
Pass 2 (details): fetches upload date, description and caption availability for each new candidate.
Output: research/youtube_candidates.json (one record per video ID). Nothing is downloaded but metadata.

Usage: python scripts/find_youtube.py [--details]
"""
import csv
import json
import re
import subprocess
import sys
import time
from pathlib import Path

from build_corpus import norm

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "research" / "youtube_candidates.json"
LOG = ROOT / "research" / "search_log.csv"
INDEX = ROOT / "corpus" / "index.csv"
N = 60  # results per query

NAMES = {"raed-salah": re.compile(norm(r"رائد صلاح|ראאד סלאח|raed salah|ra'?ed salah|ra'?id salah")),
         "kamal-khatib": re.compile(norm(r"كمال (ال)?خطيب|כמאל ח'?טיב|kamal (al-?)?khat[ei]e?b"))}
S, K = "\"رائد صلاح\"", "\"كمال الخطيب\""
K2 = "\"كمال خطيب\""
TERMS = ["مقابلة", "لقاء", "حوار", "حوار خاص", "مقابلة كاملة", "لقاء خاص", "ضيف", "إذاعة", "راديو", "مداخلة هاتفية",
         "بودكاست", "برنامج", "يتحدث", "في حديث", "هذه شهادتي", "لقاء مباشر", "قناة الجزيرة", "التلفزيون العربي",
         "قناة الحوار", "TRT عربي", "الشمس", "مكان", "هلا", "قناة مساواة", "الميادين", "فلسطين اليوم", "القدس اليوم",
         "الأقصى", "الانتخابات", "الكنيست", "الحظر", "المحكمة", "السجن", "الإفراج", "العنف والجريمة", "المشتركة",
         "القائمة الموحدة", "التطبيع", "باب الأسباط", "هبة الكرامة"]
QUERIES = [f"{who} {t}" for who in (S, K, K2) for t in TERMS]
QUERIES += [f"{S} {y}" for y in range(2016, 2022)] + [f"{K} {y}" for y in range(2016, 2022)]
QUERIES += [f"{who} مقابلة {y}" for who in (S, K) for y in range(2016, 2022)]
QUERIES += [f"{K} لقاء مباشر {y}" for y in range(2016, 2022)]
QUERIES += ['"ראאד סלאח" ריאיון', '"ראאד סלאח" ראיון', '"ראאד סלאח" רדיו', '"כמאל ח\'טיב" ראיון', '"כמאל חטיב" רדיו',
            '"Raed Salah" interview', '"Raed Salah" radio interview', '"Ra\'id Salah" interview', '"Kamal Khatib" interview',
            '"Kamal Khateb" interview', '"Sheikh Raed Salah" speech', '"Kamal al-Khatib" interview']


def run(args):
    r = subprocess.run(["yt-dlp", *args, "--no-warnings"], capture_output=True, text=True, timeout=180)
    return json.loads(r.stdout) if r.stdout.strip() else None


def known_ids():
    ids = set()
    for r in csv.DictReader(open(INDEX, encoding="utf-8")):
        m = re.search(r"[?&]v=([\w-]{11})", r["url"] or "")
        if m:
            ids.add(m.group(1))
    return ids


def who_of(text):
    t = norm(text or "").lower()
    return [k for k, rx in NAMES.items() if rx.search(t)]


def search():
    cands = json.load(open(OUT, encoding="utf-8")) if OUT.exists() else {}
    done = set()
    if LOG.exists():
        done = {r["query"] for r in csv.DictReader(open(LOG, encoding="utf-8")) if r["catalog"] == "YouTube search (yt-dlp)"}
    have = known_ids()
    new_log = not LOG.exists()
    with open(LOG, "a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        if new_log:
            w.writerow(["search_date", "catalog", "query", "person_filter", "date_window", "checked", "hits", "new_unique", "notes"])
        for q in QUERIES:
            if q in done:
                continue
            d = run([f"ytsearch{N}:{q}", "--flat-playlist", "-J"]) or {"entries": []}
            hits = new = 0
            for e in d.get("entries") or []:
                who = who_of(f"{e.get('title')} {e.get('channel')}")
                if not who:
                    continue
                hits += 1
                rec = cands.setdefault(e["id"], {"id": e["id"], "title": e.get("title"), "channel": e.get("channel"),
                                                 "duration": e.get("duration"), "views": e.get("view_count"),
                                                 "who": who, "in_corpus": e["id"] in have, "queries": []})
                if len(rec["queries"]) == 0 and not rec["in_corpus"]:
                    new += 1
                rec["queries"].append(q)
            w.writerow([time.strftime("%Y-%m-%d"), "YouTube search (yt-dlp)", q, "title/channel names subject", "any (no date filter)",
                        f"top {N} results", hits, new, "" if hits else "no hit"])
            fh.flush()
            print(f"{hits:3d} hits {new:3d} new  {q}", flush=True)
            json.dump(cands, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
            time.sleep(1)


def details(only=None):
    cands = json.load(open(OUT, encoding="utf-8"))
    for i, (vid, rec) in enumerate(cands.items()):
        if "upload_date" in rec or (only and vid not in only):
            continue
        d = run([f"https://www.youtube.com/watch?v={vid}", "--skip-download", "-J"])
        if not d:
            rec["upload_date"] = None
            rec["error"] = "unavailable"
            continue
        rec.update({"upload_date": d.get("upload_date"), "description": (d.get("description") or "")[:1500],
                    "manual_ar": "ar" in (d.get("subtitles") or {}), "auto_ar": "ar" in (d.get("automatic_captions") or {}),
                    "channel_id": d.get("channel_id"), "thumbnail": d.get("thumbnail"), "duration": d.get("duration")})
        if i % 10 == 0:
            json.dump(cands, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
            print(i, vid, rec["upload_date"], flush=True)
        time.sleep(1)
    json.dump(cands, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=0)


if __name__ == "__main__":
    if "--details" in sys.argv:  # optional: --details ids.json  (limit to a JSON list of video IDs)
        rest = sys.argv[sys.argv.index("--details") + 1:]
        details(set(json.load(open(rest[0]))) if rest else None)
    else:
        search()
