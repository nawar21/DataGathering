"""Generate the research website (site/tracker.html) and the own-words index pages in corpus/own-words/.

Run after build_corpus.py and esch_scan.py (see scripts/rebuild.sh).
The page holds counts, titles and links for the two primary subjects' own items; full texts stay in the
private GitHub repo, and every item links to its original source.
"""
import csv
import html
import json
import math
import re
import time
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import quote

from build_corpus import PEOPLE, norm
from subjects import own_item
import site_research

ROOT = Path(__file__).resolve().parent.parent
REPO = "https://github.com/nawar21/DataGathering"
TREE, BLOB = f"{REPO}/tree/main/corpus", f"{REPO}/blob/main/corpus"
YEARS = [str(y) for y in range(2014, 2027)]
PRIMARY = {"Raed Salah": "raed-salah", "Kamal Khatib": "kamal-khatib"}
LOOSE = {"يوم القيامه", "الفتن", "وعد الله", "التمكين", "الخلافه الاسلاميه"}  # mostly non-eschatological here
esc = html.escape


def gh(path, tree=False):
    return f"{TREE if tree else BLOB}/{quote(path)}"


def year_of(d):
    y = (d or "")[:4]
    return y if y in YEARS else "undated"


rows = list(csv.DictReader(open(ROOT / "corpus" / "index.csv", encoding="utf-8")))
total_words = sum(int(r["words"] or 0) for r in rows)

# ---- end-times hits (strict) ----------------------------------------------------------------
hits = list(csv.DictReader(open(ROOT / "analysis" / "esch_hits.csv", encoding="utf-8")))
strict_hits = [h for h in hits if h["term"] not in LOOSE]
esch_files = {h["file"] for h in strict_hits}
summary = json.load(open(ROOT / "analysis" / "esch_summary.json", encoding="utf-8"))

# ---- own words --------------------------------------------------------------------------------
own = []
for r in rows:
    who, venue, typ = own_item(r)
    if not who:
        continue
    off = (r["official"] or "").lower()
    own.append({"date": r["date"] or "", "who": who, "venue": venue, "type": typ, "title": r["title"] or "(untitled)",
                "file": r["file"], "url": r["url"] or "", "arch": r.get("archive_url") or "", "words": int(r["words"] or 0),
                "esch": r["file"] in esch_files,
                "off": "y" if off.startswith("yes") else "n" if off.startswith("no") else "u", "source": r["source"]})
own.sort(key=lambda x: x["date"], reverse=True)

# own-words index pages on GitHub
OWN_DIR = ROOT / "corpus" / "own-words"
by_py = defaultdict(lambda: defaultdict(list))
for o in own:
    by_py[PRIMARY[o["who"]]][year_of(o["date"])].append(o)
readme = ["# Own words", "", "Everything **authored or delivered** by the two primary subjects: articles, sermons, interviews, speeches, Telegram.",
          "Videos from other channels count only when the title names the speaker and marks a sermon, interview or speech.", ""]
for who, slug in PRIMARY.items():
    years = by_py[slug]
    readme += [f"## {who}", "", "| Year | Items | Sermons | Articles | Interviews | Speeches | Other |", "|---|---|---|---|---|---|---|"]
    for y in sorted(years):
        items = years[y]
        c = Counter(i["type"] for i in items)
        other = len(items) - c["sermon"] - c["article"] - c["interview"] - c["speech / lecture"]
        readme.append(f"| [{y}]({slug}/{y}.md) | {len(items)} | {c['sermon']} | {c['article']} | {c['interview']} | {c['speech / lecture']} | {other} |")
        lines = [f"# {who}: own words, {y}", "", f"{len(items)} items. ⏱ = end-times terms present (strict list).", "",
                 "| Date | Type | Title | Words | Source |", "|---|---|---|---|---|"]
        for i in sorted(items, key=lambda x: x["date"]):
            src = f"[original]({i['url']})" + (f" · [archived]({i['arch']})" if i["arch"] else "")
            t = i["title"].replace("|", "\\|").replace("[", "(").replace("]", ")")[:140]
            lines.append(f"| {i['date']} | {i['type']}{' · unofficial' if i['off'] == 'n' else ''} | {'⏱ ' if i['esch'] else ''}[{t}](../../{quote(i['file'])}) | {i['words']} | {src} |")
        (OWN_DIR / slug).mkdir(parents=True, exist_ok=True)
        (OWN_DIR / slug / f"{y}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    readme.append("")
(OWN_DIR / "README.md").write_text("\n".join(readme) + "\n", encoding="utf-8")

# ---- sources ----------------------------------------------------------------------------------
stream_rows = defaultdict(list)
for r in rows:
    p = r["file"].split("/")
    stream_rows[p[0] if p[0] in ("mawteni48", "news", "speeches") else "/".join(p[:2])].append(r)

SOURCES = [  # (group, stream, label, official, original link, note)
    ("Their own channels", "youtube/KamalKhateb", "Kamal Khatib · YouTube", "Official", "https://www.youtube.com/@KamalKhateb", "Friday sermons from Omar ibn al-Khattab mosque, Kafr Kanna; captions as text"),
    ("Their own channels", "telegram/kamalkhatib", "Kamal Khatib · Telegram", "Official", "https://t.me/s/kamalkhatib", "Posts grouped by month"),
    ("Successor outlet", "mawteni48", "Mawteni48 · articles", "Unclear", "https://www.mawteni48.com/", "Successor outlet since July 2017; carries both men's columns"),
    ("Successor outlet", "youtube/mawteni48", "Mawteni48 · YouTube", "Unclear", "https://www.youtube.com/@mawteni48", "Salah's Umm al-Fahm sermons, the هذه شهادتي series"),
    ("Pre-ban official", "youtube/pls48TV", "PLS48 · YouTube", "Official", "https://www.youtube.com/user/pls48TV", "The banned outlet's own channel"),
    ("Pre-ban official", "wayback/pls48.net", "PLS48 · website", "Official", "https://web.archive.org/web/2015*/pls48.net", "Main movement news site, banned Nov 2015"),
    ("Pre-ban official", "wayback/sawt-alhaq.com", "Sawt al-Haq wal-Hurriya", "Official", "https://web.archive.org/web/2015*/sawt-alhaq.com", "The movement's weekly newspaper"),
    ("Pre-ban official", "wayback/iaqsa.com", "Al-Aqsa Foundation", "Official", "https://web.archive.org/web/2015*/iaqsa.com", "مؤسسة الأقصى للوقف والتراث"),
    ("Pre-ban official", "wayback/qpress.ps", "Qpress · website", "Unclear", "https://web.archive.org/web/2016*/qpress.ps", "Jerusalem news agency, 2015–2017"),
    ("Pre-ban official", "youtube/QPRESSN", "Qpress · YouTube", "Unclear", "https://www.youtube.com/c/QPRESSN", ""),
    ("Pre-ban official", "wayback/center-cs.net", "Center for Contemporary Studies", "Official", "https://web.archive.org/web/2015*/center-cs.net", ""),
    ("Pre-ban official", "wayback/heraa.net", "Hira Foundation", "Official", "https://web.archive.org/web/2015*/heraa.net", "Qur'an teaching"),
    ("Pre-ban official", "wayback/eqraa.com", "Iqraa association", "Official", "https://web.archive.org/web/2015*/eqraa.com", "Students and education"),
    ("Pre-ban official", "wayback/eamaar.org", "Eamaar association", "Official", "https://web.archive.org/web/2015*/eamaar.org", ""),
    ("Pre-ban official", "wayback/sanad-osra.com", "Sanad family association", "Official", "https://web.archive.org/web/2015*/sanad-osra.com", ""),
    ("Pre-ban official", "wayback/alsedeek.com", "Yusuf al-Siddiq Foundation", "Official", "https://web.archive.org/web/2015*/alsedeek.com", "Prisoner support"),
    ("Pre-ban official", "wayback/eshraka.com", "Ishraqa magazine", "Official", "https://web.archive.org/web/2015*/eshraka.com", ""),
    ("Pre-ban official", "wayback/negevlb.org", "Negev Foundation", "Official", "https://web.archive.org/web/2015*/negevlb.org", ""),
    ("Unofficial re-uploads", "youtube/ahrrarr", "@ahrrarr · YouTube", "Unofficial", "https://www.youtube.com/@ahrrarr", "Only videos whose titles name a subject"),
    ("Unofficial re-uploads", "youtube/waelawadegy", "@waelawadegy · YouTube", "Unofficial", "https://www.youtube.com/@waelawadegy", "Only videos whose titles name a subject"),
    ("Press", "news", "Press articles", "Press", "", "Al Jazeera, Arab48, Haaretz, Ynet, MEE and others listed in sources.csv"),
    ("Transcribed speeches", "speeches", "Other leaders · speeches", "Unclear", "", "25 uncaptioned speeches and interviews transcribed in full with Whisper"),
]
peak = max(1, max(Counter(year_of(r["date"]) for r in v).most_common(1)[0][1] for v in stream_rows.values()))


def heat(n, top):
    return 0 if not n else 1 + min(4, int(4 * math.log1p(n) / math.log1p(max(top, 1))))


src_html, last = [], None
for group, stream, label, off, orig, note in SOURCES:
    items = stream_rows.get(stream, [])
    if not items:
        continue
    if group != last:
        src_html.append(f'<tr class="grp"><th colspan="{len(YEARS) + 4}" scope="rowgroup">{esc(group)}</th></tr>')
        last = group
    yc = Counter(year_of(r["date"]) for r in items)
    cells = "".join(
        f'<td class="c{heat(yc.get(y, 0), peak)}">' + (f'<a href="{gh(stream + "/" + y, True) if stream != "news" else gh("news", True)}" target="_blank" rel="noopener">{yc[y]:,}</a>' if yc.get(y) else '<span class="sr">0</span>') + "</td>"
        for y in YEARS)
    orig_link = f' · <a href="{orig}" target="_blank" rel="noopener">source ↗</a>' if orig else ""
    src_html.append(
        f'<tr><th scope="row"><a href="{gh(stream, True)}" target="_blank" rel="noopener">{esc(label)}</a>'
        f'<span class="tag t-{off.lower()}">{off}</span><small>{esc(note)}{orig_link}</small></th>{cells}'
        f'<td class="tot">{len(items):,}</td></tr>')

# ---- people -----------------------------------------------------------------------------------
pcsv = list(csv.DictReader(open(ROOT / "people.csv", encoding="utf-8")))
slug_of = {}
for pr in pcsv:
    nm = norm(pr["name_ar"])
    for slug, (_, rx) in PEOPLE.items():
        if re.search(norm(rx), nm):
            slug_of[pr["name_en"]] = slug
            break
mentions = defaultdict(Counter)
for r in rows:
    for p in filter(None, r["people"].split(";")):
        mentions[p][year_of(r["date"])] += 1
own_y = {who: Counter(year_of(o["date"]) for o in own if o["who"] == who) for who in PRIMARY}
own_t = {who: Counter(o["type"] for o in own if o["who"] == who) for who in PRIMARY}


def spark(counter):
    top = max([counter.get(y, 0) for y in YEARS] + [1])
    return "".join(f'<i class="c{heat(counter.get(y, 0), top)}" title="{y}: {counter.get(y, 0)}"></i>' for y in YEARS)


people_html = []
CREDITS = json.load(open(ROOT / "docs" / "img" / "credits.json", encoding="utf-8")) if (ROOT / "docs" / "img" / "credits.json").exists() else {}
speech_vid = {"khaled-zabarqa": "jBxq-fdQO-c"}  # Al-Hiwar, 14 Sep 2017: Zabarqa speaking (found by the YouTube sweep)
for r in rows:
    if r["file"].startswith("speeches/"):
        m = re.search(r"[?&]v=([\w-]{11})", r["url"] or "")
        if m:
            speech_vid.setdefault(r["file"].split("/")[1], m.group(1))


def photo(slug, name_en):
    """(html, credit) for a person's picture: Commons portrait > frame of a video where they speak > initials."""
    if slug and (ROOT / "docs" / "img" / f"{slug}.jpg").exists():
        c = CREDITS.get(slug, {})
        return (f'<img class="ph" src="@IMG@{slug}.jpg" alt="Portrait of {esc(name_en)}" loading="lazy" width="72" height="72">',
                f'<a href="{esc(c.get("page", ""))}" target="_blank" rel="noopener">Photo</a>: {esc(c.get("author", ""))}, {esc(c.get("license", ""))}, Wikimedia Commons')
    if slug in speech_vid:
        v = speech_vid[slug]
        return (f'<img class="ph" src="https://i.ytimg.com/vi/{v}/mqdefault.jpg" alt="Video still of {esc(name_en)} speaking" loading="lazy" width="72" height="72">',
                f'Still from <a href="https://www.youtube.com/watch?v={v}" target="_blank" rel="noopener">a video where he speaks</a>')
    ws = [w for w in re.sub(r"\(.*?\)", "", name_en).split() if w not in ("Dr.", "Prof.", "Sheikh")]
    ini = (ws[0][0] + re.sub(r"^al-", "", ws[-1])[0]).upper() if len(ws) > 1 else ws[0][0]
    return f'<span class="ini" aria-hidden="true">{esc(ini)}</span>', ""


for pr in sorted(pcsv, key=lambda p: (p["priority"] != "primary", -sum(mentions[slug_of.get(p["name_en"], "")].values()))):
    slug = slug_of.get(pr["name_en"])
    m = mentions.get(slug, Counter()) if slug else Counter()
    who = next((w for w, s in PRIMARY.items() if s == slug), None)
    extra = ""
    if who:
        t = own_t[who]
        extra = (f'<div class="own"><b>{sum(t.values()):,}</b> items in their own words: '
                 + " · ".join(f"{n} {esc(k)}" for k, n in t.most_common())
                 + f'<div class="spark" aria-label="own words per year">{spark(own_y[who])}</div>'
                 f'<div class="links"><a href="#own" data-person="{who}">Browse own words</a>'
                 f'<a href="{gh("own-words/" + slug, True)}" target="_blank" rel="noopener">Own words on GitHub</a></div></div>')
    mlink = f'<a href="{gh("people/" + slug, True)}" target="_blank" rel="noopener">{sum(m.values()):,} items mention them</a>' if slug and m else "No mentions matched"
    people_html.append(
        f'<article class="person {pr["priority"]}"><div class="phw">{photo(slug, pr["name_en"])[0]}<header><h3 lang="ar" dir="rtl">{esc(pr["name_ar"])}</h3>'
        f'<span class="en">{esc(pr["name_en"])}</span><span class="tag">{esc(pr["public_role_type"])}</span></header></div>'
        f'<p>{esc(pr["role"])}</p>{extra}'
        f'<div class="meta">{mlink}<div class="spark" aria-label="mentions per year">{spark(m)}</div></div>'
        f'<div class="fine">Years active: {esc(pr["active_years"])} · <a href="{esc(pr["source_url"])}" target="_blank" rel="noopener">source for role ↗</a>'
        + (f' · <em>{esc(pr["source_note"][:160])}</em>' if "unverified" in pr["source_note"].lower() else "")
        + (f'<div class="credit">{photo(slug, pr["name_en"])[1]}</div>' if photo(slug, pr["name_en"])[1] else "") + '</div></article>')

# ---- timeline ---------------------------------------------------------------------------------
EVENTS = [
    ("2015-03-17", "Knesset election", "election"), ("2015-11-17", "Northern Branch banned; 17+ affiliated bodies closed", "ban"),
    ("2017-07-14", "Al-Aqsa gates crisis (14–27 Jul)", "aqsa"), ("2017-08-15", "Raed Salah arrested (incitement case)", "legal"),
    ("2018-10-30", "Municipal elections", "election"), ("2019-04-09", "Knesset election", "election"),
    ("2019-09-17", "Knesset election", "election"), ("2020-02-10", "Salah sentenced to 28 months", "legal"),
    ("2020-03-02", "Knesset election", "election"), ("2020-08-16", "Salah enters prison", "legal"),
    ("2021-03-23", "Knesset election", "election"), ("2021-05-10", "May 2021 events", "conflict"),
    ("2021-05-14", "Kamal Khatib arrested", "legal"), ("2021-12-13", "Salah released", "legal"),
    ("2022-11-01", "Knesset election", "election"), ("2023-10-07", "7 October and the Gaza war", "conflict"),
    ("2024-02-27", "Municipal elections", "election"), ("2025-01-28", "Lajnat Ifsha al-Salam banned; Salah briefly detained", "legal"),
    ("2025-06-30", "Khatib convicted (incitement)", "legal"), ("2026-04", "Both barred from Al-Aqsa for six months", "aqsa"),
    ("2026-07", "Khatib sentenced (community service, fine)", "legal"), ("2026-10-27", "Knesset election (scheduled)", "election"),
]
year_total = Counter(year_of(r["date"]) for r in rows)
year_esch = {who: Counter(year_of(o["date"]) for o in own if o["who"] == who and o["esch"]) for who in PRIMARY}
tl_html = []
for y in YEARS:
    ev = "".join(f'<li class="ev ev-{k}"><time>{esc(d)}</time> {esc(t)}</li>' for d, t, k in EVENTS if d.startswith(y))
    s, k = own_y["Raed Salah"].get(y, 0), own_y["Kamal Khatib"].get(y, 0)
    tl_html.append(
        f'<tr><th scope="row">{y}</th><td class="num">{s}</td><td class="num">{k}</td>'
        f'<td class="num muted">{year_esch["Raed Salah"].get(y, 0)} / {year_esch["Kamal Khatib"].get(y, 0)}</td>'
        f'<td class="num muted">{year_total.get(y, 0):,}</td><td><ul class="evs">{ev}</ul></td></tr>')

# ---- findings (strict end-times measure) --------------------------------------------------------
PERIODS = ["P0 pre-ban", "P1 ban to Salah arrest", "P2 trial/imprisonment", "P3 May 2021 on", "P4 Oct 2023 on", "P5 2025-26"]
PLABEL = {"P0 pre-ban": "P0 · before the ban (2014 – Nov 2015)", "P1 ban to Salah arrest": "P1 · ban to Salah's arrest (to Aug 2017)",
          "P2 trial/imprisonment": "P2 · trial and prison (to May 2021)", "P3 May 2021 on": "P3 · May 2021 to Oct 2023",
          "P4 Oct 2023 on": "P4 · Oct 2023 to end 2024", "P5 2025-26": "P5 · 2025–2026"}
s_items, s_hits = defaultdict(set), Counter()
for h in strict_hits:
    s_items[(h["person"], h["period"])].add(h["file"])
    s_hits[(h["person"], h["period"])] += 1
find_rows = []
for who in PRIMARY:
    for p in PERIODS:
        sm = summary.get(f"{who} | {p} | ALL")
        if not sm:
            continue
        n_i, n_e = sm["items"], len(s_items[(who, p)])
        rate = 10000 * s_hits[(who, p)] / max(sm["words"], 1)
        thin = ' <span class="tag t-unclear">thin</span>' if sm["words"] < 20000 else ""
        find_rows.append(f'<tr><th scope="row">{who}</th><td>{PLABEL[p]}{thin}</td><td class="num">{n_i:,}</td>'
                         f'<td class="num">{sm["words"]:,}</td><td class="num">{n_e:,} <span class="muted">({n_e / max(n_i, 1):.0%})</span></td>'
                         f'<td class="num"><span class="bar" style="--w:{min(rate / 12, 1):.3f}"></span>{rate:.1f}</td></tr>')
term_tops = {who: Counter(h["term"] for h in strict_hits if h["person"] == who).most_common(8) for who in PRIMARY}
PRETTY = {"عيسي (بن مريم )?عليه السلام": "عيسى عليه السلام", "زوال (اسرائيل|الاحتلال|المشروع الصهيوني|دوله الاحتلال|هذه الدوله)": "زوال (إسرائيل / الاحتلال)"}
terms_html = "".join(
    f'<div><h4>{who}</h4><ol class="terms">' + "".join(f'<li><span lang="ar" dir="rtl">{esc(PRETTY.get(t, t))}</span><b>{n}</b></li>' for t, n in tops) + "</ol></div>"
    for who, tops in term_tops.items())

# ---- collection log ---------------------------------------------------------------------------
fails = list(csv.DictReader(open(ROOT / "failed.csv", encoding="utf-8"))) if (ROOT / "failed.csv").exists() else []
fail_c = Counter(f["stream"].split(":")[0] for f in fails)
FAIL_LABEL = {"social": "Login-only platforms (Facebook, X, Instagram, Threads)", "news": "Press pages blocked or timed out",
              "wayback": "Archived pages not retrievable", "telegram": "Telegram", "mawteni48": "Mawteni48"}
fail_html = "".join(f"<li><span>{esc(FAIL_LABEL.get(k, k))}</span><b>{n:,}</b></li>" for k, n in fail_c.most_common())

# ---- page -------------------------------------------------------------------------------------
OWN_JSON = json.dumps([[o["date"], "S" if o["who"] == "Raed Salah" else "K", o["type"], o["title"], quote(o["file"]), o["url"], o["arch"],
                        o["words"], int(o["esch"]), o["off"], o["source"]] for o in own], ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
types = sorted({o["type"] for o in own})
stamp = time.strftime("%d %b %Y")
n_own = Counter(o["who"] for o in own)
head_years = "".join(f'<th scope="col">{y}</th>' for y in YEARS)

own_counts = Counter((PRIMARY[o["who"]], year_of(o["date"]), o["type"]) for o in own)
RS = site_research.build("@IMG@", own_counts)
page = f"""<title>Leadership Discourse Corpus</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Arabic:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap">
<style>
:root{{--ground:#F2F4F3;--panel:#FFFFFF;--sunk:#E9EEEC;--ink:#15201E;--muted:#5A6865;--line:#D3DBD8;--accent:#0E5E63;--accentInk:#FFFFFF;
--h1:#DCEBEA;--h2:#A9D0CE;--h3:#6DAFAD;--h4:#2E8386;--h5:#0E5E63;--hInk:#FFFFFF;--prim:#FBF1DE;--warn:#8A5A00;--warnBg:#FFF1D1;--no:#8E2F2F;--noBg:#FBE3E1;--ok:#1F6B45;--okBg:#DDF1E5;
--sans:"IBM Plex Sans Arabic",system-ui,-apple-system,"Segoe UI",sans-serif;--mono:"IBM Plex Mono",ui-monospace,Menlo,monospace}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{color-scheme:dark;--ground:#0E1413;--panel:#151D1C;--sunk:#1B2524;--ink:#E2EBE9;--muted:#93A4A0;--line:#2A3634;--accent:#6CC3C6;--accentInk:#0E1413;
--h1:#17302F;--h2:#1D4A4A;--h3:#256A6B;--h4:#2F8C8E;--h5:#4DB3B6;--hInk:#0E1413;--prim:#272216;--warn:#F0C46A;--warnBg:#3A2F14;--no:#F2A29A;--noBg:#3A1E1C;--ok:#8FD9AE;--okBg:#173226}}}}
:root[data-theme="dark"]{{color-scheme:dark;--ground:#0E1413;--panel:#151D1C;--sunk:#1B2524;--ink:#E2EBE9;--muted:#93A4A0;--line:#2A3634;--accent:#6CC3C6;--accentInk:#0E1413;
--h1:#17302F;--h2:#1D4A4A;--h3:#256A6B;--h4:#2F8C8E;--h5:#4DB3B6;--hInk:#0E1413;--prim:#272216;--warn:#F0C46A;--warnBg:#3A2F14;--no:#F2A29A;--noBg:#3A1E1C;--ok:#8FD9AE;--okBg:#173226}}
body{{background:var(--ground);color:var(--ink);font-family:var(--sans);font-size:15px;line-height:1.55}}
.wrap{{max-width:1200px;margin:0 auto;padding-inline:20px;padding-block:28px 64px}}
.top{{display:grid;gap:8px;margin-bottom:18px}}
.eyebrow{{font:500 12px/1 var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}}
h1{{font-size:clamp(25px,3.6vw,36px);line-height:1.15;margin:0;font-weight:600;text-wrap:balance}}
h2{{font-size:20px;margin:0;font-weight:600;text-wrap:balance}} h3{{font-size:18px;margin:0;font-weight:600}} h4{{margin:0 0 8px;font-size:15px}}
p{{margin:0;max-width:70ch}} .lede{{color:var(--muted)}}
a{{color:var(--accent)}} :focus-visible{{outline:2px solid var(--accent);outline-offset:2px}}
nav.tabs{{position:sticky;top:env(safe-area-inset-top,0px);z-index:5;background:var(--ground);display:flex;gap:4px;overflow-x:auto;border-bottom:1px solid var(--line);padding-block:8px;margin-bottom:24px}}
nav.tabs button{{font:500 14px var(--sans);color:var(--muted);background:none;border:0;border-radius:4px;padding:8px 12px;cursor:pointer;white-space:nowrap}}
nav.tabs button:hover{{color:var(--ink);background:var(--sunk)}}
nav.tabs button[aria-selected="true"]{{color:var(--accentInk);background:var(--accent)}}
section.tab{{display:grid;gap:22px}}
.figs{{display:flex;flex-wrap:wrap;gap:24px 44px}} .figs div{{display:grid}}
.figs b{{font:500 28px/1.1 var(--mono);font-variant-numeric:tabular-nums}} .figs span{{font-size:13px;color:var(--muted)}}
.note{{border-inline-start:3px solid var(--accent);padding:10px 14px;background:var(--panel);font-size:14px;max-width:none}}
.cards{{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:14px}}
.card{{background:var(--panel);border:1px solid var(--line);border-radius:6px;padding:16px;display:grid;gap:6px;align-content:start;text-decoration:none;color:var(--ink)}}
button.card{{font:inherit;text-align:start;cursor:pointer}} .card:hover{{border-color:var(--accent)}} .card b{{font:500 22px var(--mono)}} .card span{{color:var(--muted);font-size:14px}}
.scroll{{overflow-x:auto;background:var(--panel);border:1px solid var(--line);border-radius:6px}}
table{{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}}
th,td{{padding:7px 9px;text-align:center;border-bottom:1px solid var(--line);vertical-align:top}}
thead th{{font:500 12px var(--mono);color:var(--muted);background:var(--panel);white-space:nowrap}}
tbody th{{text-align:start;font-weight:500;font-size:14px}}
tbody th a{{color:var(--ink);text-decoration:none}} tbody th a:hover{{color:var(--accent);text-decoration:underline}}
tbody th small{{display:block;font-weight:400;color:var(--muted);font-size:12.5px;max-width:42ch}}
tr.grp th{{font:500 11px var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--muted);padding-top:16px;background:var(--panel)}}
.heat td{{font:13px var(--mono);min-width:44px;white-space:nowrap}} .heat td a{{color:inherit;text-decoration:none;display:block}} .heat td a:hover{{text-decoration:underline}}
.c0{{color:var(--line)}} .heat .c0::after{{content:"·"}} .c1{{background:var(--h1)}} .c2{{background:var(--h2)}} .c3{{background:var(--h3)}}
.c4{{background:var(--h4);color:var(--hInk)}} .c5{{background:var(--h5);color:var(--hInk)}}
.tot{{font:500 13px var(--mono)}} .num{{font-family:var(--mono);font-size:13px;white-space:nowrap}} .muted{{color:var(--muted)}}
.tag{{display:inline-block;font:500 11px var(--mono);letter-spacing:.03em;padding:2px 6px;border-radius:3px;background:var(--sunk);color:var(--muted);margin-inline-start:8px;vertical-align:1px}}
.t-official{{background:var(--okBg);color:var(--ok)}} .t-unclear{{background:var(--warnBg);color:var(--warn)}} .t-unofficial{{background:var(--noBg);color:var(--no)}} .t-press{{background:var(--sunk);color:var(--muted)}}
.sr{{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}}
.people{{display:grid;grid-template-columns:repeat(auto-fill,minmax(330px,1fr));gap:14px}}
.person{{background:var(--panel);border:1px solid var(--line);border-radius:6px;padding:16px;display:grid;gap:10px;align-content:start}}
.person.primary{{background:var(--prim)}}
.person header{{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 10px}} .person .en{{color:var(--muted);font-size:14px}}
.person p{{font-size:14px}} .person .fine{{font-size:12.5px;color:var(--muted)}}
.own{{font-size:14px;display:grid;gap:8px;border-top:1px solid var(--line);padding-top:10px}} .own b{{font-family:var(--mono)}}
.meta{{display:flex;flex-wrap:wrap;align-items:center;gap:8px 14px;font-size:14px}}
.spark{{display:grid;grid-template-columns:repeat(13,1fr);gap:2px;width:min(100%,220px)}} .spark i{{display:block;height:14px;border-radius:2px;background:var(--sunk)}}
.spark i.c1{{background:var(--h1)}} .spark i.c2{{background:var(--h2)}} .spark i.c3{{background:var(--h3)}} .spark i.c4{{background:var(--h4)}} .spark i.c5{{background:var(--h5)}}
.links{{display:flex;flex-wrap:wrap;gap:8px}} .links a{{border:1px solid var(--line);background:var(--panel);padding:6px 11px;border-radius:4px;text-decoration:none;font-size:13.5px}} .links a:hover{{border-color:var(--accent)}}
.filters{{display:flex;flex-wrap:wrap;gap:10px;align-items:end;background:var(--panel);border:1px solid var(--line);border-radius:6px;padding:12px}}
.filters label{{display:grid;gap:4px;font-size:12px;color:var(--muted)}}
.filters input[type=search],.filters select{{font:14px var(--sans);color:var(--ink);background:var(--ground);border:1px solid var(--line);border-radius:4px;padding:7px 9px;min-width:0}}
.filters input[type=search]{{width:min(320px,80vw)}} .filters .chk{{display:flex;align-items:center;gap:6px;font-size:14px;color:var(--ink);padding-bottom:6px}}
.count{{font:500 13px var(--mono);color:var(--muted)}}
table.items td,table.items th{{text-align:start}} table.items td.t{{min-width:280px}} table.items td.t a{{color:var(--ink);text-decoration:none}} table.items td.t a:hover{{color:var(--accent);text-decoration:underline}}
.who{{font:500 11px var(--mono);padding:2px 6px;border-radius:3px}} .who.S{{background:var(--h2);color:var(--ink)}} .who.K{{background:var(--prim);color:var(--ink);border:1px solid var(--line)}}
.flag{{font:500 11px var(--mono);color:var(--accent);border:1px solid var(--accent);border-radius:3px;padding:0 5px;margin-inline-start:6px;white-space:nowrap}}
.more{{justify-self:start;font:500 14px var(--sans);background:var(--panel);color:var(--accent);border:1px solid var(--line);border-radius:4px;padding:8px 14px;cursor:pointer}}
ul.evs{{list-style:none;margin:0;padding:0;display:grid;gap:3px;text-align:start}} .ev{{font-size:13.5px}} .ev time{{font:12px var(--mono);color:var(--muted);margin-inline-end:6px}}
.ev-ban,.ev-legal{{color:var(--no)}} .ev-election{{color:var(--muted)}} .ev-conflict,.ev-aqsa{{color:var(--warn)}}
table.tl td:last-child{{width:48%}}
.bar{{display:inline-block;width:70px;height:8px;background:var(--sunk);border-radius:2px;margin-inline-end:8px;vertical-align:middle;position:relative;overflow:hidden}}
.bar::after{{content:"";position:absolute;inset:0 auto 0 0;width:calc(var(--w) * 100%);background:var(--h4)}}
.twocol{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:22px}}
ol.terms{{margin:0;padding:0;list-style:none;display:grid;gap:4px}} ol.terms li{{display:flex;justify-content:space-between;gap:12px;border-bottom:1px solid var(--line);padding:4px 0;font-size:15px}} ol.terms b{{font:500 13px var(--mono)}}
ul.plain{{margin:0;padding-inline-start:18px;display:grid;gap:8px;max-width:75ch}}
ul.status{{list-style:none;margin:0;padding:0;display:grid}} ul.status li{{display:flex;justify-content:space-between;gap:16px;padding:7px 0;border-bottom:1px solid var(--line);font-size:14px}} ul.status b{{font:500 13px var(--mono)}}
footer{{margin-top:40px;font-size:13px;color:var(--muted)}}
@media (prefers-reduced-motion:no-preference){{nav.tabs button{{transition:background .15s,color .15s}}}}
{RS['css']}</style>

<div class="wrap">
<div class="top">
  <div class="eyebrow">Academic research corpus · updated {stamp}</div>
  <h1>Leadership Discourse Corpus, 2014–2026</h1>
  <p class="lede">Public sermons, articles, interviews and posts of the Northern Branch leadership, collected as text and linked back to every original source.</p>
</div>

<nav class="tabs" role="tablist" aria-label="Sections">
  <button role="tab" id="t-overview" aria-controls="overview">Overview</button>
  <button role="tab" id="t-people" aria-controls="people">People</button>
  <button role="tab" id="t-own" aria-controls="own">Their own words</button>
  <button role="tab" id="t-sources" aria-controls="sources">Sources</button>
  <button role="tab" id="t-timeline" aria-controls="timeline">Timeline</button>
  <button role="tab" id="t-findings" aria-controls="findings">End-times findings</button>
  <button role="tab" id="t-log" aria-controls="log">Collection log</button>
  {RS['nav']}
</nav>

<section class="tab" id="overview" role="tabpanel" aria-labelledby="t-overview">
  <div class="figs">
    <div><b>{len(rows):,}</b><span>items of text</span></div>
    <div><b>{total_words / 1e6:.1f}M</b><span>words</span></div>
    <div><b>{n_own['Raed Salah']:,}</b><span>by Raed Salah</span></div>
    <div><b>{n_own['Kamal Khatib']:,}</b><span>by Kamal Khatib</span></div>
    <div><b>{len(pcsv)}</b><span>people tracked</span></div>
  </div>
  <div class="cards">
    <button class="card" data-go="own"><b>{len(own):,}</b>Their own words<span>Every sermon, article, interview, speech and Telegram month by Salah and Khatib. Search and filter.</span></button>
    <button class="card" data-go="people"><b>{len(pcsv)}</b>People<span>Leaders and spokespeople, their roles, and how often each appears per year.</span></button>
    <button class="card" data-go="sources"><b>{sum(1 for s in SOURCES if stream_rows.get(s[1]))}</b>Sources<span>Official channels, the successor outlet, archived pre-ban sites, re-uploads and press.</span></button>
    <button class="card" data-go="timeline"><b>{len(EVENTS)}</b>Timeline<span>Output per year next to the ban, arrests, trials, elections and wars.</span></button>
    <button class="card" data-go="findings"><b>{len(esch_files):,}</b>End-times findings<span>Items with end-times references, measured per period from before the ban to 2026.</span></button>
    {RS['cards']}
  </div>
  <p class="note">This page lists titles and links. Full texts, transcripts and annotation files are in the <a href="{REPO}" target="_blank" rel="noopener">GitHub repo</a>. Every item there links back to its original source, or to the Wayback Machine copy where the site is gone.</p>
  <div class="links">
    <a href="{BLOB}/README.md" target="_blank" rel="noopener">Corpus map on GitHub</a>
    <a href="{gh('own-words', True)}" target="_blank" rel="noopener">Own words on GitHub</a>
    <a href="{BLOB}/people/README.md" target="_blank" rel="noopener">People index on GitHub</a>
    <a href="{REPO}/blob/main/ESCHATOLOGY.md" target="_blank" rel="noopener">End-times report</a>
    <a href="{BLOB}/index.csv" target="_blank" rel="noopener">index.csv</a>
    <a href="{REPO}/blob/main/sources.csv" target="_blank" rel="noopener">sources.csv</a>
  </div>
</section>

<section class="tab" id="people" role="tabpanel" aria-labelledby="t-people" hidden>
  <div><h2>People</h2><p class="lede">Public figures only, from people.csv. Bars show items per year, 2014 to 2026. Primary subjects come first.</p></div>
  <div class="people">{''.join(people_html)}</div>
</section>

<section class="tab" id="own" role="tabpanel" aria-labelledby="t-own" hidden>
  <div><h2>Their own words</h2><p class="lede">Items authored or delivered by Raed Salah and Kamal Khatib. Videos from other channels are included only when the title names the speaker and marks a sermon, interview or speech. Titles open the full text on GitHub; "source" opens the original.</p></div>
  <form class="filters" id="f" autocomplete="off">
    <label>Search titles<input type="search" id="q" placeholder="e.g. الأقصى، خطبة، غزة"></label>
    <label>Person<select id="fp"><option value="">Both</option><option value="S">Raed Salah</option><option value="K">Kamal Khatib</option></select></label>
    <label>Type<select id="ft"><option value="">All types</option>{''.join(f'<option>{esc(t)}</option>' for t in types)}</select></label>
    <label>Year<select id="fy"><option value="">All years</option>{''.join(f'<option>{y}</option>' for y in reversed(YEARS))}</select></label>
    <label class="chk"><input type="checkbox" id="fe"> End-times terms only</label>
    <label class="chk"><input type="checkbox" id="fo"> Hide unofficial re-uploads</label>
  </form>
  <div class="count" id="cnt" aria-live="polite"></div>
  <div class="scroll"><table class="items"><thead><tr><th scope="col">Date</th><th scope="col">Who</th><th scope="col">Type</th><th scope="col">Title</th><th scope="col">Words</th><th scope="col">Links</th></tr></thead><tbody id="rows"></tbody></table></div>
  <button class="more" id="more" type="button">Show 100 more</button>
</section>

<section class="tab" id="sources" role="tabpanel" aria-labelledby="t-sources" hidden>
  <div><h2>Sources</h2><p class="lede">Items per source and year, on a log scale. A source name opens its folder on GitHub; a number opens that year; "source ↗" opens the original channel, site or archive.</p></div>
  <div class="scroll"><table class="heat"><thead><tr><th scope="col" style="text-align:start">Source</th>{head_years}<th scope="col">Total</th></tr></thead><tbody>{''.join(src_html)}</tbody></table></div>
</section>

<section class="tab" id="timeline" role="tabpanel" aria-labelledby="t-timeline" hidden>
  <div><h2>Timeline</h2><p class="lede">Items in the leaders' own words per year, next to the events that frame the study. Dates come from the news coverage compiled in Phase 1.</p></div>
  <div class="scroll"><table class="tl"><thead><tr><th scope="col" style="text-align:start">Year</th><th scope="col">Salah</th><th scope="col">Khatib</th><th scope="col">With end-times terms<br>S / K</th><th scope="col">All corpus items</th><th scope="col" style="text-align:start">Events</th></tr></thead><tbody>{''.join(tl_html)}</tbody></table></div>
  <p class="note">Low counts in 2016–2021 reflect what survived and was collected: PLS48 went offline after the ban, Salah was on trial or in prison, and Mawteni48 began only in mid-2017. They do not by themselves show that the leaders said less.</p>
</section>

<section class="tab" id="findings" role="tabpanel" aria-labelledby="t-findings" hidden>
  <div><h2>End-times findings</h2><p class="lede">How often the leaders' own words use end-times language (the Dajjal, Jesus's return, the Mahdi, signs of the Hour, the caliphate "on the prophetic method", the "second promise" of Surat al-Isra). Strict measure: general terms such as يوم القيامة and الفتن are excluded because they are mostly ordinary religious or political vocabulary here.</p></div>
  <div class="scroll"><table><thead><tr><th scope="col" style="text-align:start">Person</th><th scope="col" style="text-align:start">Period</th><th scope="col">Items</th><th scope="col">Words</th><th scope="col">Items with end-times terms</th><th scope="col">Mentions per 10k words</th></tr></thead><tbody>{''.join(find_rows)}</tbody></table></div>
  <div class="twocol">
    <div><h3 style="margin-bottom:10px">Most frequent end-times terms</h3><div class="twocol">{terms_html}</div></div>
    <div><h3 style="margin-bottom:10px">What the close reading found</h3>
      <ul class="plain">
        <li><b>Khatib</b> speaks most about named figures (Jesus's return, the Dajjal, the Mahdi) and applies signs-of-the-Hour hadith to current events, such as earthquakes, Arab rulers and Syria in 2024. The main function is consolation and hope ("relief is near"), and agency is left to God.</li>
        <li><b>Salah</b> focuses on the return of the caliphate "on the prophetic method" as a promised outcome. His one sequencing claim (Trump "among the last tyrants before the Dajjal", Feb 2025) is hedged with "God knows best".</li>
        <li><b>Dates:</b> neither man sets a date of his own. Khatib reported Bassam Jarrar's "2022" prediction as Jarrar's view and did not return to it after 2022. He also mocks fortune-tellers who predict the coming year.</li>
        <li>The close reading was done on the 23 Sep subset, before the pre-ban material arrived. The table here is recomputed on the full corpus. <a href="{REPO}/blob/main/ESCHATOLOGY.md" target="_blank" rel="noopener">Read the full report ↗</a></li>
      </ul></div>
  </div>
  <p class="note">Preliminary: keyword detection plus a close reading, with no human-verified coding yet. Sermon texts are YouTube auto-captions, which garble Qur'an and hadith wording. Pick "End-times terms only" under <a href="#own" data-go="own">Their own words</a> to read the matching items.</p>
</section>

<section class="tab" id="log" role="tabpanel" aria-labelledby="t-log" hidden>
  <div><h2>Collection log</h2><p class="lede">Collection is complete. Text only: no audio, video or HTML is kept.</p></div>
  <div class="twocol">
    <div><h3 style="margin-bottom:8px">Collected</h3><ul class="status">
      <li><span>YouTube transcripts (6 channels)</span><b>{len(stream_rows.get('youtube/KamalKhateb', [])) + sum(len(v) for k, v in stream_rows.items() if k.startswith('youtube/') and k != 'youtube/KamalKhateb'):,} videos</b></li>
      <li><span>Mawteni48 articles (2017–2026)</span><b>{len(stream_rows.get('mawteni48', [])):,}</b></li>
      <li><span>Pre-ban sites from the Wayback Machine (2014–2017, deduplicated)</span><b>{sum(len(v) for k, v in stream_rows.items() if k.startswith('wayback/')):,} pages</b></li>
      <li><span>Telegram · Kamal Khatib</span><b>{len(stream_rows.get('telegram/kamalkhatib', []))} months</b></li>
      <li><span>Press articles</span><b>{len(stream_rows.get('news', []))}</b></li>
    </ul></div>
    <div><h3 style="margin-bottom:8px">Not collected</h3><ul class="status">{fail_html}
      <li><span>TikTok (account not listable without login)</span><b>1</b></li>
      <li><span>صحيفة المدينة (print weekly, no web archive found)</span><b>–</b></li>
    </ul></div>
  </div>
  <p class="note">Facebook is where both men post weekly sermon videos, so this corpus under-represents 2016–2021 in particular. The corpus is also biased toward what survived online.</p>
</section>

{RS['sections']}
<footer>Generated by <code>scripts/build_site.py</code> from <code>corpus/index.csv</code> and <code>analysis/esch_hits.csv</code>.</footer>
</div>

<script type="application/json" id="own-data">{OWN_JSON}</script>
<script type="application/json" id="app-data">{RS['data']}</script>
<script>
(function () {{
  var BLOB = {json.dumps(BLOB)};
  var tabs = Array.prototype.slice.call(document.querySelectorAll('nav.tabs [role=tab]'));
  function show(id, push) {{
    if (!document.getElementById(id)) id = 'overview';
    tabs.forEach(function (t) {{
      var on = t.getAttribute('aria-controls') === id;
      t.setAttribute('aria-selected', on ? 'true' : 'false');
      t.tabIndex = on ? 0 : -1;
      document.getElementById(t.getAttribute('aria-controls')).hidden = !on;
    }});
    if (push) {{ try {{ history.replaceState(null, '', '#' + id); }} catch (e) {{}} window.scrollTo(0, 0); }}
  }}
  tabs.forEach(function (t, i) {{
    t.addEventListener('click', function () {{ show(t.getAttribute('aria-controls'), true); }});
    t.addEventListener('keydown', function (e) {{
      if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
      var n = tabs[(i + (e.key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length]; n.focus(); n.click();
    }});
  }});
  document.addEventListener('click', function (e) {{
    var a = e.target.closest('[data-go],a[href^="#"]');
    if (!a) return;
    var id = a.getAttribute('data-go') || a.getAttribute('href').slice(1);
    if (!document.getElementById(id) || !document.getElementById(id).classList.contains('tab')) return;
    e.preventDefault();
    if (a.dataset.person) {{ fp.value = a.dataset.person === 'Raed Salah' ? 'S' : 'K'; render(true); }}
    show(id, true);
  }});

  var DATA = JSON.parse(document.getElementById('own-data').textContent);
  var WHO = {{S: 'Salah', K: 'Khatib'}};
  function norm(s) {{
    return (s || '').replace(/[\\u064B-\\u0652\\u0640]/g, '').replace(/[أإآٱ]/g, 'ا').replace(/ى/g, 'ي').replace(/ة/g, 'ه').toLowerCase();
  }}
  DATA.forEach(function (d) {{ d.n = norm(d[3]); }});
  var q = document.getElementById('q'), fp = document.getElementById('fp'), ft = document.getElementById('ft'),
      fy = document.getElementById('fy'), fe = document.getElementById('fe'), fo = document.getElementById('fo'),
      body = document.getElementById('rows'), cnt = document.getElementById('cnt'), more = document.getElementById('more');
  var shown = 100, list = DATA;
  function esc(s) {{ return String(s).replace(/[&<>"]/g, function (c) {{ return {{'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}}[c]; }}); }}
  function render(reset) {{
    if (reset) shown = 100;
    var nq = norm(q.value.trim());
    list = DATA.filter(function (d) {{
      return (!fp.value || d[1] === fp.value) && (!ft.value || d[2] === ft.value) && (!fy.value || d[0].slice(0, 4) === fy.value)
        && (!fe.checked || d[8]) && (!fo.checked || d[9] !== 'n') && (!nq || d.n.indexOf(nq) > -1);
    }});
    cnt.textContent = list.length.toLocaleString() + ' of ' + DATA.length.toLocaleString() + ' items';
    var out = [];
    list.slice(0, shown).forEach(function (d) {{
      var links = (d[5] ? '<a href="' + esc(d[5]) + '" target="_blank" rel="noopener">source</a>' : '')
        + (d[6] ? ' · <a href="' + esc(d[6]) + '" target="_blank" rel="noopener">archived</a>' : '');
      out.push('<tr><td class="num">' + esc(d[0]) + '</td><td><span class="who ' + d[1] + '">' + WHO[d[1]] + '</span></td><td>' + esc(d[2])
        + (d[9] === 'n' ? '<span class="tag t-unofficial">unofficial</span>' : '') + '</td><td class="t" dir="auto"><a href="' + BLOB + '/' + d[4]
        + '" target="_blank" rel="noopener">' + esc(d[3]) + '</a>' + (d[8] ? '<span class="flag" title="Contains end-times terms">end-times</span>' : '')
        + '</td><td class="num">' + Number(d[7]).toLocaleString() + '</td><td class="num">' + links + '</td></tr>');
    }});
    body.innerHTML = out.join('') || '<tr><td colspan="6">No items match. Clear a filter to see more.</td></tr>';
    more.hidden = list.length <= shown;
    more.textContent = 'Show ' + Math.min(100, list.length - shown) + ' more';
  }}
  ['input', 'change'].forEach(function (ev) {{ document.getElementById('f').addEventListener(ev, function () {{ render(true); }}); }});
  document.getElementById('f').addEventListener('submit', function (e) {{ e.preventDefault(); }});
  more.addEventListener('click', function () {{ shown += 100; render(false); }});
  render(true);
  show((location.hash || '#overview').slice(1), false);
}})();
</script>
"""
page = page.rstrip() + "\n<script>" + RS["js"] + "</script>\n"
for out, img in ((ROOT / "docs" / "index.html", "img/"), (ROOT / "site" / "tracker.html", "../docs/img/")):
    out.parent.mkdir(exist_ok=True)
    out.write_text(page.replace("@IMG@", img), encoding="utf-8")
print(out, f"{len(page) / 1024:.0f} KB", f"own={len(own)}", f"esch_files={len(esch_files)}")
