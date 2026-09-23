"""Eschatology (end-times) detection over texts authored or delivered by the primary subjects.

Subject-authored subset:
  Kamal Khatib: Mawteni48 articles by him, his YouTube sermons (KamalKhateb), his Telegram channel
  Raed Salah:   Mawteni48 articles by him, videos whose title names him (sermons/speeches)
Outputs analysis/esch_hits.csv (one row per hit, with a short context window) and
analysis/esch_summary.json (counts per person x period / year / venue / category / term).
Passages invoking violence-related hadith are flagged for human review and not excerpted.
"""
import csv
import json
import re
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path

from build_corpus import DB, norm

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "analysis"

LEX = {  # category: [regex on normalized text]
    "general signs": [r"اخر الزمان", r"علامات الساعه", r"اشراط الساعه", r"قيام الساعه", r"قبل قيام الساعه", r"بين يدي الساعه",
                      r"يوم القيامه", r"الفتن", r"الملاحم", r"الملحمه الكبري", r"نهايه العالم", r"لا تقوم الساعه"],
    "named figure": [r"الدجال", r"المهدي", r"نزول عيسي", r"عيسي (بن مريم )?عليه السلام", r"ياجوج وماجوج", r"السفياني"],
    "caliphate return": [r"علي منهاج النبوه", r"الخلافه الراشده", r"خلافه راشده", r"الخلافه الاسلاميه", r"عوده الخلافه"],
    "end of occupation": [r"وعد الاخره", r"العلو الكبير", r"علوا كبيرا", r"زوال (اسرائيل|الاحتلال|المشروع الصهيوني|دوله الاحتلال|هذه الدوله)",
                          r"نهايه (الاحتلال|اسرائيل|المشروع الصهيوني)", r"النصر الموعود", r"التمكين", r"وعد الله"],
    "holy land": [r"اكناف بيت المقدس", r"الطائفه المنصوره", r"الارض المباركه", r"الارض المقدسه", r"لا تزال طائفه"],
    "temple scenario": [r"الهيكل", r"البقرات? الحمراء", r"هدم (المسجد )?الاقصي", r"القربان"],
}
# the "holy land" and "temple scenario" categories are context markers; they count toward eschatology only
# when a core-category term appears in the same item (see core flag below)
CORE = {"general signs", "named figure", "caliphate return", "end of occupation"}
VIOLENCE = [r"الغرقد", r"يقاتل المسلمون اليهود", r"يا مسلم يا عبد الله", r"خلفي يهودي"]
RX = [(cat, t, re.compile(norm(t))) for cat, ts in LEX.items() for t in ts]
VRX = [re.compile(norm(v)) for v in VIOLENCE]


def period(d):
    d = (d or "")[:10]
    if not d:
        return "?"
    if d < "2015-11-17": return "P0 pre-ban"
    if d < "2017-08-15": return "P1 ban to Salah arrest"
    if d < "2021-05-10": return "P2 trial/imprisonment"
    if d < "2023-10-07": return "P3 May 2021 on"
    if d < "2025-01-01": return "P4 Oct 2023 on"
    return "P5 2025-26"


def subject(row):
    f, author, title = row["file"], row["author"] or "", norm(row["title"] or "")
    if f.startswith("mawteni48/"):
        if "كمال خطيب" in author or "كمال الخطيب" in author: return "Kamal Khatib", "article"
        if "رائد صلاح" in author: return "Raed Salah", "article"
    if f.startswith("youtube/KamalKhateb/"): return "Kamal Khatib", "sermon/video"
    if f.startswith("telegram/kamalkhatib/"): return "Kamal Khatib", "telegram"
    if f.startswith(("youtube/", "wayback/")):
        if re.search("رائد صلاح", title): return "Raed Salah", "sermon/video" if f.startswith("youtube/") else "pre-ban web"
        if re.search("كمال (ال)?خطيب", title): return "Kamal Khatib", "sermon/video" if f.startswith("youtube/") else "pre-ban web"
    return None, None


def body_of(path):
    t = (ROOT / "corpus" / path).read_text(encoding="utf-8")
    return t.split("\n---\n", 1)[1] if "\n---\n" in t else t


def main():
    OUT.mkdir(exist_ok=True)
    rows = list(csv.DictReader(open(ROOT / "corpus" / "index.csv", encoding="utf-8")))
    hits_out = []
    items = defaultdict(lambda: {"items": 0, "words": 0, "items_core": 0, "core_hits": 0, "cats": Counter(), "terms": Counter(), "violence_items": 0})
    for r in rows:
        who, venue = subject(r)
        if not who:
            continue
        raw = body_of(r["file"])
        txt = norm(re.sub(r"\*\*\[\d\d:\d\d:\d\d\]\([^)]*\)\*\*", " ", raw))  # drop transcript timestamps
        per = period(r["date"])
        found = [(cat, t, m) for cat, t, rx in RX for m in rx.finditer(txt)]
        core = [x for x in found if x[0] in CORE]
        viol = any(v.search(txt) for v in VRX)
        for key in [(who, per, venue), (who, per, "ALL"), (who, (r["date"] or "")[:4], "YEAR")]:
            s = items[key]
            s["items"] += 1
            s["words"] += len(txt.split())
            if core:
                s["items_core"] += 1
                s["core_hits"] += len(core)
            for cat, t, _ in found:
                s["cats"][cat] += 1
                s["terms"][t] += 1
            s["violence_items"] += viol
        for cat, t, m in found:
            if cat not in CORE:
                continue
            a, b = max(0, m.start() - 220), min(len(txt), m.end() + 220)
            hits_out.append({"person": who, "venue": venue, "period": per, "date": r["date"], "category": cat, "term": t,
                             "title": r["title"], "file": r["file"], "url": r["url"],
                             "violence_flag": "REVIEW" if viol else "",
                             "context": "" if viol else " ".join(txt[a:b].split())})
    with open(OUT / "esch_hits.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(hits_out[0]))
        w.writeheader()
        w.writerows(hits_out)
    summ = {" | ".join(k): {**v, "cats": dict(v["cats"]), "terms": dict(v["terms"].most_common(25)),
                             "per10k": round(10000 * v["core_hits"] / v["words"], 2) if v["words"] else 0,
                             "share_items_core": round(v["items_core"] / v["items"], 3) if v["items"] else 0}
            for k, v in sorted(items.items())}
    (OUT / "esch_summary.json").write_text(json.dumps(summ, ensure_ascii=False, indent=1), encoding="utf-8")
    for k, v in summ.items():
        if k.endswith("| ALL") or k.endswith("| YEAR"):
            print(f"{k:55s} items={v['items']:4d} words={v['words']:8d} esch_items={v['items_core']:4d} ({v['share_items_core']:.0%}) per10k={v['per10k']:5.2f} viol={v['violence_items']}")
    print("hits:", len(hits_out))


if __name__ == "__main__":
    main()
