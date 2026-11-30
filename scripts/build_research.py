"""Build the public-speech register from the discovery outputs.

Inputs:  research/youtube_candidates.json (find_youtube.py), research/leads_manual.csv (hand-logged leads),
         corpus/index.csv (already-collected interviews), archive/text/whisper_vast/*.json (GPU transcripts).
Outputs: research/media_sources.csv  one row per upload / page / article (source_id)
         research/appearances.csv    one row per broadcast or interview (appearance_id); reposts share one id
         research/coverage.csv       person x year x format x outlet counts, including empty searched cells
         research/transcripts/*.md   readable Whisper transcripts with timestamps linking to the upload
"""
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from build_corpus import norm  # noqa: E402
from subjects import own_item  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
R = ROOT / "research"
WHISPER = ROOT / "archive" / "text" / "whisper_vast"
SLUG = {"Raed Salah": "raed-salah", "Kamal Khatib": "kamal-khatib"}
INIT = {"raed-salah": "S", "kamal-khatib": "K"}

# Not the study's subjects (same names) — excluded after checking titles/channels.
EXCLUDE_CHANNEL = {"kamal Al-khatib"}  # Los Angeles TV host, unrelated
EXCLUDE_TITLE = re.compile(norm(r"الكابتن|نجم صلاح الدين|لاعب|كر[ةه] القدم|منتخب"))
# Title cues that the video is ABOUT the subject (others speaking), not the subject speaking.
ABOUT = re.compile(norm(r"تضامن|وقف[ةه]|والد[ةه]|عائل[ةه]|زوجت|المحامي|محامي|زبارق|خمايسي|حمل[ةه]|يوقد الشعل[ةه]|"
                        r"استقبال حافل|ממש|ברקו|يتحدثان عن|اعتقال الشيخ|مع عائل|من امام سجن|ادمن|صفح[ةه] كلنا"))
INTERVIEW = re.compile(norm(r"مقابل[ةه]|لقاء|حوار|ضيف|بودكاست|برنامج|بلا حدود|الجانب الاخر|مداخل[ةه]|يتحدث|"
                            r"في حديث|يكشف|مباشر مع|interview|ריאיון|ראיון|podcast|اذاع[ةه]|راديو|شهادتي|مع الشيخ|"
                            r"مع فضيل[ةه]|يستضيف|استضاف|بوضوح|مراجعات|لكل زمان ومكان"))
LECTURE = re.compile(norm(r"محاضر[ةه]|درس|شرح|لقاء الفجر|ندو[ةه]|كلم[ةه]|مهرجان|موعظ|تزكي[ةه] الانفس|منتدى|اللقاء الشبابي"))
SERMON = re.compile(norm(r"خطب[ةه]|خطبه|صلا[ةه] الجمع"))
RADIO = re.compile(norm(r"اذاع[ةه]|راديو|radio|fm\b|רדיו"), re.I)
PROGRAM = re.compile(norm(r"بلا حدود|الجانب الاخر|المسائي[ةه]|ايام الله|لقاء الفجر|مراجعات|هذه شهادتي|حوار لندن|بوضوح|لكل زمان ومكان"))
# Custody windows: an upload inside one cannot be a live appearance; the airdate must be earlier.
CUSTODY = {"raed-salah": [("2016-05-08", "2017-01-17"), ("2017-08-15", "2018-07-01"), ("2020-08-16", "2021-12-13")],
           "kamal-khatib": [("2021-05-14", "2021-06-20")]}


def period(d):
    if not d:
        return "undated"
    if d < "2015-11-17":
        return "P0 pre-ban"
    return "P1 2015-11-17 to 2021" if d < "2022" else "P2 2022 onward"


def ymd(s):
    s = s or ""
    return f"{s[:4]}-{s[4:6]}-{s[6:8]}" if re.fullmatch(r"\d{8}", s) else s


def classify(title):
    t = norm(title or "").lower()
    if ABOUT.search(t):
        return "about subject (others speak)"
    if SERMON.search(t):
        return "sermon"
    if RADIO.search(t) and INTERVIEW.search(t):
        return "radio interview"
    if LECTURE.search(t):
        return "lecture / speech"
    if INTERVIEW.search(t):
        return "TV / video interview"
    return "other video"


def days(a, b):
    from datetime import date
    try:
        pa, pb = [date(int(x[:4]), int(x[5:7] or 1), int(x[8:10] or 1)) for x in (a, b)]
        return abs((pa - pb).days)
    except (ValueError, IndexError):
        return 9999


# ---- media sources ---------------------------------------------------------------------------
cands = json.load(open(R / "youtube_candidates.json", encoding="utf-8"))
index = list(csv.DictReader(open(ROOT / "corpus" / "index.csv", encoding="utf-8")))
whisper = {p.stem: json.load(open(p, encoding="utf-8")) for p in WHISPER.glob("*.json")}
sources = []

for v in cands.values():
    if not v.get("upload_date") or v.get("error"):
        continue  # only candidates whose details were fetched (the interview-like subset)
    if v.get("channel") in EXCLUDE_CHANNEL or EXCLUDE_TITLE.search(norm(v["title"] or "")):
        continue
    who = v["who"]
    fmt = classify(f'{v["title"]} {v.get("channel") or ""}')
    for p in who if len(who) == 1 else [w for w in who if INIT[w] and re.search(norm({"raed-salah": "رائد صلاح", "kamal-khatib": "كمال"}[w]), norm(v["title"]))] or who:
        sources.append({"source_id": f"YT:{v['id']}", "person": p, "date": ymd(v["upload_date"]), "date_basis": "upload date",
                        "format": fmt, "outlet": v.get("channel") or "", "title": v["title"], "url": f"https://www.youtube.com/watch?v={v['id']}",
                        "kind": "YouTube upload", "duration_min": round((v.get("duration") or 0) / 60),
                        "captions": "uploader" if v.get("manual_ar") else "auto" if v.get("auto_ar") else "none",
                        "transcript": "whisper (GPU)" if v["id"] in whisper else "", "corpus_file": "", "found_by": "; ".join(v["queries"][:3]),
                        "thumb": f"https://i.ytimg.com/vi/{v['id']}/mqdefault.jpg"})

for r in index:  # interviews already in the corpus (collected channels)
    who, venue, typ = own_item(r)
    if not who or typ != "interview":
        continue
    m = re.search(r"[?&]v=([\w-]{11})", r["url"] or "")
    sid = f"YT:{m.group(1)}" if m else f"CORPUS:{r['file']}"
    if any(s["source_id"] == sid for s in sources):
        continue
    sources.append({"source_id": sid, "person": SLUG[who], "date": r["date"], "date_basis": "upload date" if m else "page date",
                    "format": classify(r["title"]) if m else "published interview text", "outlet": r["source"].split(": ", 1)[-1],
                    "title": r["title"], "url": r["url"], "kind": "YouTube upload" if m else "archived web page",
                    "duration_min": r["duration_min"] or "", "captions": "none" if "none" in r["text_origin"] else "auto",
                    "transcript": "YouTube captions" if "caption" in r["text_origin"].lower() else "", "corpus_file": r["file"],
                    "found_by": "already in corpus", "thumb": f"https://i.ytimg.com/vi/{m.group(1)}/mqdefault.jpg" if m else ""})

jobs = json.load(open(R / "whisper_jobs.json", encoding="utf-8")) if (R / "whisper_jobs.json").exists() else []
PILOT = {j["id"] for j in jobs if j.get("pilot")}
by_url = {re.search(r"[?&]v=([\w-]{11})", r["url"] or "").group(1): r for r in index if re.search(r"[?&]v=([\w-]{11})", r["url"] or "")}
for j in jobs:  # transcription jobs taken from the corpus (pilot sermons) need a register row too
    sid = f"YT:{j['id']}"
    if any(s["source_id"] == sid for s in sources) or j["id"] not in by_url:
        continue
    r = by_url[j["id"]]
    who, _, typ = own_item(r)
    sources.append({"source_id": sid, "person": SLUG.get(who, ""), "date": r["date"], "date_basis": "upload date",
                    "format": classify(r["title"]), "outlet": r["source"].split(": ", 1)[-1], "title": r["title"], "url": r["url"],
                    "kind": "YouTube upload", "duration_min": r["duration_min"] or "",
                    "captions": "none" if "none" in r["text_origin"] else "auto", "transcript": "whisper (GPU)" if j["id"] in whisper else "",
                    "corpus_file": r["file"], "found_by": "already in corpus (pilot comparison)", "thumb": f"https://i.ytimg.com/vi/{j['id']}/mqdefault.jpg"})

FMT_MANUAL = {"TV interview": "TV / video interview", "radio interview": "radio interview", "print interview": "print interview",
              "relayed statement": "relayed via third party", "radio interview (about Salah)": "about subject (others speak)"}
for r in csv.DictReader(open(R / "leads_manual.csv", encoding="utf-8")):
    m = re.search(r"[?&]v=([\w-]{11})", r["url"])
    sid = f"YT:{m.group(1)}" if m else "WEB:" + re.sub(r"^https?://(www\.)?", "", r["url"])[:90]
    if any(s["source_id"] == sid and s["person"] == r["person"] for s in sources):
        continue
    sources.append({"source_id": sid, "person": r["person"], "date": r["date"], "date_basis": r["date_basis"],
                    "format": FMT_MANUAL.get(r["format"], r["format"]), "outlet": r["outlet"],
                    "title": (r["program"] + " · " if r["program"] else "") + r["notes"], "url": r["url"], "kind": r["source_kind"],
                    "duration_min": "", "captions": "", "transcript": "", "corpus_file": "", "found_by": r["found_by"],
                    "thumb": f"https://i.ytimg.com/vi/{m.group(1)}/mqdefault.jpg" if m else "", "program": r["program"], "host": r["host"]})

# ---- group sources into appearances --------------------------------------------------------------
def prog(s):
    m = PROGRAM.search(norm(s["title"] + " " + s.get("program", "")))
    return m.group(0) if m else ""


sources.sort(key=lambda s: (s["person"], s["date"]))
apps = []
for s in sources:
    match = None
    for a in apps:
        if a["person"] != s["person"] or days(a["date"], s["date"]) > 3:
            continue
        o = a["sources"][0]
        both_video = s["duration_min"] and o["duration_min"]
        same_len = both_video and abs(float(s["duration_min"]) - float(o["duration_min"])) <= max(1, 0.04 * float(o["duration_min"]))
        same_prog = prog(s) and prog(s) == prog(o)
        if (same_len and s["format"] == o["format"]) or same_prog:
            match = a
            break
    if match:
        match["sources"].append(s)
    else:
        apps.append({"person": s["person"], "date": s["date"], "sources": [s]})

n_per_day = Counter()
app_rows = []
for a in sorted(apps, key=lambda a: (a["date"], a["person"])):
    ss = a["sources"]
    best = sorted(ss, key=lambda s: (s["date_basis"] == "upload date", s["date"]))[0]  # prefer broadcaster/article dates
    d = best["date"]
    n_per_day[(a["person"], d)] += 1
    aid = f"{INIT[a['person']]}{d.replace('-', '')}-{n_per_day[(a['person'], d)]}"
    fmts = Counter(s["format"] for s in ss)
    fmt = fmts.most_common(1)[0][0]
    custody = (any(lo < d < hi for lo, hi in CUSTODY[a["person"]]) and best["date_basis"] == "upload date"
               and fmt not in ("about subject (others speak)", "relayed via third party"))
    playable = [s for s in ss if s["kind"].startswith("YouTube")]
    trans = next((s["source_id"][3:] for s in ss if s["source_id"][3:] in whisper), "")
    evidence = ("playable recording" if playable else "published quotation" if "quotation" in best["kind"] or "page" in best["kind"]
                else "third-party clip" if "MEMRI" in best["kind"] else "metadata only")
    if fmt in ("about subject (others speak)", "relayed via third party"):
        evidence += "; zero subject turns"
    for s in ss:
        s["appearance_id"] = aid
    old = [y for y in re.findall(r"(?<!\d)(19[89]\d|20[0-2]\d)(?!\d)", best["title"]) if best["date_basis"] == "upload date" and y < d[:4]]
    app_rows.append({
        "appearance_id": aid, "person": a["person"], "date": d, "date_basis": best["date_basis"],
        "date_flag": "; ".join(x for x in (
            "upload falls in custody: original airdate earlier, unknown" if custody else "",
            f"title names {min(old)}: likely an older broadcast re-uploaded" if old else "") if x),
        "period": period(d), "format": fmt, "outlet": best["outlet"], "program": best.get("program") or prog(best),
        "host": best.get("host", ""), "title": best["title"], "evidence": evidence,
        "n_sources": len(ss), "playable_uploads": len(playable),
        "minutes": max([float(s["duration_min"] or 0) for s in ss] + [0]),
        "transcript": "whisper (GPU)" if trans else next((s["transcript"] for s in ss if s["transcript"]), ""),
        "whisper_id": trans, "canonical_url": best["url"], "mirror_urls": " ".join(s["url"] for s in ss if s is not best),
        "thumb": next((s["thumb"] for s in ss if s["thumb"]), ""), "found_by": best["found_by"],
        "pilot": "yes" if any(s["source_id"][3:] in PILOT for s in ss) else ""})


def write(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


SRC_FIELDS = ["source_id", "appearance_id", "person", "date", "date_basis", "format", "kind", "outlet", "title", "url",
              "duration_min", "captions", "transcript", "corpus_file", "found_by"]
write(R / "media_sources.csv", [{k: s.get(k, "") for k in SRC_FIELDS} for s in sources])
write(R / "appearances.csv", app_rows)

# ---- coverage sheet -----------------------------------------------------------------------------
GROUP = {"TV / video interview": "interview", "radio interview": "interview", "print interview": "interview",
         "published interview text": "interview", "sermon": "sermon", "lecture / speech": "speech / lecture"}
cov = defaultdict(lambda: Counter())
for a in app_rows:
    g = GROUP.get(a["format"])
    if not g or not a["date"][:4].isdigit():
        continue
    k = (a["person"], a["date"][:4], g, a["outlet"])
    cov[k]["appearances"] += 1
    cov[k]["candidates"] += int(a["n_sources"])
    cov[k]["playable"] += 1 if a["playable_uploads"] else 0
    cov[k]["minutes_transcribed"] += a["minutes"] if a["transcript"] else 0
rows = []
for person in SLUG.values():
    for y in range(2014, 2027):
        for g in ("interview", "sermon", "speech / lecture"):
            ks = [k for k in cov if k[:3] == (person, str(y), g)]
            for k in ks:
                c = cov[k]
                rows.append({"person": person, "year": y, "format": g, "outlet": k[3], "candidates": c["candidates"],
                             "distinct_appearances": c["appearances"], "with_playable_audio": c["playable"],
                             "minutes_machine_transcribed": round(c["minutes_transcribed"]), "minutes_human_verified": 0,
                             "status": "found" + ("" if c["playable"] else " but unavailable")})
            if not ks:
                rows.append({"person": person, "year": y, "format": g, "outlet": "", "candidates": 0, "distinct_appearances": 0,
                             "with_playable_audio": 0, "minutes_machine_transcribed": 0, "minutes_human_verified": 0,
                             "status": "searched, no hit" if g == "interview" else "not searched in this pass (see corpus own-words)"})
write(R / "coverage.csv", rows)

# ---- readable transcripts -------------------------------------------------------------------------
TD = R / "transcripts"
TD.mkdir(exist_ok=True)
by_vid = {a["whisper_id"]: a for a in app_rows if a["whisper_id"]}
for vid, t in whisper.items():
    a = by_vid.get(vid, {})
    lines = [f"# {a.get('title', vid)}", "", "| Field | Value |", "|---|---|",
             f"| Appearance | {a.get('appearance_id', '')} |", f"| Speaker (subject) | {a.get('person', '')} |",
             f"| Date | {a.get('date', '')} ({a.get('date_basis', '')}) |", f"| Outlet | {a.get('outlet', '')} |",
             f"| Source | [{t['url']}]({t['url']}) |", f"| Transcript origin | ASR draft: {t['engine']} · run on a rented GPU · unreviewed |",
             f"| Audio length | {t['duration'] / 60:.0f} min |", "", "Speaker turns are **not** marked in this raw ASR text; see `research/annotations/` for the pilot.", "", "---", ""]
    for s in t["segments"]:
        m, sec = divmod(int(s["start"]), 60)
        h, m = divmod(m, 60)
        lines.append(f"**[{h:d}:{m:02d}:{sec:02d}]({t['url']}&t={int(s['start'])}s)** {s['text']}  ")
    (TD / f"{vid}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

print(f"sources={len(sources)} appearances={len(app_rows)} coverage_rows={len(rows)} transcripts={len(whisper)}")
print(Counter((a["person"], a["period"], GROUP.get(a["format"], a["format"])) for a in app_rows).most_common())
