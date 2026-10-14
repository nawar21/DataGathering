"""Build a readable, browsable text corpus (corpus/) from the text-only store (archive/text).

Every item becomes one Markdown file with a metadata header (source URL, date, author/channel,
official flag, people mentioned). Index pages (README.md) are generated at every folder level so
the tree can be browsed on GitHub; corpus/people/ lists every item that mentions each person.
Also writes corpus/index.csv (one row per item) and a local SQLite full-text DB (data/corpus.db).

Re-runnable: rebuilds corpus/ from scratch each time.
"""
import csv
import glob
import hashlib
import json
import re
import shutil
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path

from textstore import TEXT, read_jsonl

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "corpus"
DB = ROOT / "data" / "corpus.db"

# --- people detection -------------------------------------------------------------------------

def norm(s):
    s = re.sub("[\u064B-\u0652\u0640]", "", s)  # harakat, tatweel
    return s.translate(str.maketrans("أإآٱىة", "اااايه"))

PEOPLE = {  # slug: (display name, regex on normalized text)
    "raed-salah": ("رائد صلاح", r"رائد صلاح"),
    "kamal-khatib": ("كمال خطيب", r"كمال (ال)?خطيب"),
    "sulaiman-ahmad": ("سليمان أحمد اغبارية", r"سليمان (احمد|اغباريه|اغبارية)"),
    "yousef-awawdeh": ("يوسف عواودة", r"يوسف عواوده?"),
    "zahi-nujeidat": ("زاهي نجيدات", r"زاهي نجيدات"),
    "hamed-aghbariya": ("حامد اغبارية", r"حامد اغباري[ةه]"),
    "abd-al-hakim-mufid": ("عبد الحكيم مفيد", r"عبد ?الحكيم مفيد"),
    "hussam-abu-leil": ("حسام أبو ليل", r"حسام ابو ليل"),
    "mohammed-subhi-jabareen": ("محمد صبحي جبارين", r"محمد صبحي( جبارين)?"),
    "ibrahim-abu-jaber": ("إبراهيم أبو جابر", r"ابراهيم ابو جابر"),
    "hashem-abd-al-rahman": ("هاشم عبد الرحمن", r"هاشم عبد ?الرحمن"),
    "yousef-al-baz": ("يوسف الباز", r"يوسف الباز"),
    "khaled-zabarqa": ("خالد زبارقة", r"خالد زبارق[ةه]"),
    "khairi-iskandar": ("خيري إسكندر", r"خيري اسكندر"),
    "tawfiq-m-jabareen": ("توفيق محمد جبارين", r"توفيق محمد جبارين"),
    "abd-al-ilah-maalwani": ("عبد الإله معلواني", r"عبد ?الاله معلواني"),
    "mashhour-fawaz": ("مشهور فواز", r"مشهور فواز"),
    "raed-fathi": ("رائد فتحي", r"رائد فتحي"),
}
PEOPLE_RX = {k: re.compile(norm(rx)) for k, (_, rx) in PEOPLE.items()}


def people_in(*texts):
    t = norm(" ".join(x for x in texts if x))
    return [k for k, rx in PEOPLE_RX.items() if rx.search(t)]


# --- helpers ----------------------------------------------------------------------------------

ITEMS = []  # metadata rows for index.csv / indexes / db


def esc(s):
    return (s or "").replace("|", "\\|").replace("\n", " ").strip()


def write_item(rel, meta, body):
    """rel: path under corpus/. meta: dict with at least source,title,date,url."""
    path = OUT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    meta["people"] = people_in(meta.get("title"), body)
    meta["words"] = len(body.split())
    meta["file"] = rel
    src = meta.get("url")
    head = [f"# {meta.get('title') or '(untitled)'}", "",
            f"**Source:** [{src}]({src})" + (f" · **Archived copy:** [Wayback Machine]({meta['archive_url']})" if meta.get("archive_url") else ""), ""]
    rows = [("Source", meta["source"]), ("Date", meta.get("date")), ("Author / channel", meta.get("author")),
            ("Official", meta.get("official")), ("Type", meta.get("type")), ("Original URL", f"[link]({src})" if src else None),
            ("Archived from", meta.get("archived_from")), ("Text origin", meta.get("text_origin")),
            ("People mentioned", ", ".join(PEOPLE[p][0] for p in meta["people"]) or "-"), ("Words", meta["words"])]
    head += ["| Field | Value |", "|---|---|"] + [f"| {k} | {esc(str(v))} |" for k, v in rows if v not in (None, "")]
    path.write_text("\n".join(head) + "\n\n---\n\n" + body.strip() + "\n", encoding="utf-8")
    meta["_body"] = body
    ITEMS.append(meta)


# --- sources (all read from archive/text) ---------------------------------------------------

YT_OFFICIAL = {"KamalKhateb": "yes", "pls48TV": "yes", "mawteni48": "unclear (successor outlet)",
               "QPRESSN": "unclear", "ahrrarr": "no (unofficial re-upload)", "waelawadegy": "no (unofficial re-upload)"}


def fmt_t(sec):
    return f"{sec // 3600:02d}:{sec % 3600 // 60:02d}:{sec % 60:02d}"


def build_youtube():
    for p in glob.glob(str(TEXT / "youtube" / "*" / "*.json")):
        v = json.load(open(p, encoding="utf-8"))
        url = v["url"]
        if v["segments"]:
            body = "\n\n".join(f"**[{fmt_t(t)}]({url}&t={t}s)** {txt}" for t, txt in v["segments"])
            origin = "YouTube Arabic captions (auto-generated unless uploader-provided; unreviewed)"
        else:
            body, origin = "_No captions on YouTube for this video._", "none"
        desc = (v.get("description") or "").strip()
        if desc:
            body = f"**Video description:**\n\n{desc}\n\n---\n\n**Transcript:**\n\n{body}"
        d = v.get("upload_date") or "00000000"
        write_item(f"youtube/{v['handle']}/{d[:4]}/{d}_{v['id']}.md", {
            "source": f"YouTube: {v.get('channel')}", "title": v.get("title"), "date": f"{d[:4]}-{d[4:6]}-{d[6:]}",
            "author": v.get("channel"), "official": YT_OFFICIAL.get(v["handle"], "unclear"), "type": "video transcript",
            "url": url, "archived_from": "live", "text_origin": origin,
            "duration_min": round((v.get("duration") or 0) / 60),
        }, body)


def build_mawteni48():
    for p in read_jsonl(TEXT / "mawteni48.jsonl.gz"):
        d = p["date"][:10]
        write_item(f"mawteni48/{d[:4]}/{d[:7]}/{d}_{p['id']}.md", {
            "source": "Mawteni48 (موطني 48)", "title": p["title"], "date": d, "author": p.get("author"),
            "official": "unclear (successor outlet)", "type": f"article [{p['categories']}]" if p.get("categories") else "article",
            "url": p["url"], "archived_from": "live (WordPress API)", "text_origin": "publisher HTML",
        }, p["text"])


def build_telegram():
    for f in glob.glob(str(TEXT / "telegram" / "*.jsonl")):
        ch = Path(f).stem
        by_month = defaultdict(list)
        for r in read_jsonl(f):
            by_month[(r["date"] or "0000-00")[:7]].append(r)
        for month, posts in by_month.items():
            posts.sort(key=lambda r: r["id"])
            body = "\n\n---\n\n".join(
                f"### [{r['date'][:16].replace('T', ' ') if r['date'] else '?'}]({r['url']})\n\n{r['text'] or '_(media only)_'}"
                + (f"\n\nMedia: " + ", ".join(f"[{i + 1}]({m})" for i, m in enumerate(r["media"])) if r["media"] else "") for r in posts)
            write_item(f"telegram/{ch}/{month[:4]}/{month}.md", {
                "source": f"Telegram: t.me/{ch}", "title": f"t.me/{ch}: {len(posts)} posts, {month}", "date": month,
                "author": ch, "official": "yes" if ch == "kamalkhatib" else "unclear", "type": "telegram posts (month)",
                "url": f"https://t.me/s/{ch}?before={posts[-1]['id'] + 1}", "archived_from": "live (public web preview)",
                "text_origin": "post text",
            }, body)


def url_date(url):
    m = re.search(r"/(20\d\d)[/-](\d\d?)[/-](\d\d?)", url)
    return f"{m[1]}-{int(m[2]):02d}-{int(m[3]):02d}" if m else None


def slug(url, n=120):
    from urllib.parse import unquote, urlsplit
    u = urlsplit(url)
    path = unquote(u.path).strip("/").replace("/", "_") + ("_" + unquote(u.query) if u.query else "")
    return ("".join(c if c.isalnum() or c in "-_." else "_" for c in path)[:n]) or "index"


def build_news():
    for r in read_jsonl(TEXT / "news.jsonl"):
        if len(r["text"] or "") < 200:
            continue
        host = __import__("urllib.parse").parse.urlsplit(r["url"]).netloc.removeprefix("www.")
        write_item(f"news/{host}/{slug(r['url'])}.md", {
            "source": f"Press: {host}", "title": r.get("title"), "date": url_date(r["url"]),
            "author": host, "official": "no (press)", "type": "press article", "url": r["url"],
            "archive_url": r.get("wayback_url"), "archived_from": r["archived_from"], "text_origin": "extracted from HTML",
        }, r["text"])


def build_wayback():
    seen_hash = set()
    for f in glob.glob(str(TEXT / "wayback" / "*.jsonl")):
        domain = Path(f).stem
        for r in read_jsonl(f):
            body = r["text"] or ""
            h = hashlib.sha1(body.encode()).hexdigest()
            if len(body) < 300 or h in seen_hash:  # skip nav/boilerplate and exact duplicates
                continue
            seen_hash.add(h)
            ts = r["timestamp"]
            write_item(f"wayback/{domain}/{ts[:4]}/{ts}_{slug(r['url'], 100)}.md", {
                "source": f"Wayback: {domain}", "title": r.get("title"), "date": f"{ts[:4]}-{ts[4:6]}-{ts[6:8]}",
                "author": domain, "official": "yes (pre-ban official outlet)", "type": "archived web page",
                "url": r["url"], "archive_url": r["wayback_url"].replace("id_/", "/"),
                "archived_from": f"Wayback capture {ts}", "text_origin": "extracted from HTML",
            }, body)


def build_whisper():
    """Speeches without YouTube captions, transcribed in full with whisper.cpp large-v3 (max-context 0)."""
    for f in sorted(glob.glob(str(TEXT / "whisper" / "*.json"))):
        r = json.load(open(f, encoding="utf-8"))
        W = r["words"]
        if not W:
            continue
        url = r["url"]
        paras, cur, t0 = [], [], None
        for w in W:
            t0 = w["start"] if t0 is None else t0
            cur.append(w["text"])
            if w["end"] - t0 >= 60:
                paras.append((int(t0), " ".join(cur))); cur, t0 = [], None
        if cur:
            paras.append((int(t0), " ".join(cur)))
        body = "\n\n".join(f"**[{fmt_t(t)}]({url}&t={t}s)** {txt}" for t, txt in paras)
        d = r.get("date") or "0000-00-00"
        write_item(f"speeches/{r['who']}/{d[:4]}/{d}_{r['id']}.md", {
            "source": f"YouTube (no captions): {r.get('ch')}", "title": r.get("title"), "date": d,
            "author": PEOPLE.get(r["who"], (r["who"],))[0], "official": "unclear", "type": "speech transcript (Whisper)",
            "url": url, "archived_from": "live", "text_origin": r.get("engine", "whisper"),
        }, body)


# --- indexes ----------------------------------------------------------------------------------

def source_link(it):
    if it.get("archive_url"):
        return f"[archived]({it['archive_url']})"
    return f"[original]({it['url']})" if it.get("url") else ""


def md_table(items, root_rel):
    rows = ["| Date | Title | Author / channel | People | Words | Source |", "|---|---|---|---|---|---|"]
    for it in sorted(items, key=lambda x: str(x.get("date")), reverse=True):
        link = Path(it["file"]).relative_to(root_rel).as_posix() if root_rel else it["file"]
        ppl = ", ".join(PEOPLE[p][0] for p in it["people"])
        rows.append(f"| {esc(str(it.get('date')))} | [{esc(it.get('title') or '(untitled)')[:120]}]({link.replace(' ', '%20')}) | {esc(it.get('author'))} | {ppl} | {it['words']} | {source_link(it)} |")
    return "\n".join(rows)


def write_indexes():
    by_dir = defaultdict(list)
    for it in ITEMS:
        d = Path(it["file"]).parent
        while d != Path("."):
            by_dir[d].append(it)
            d = d.parent
    for d, items in by_dir.items():
        subdirs = sorted({Path(i["file"]).relative_to(d).parts[0] for i in items if len(Path(i["file"]).relative_to(d).parts) > 1})
        lines = [f"# {d.as_posix()}", "", f"{len(items)} items."]
        if subdirs:
            lines += ["", "| Folder | Items |", "|---|---|"]
            cnt = Counter(Path(i["file"]).relative_to(d).parts[0] for i in items)
            lines += [f"| [{s}]({s}/) | {cnt[s]} |" for s in subdirs]
        leaf = [i for i in items if Path(i["file"]).parent == d]
        if leaf:
            lines += ["", md_table(leaf, d)]
        (OUT / d / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # people pages: corpus/people/<slug>/<year>.md
    per = defaultdict(lambda: defaultdict(list))
    for it in ITEMS:
        for p in it["people"]:
            y = str(it.get("date") or "")[:4]
            per[p][y if y.isdigit() else "undated"].append(it)
    plines = ["# People", "", "Every item that mentions each person (name match on normalized Arabic text).", "",
              "| Person | Items | By year |", "|---|---|---|"]
    for slug, years in sorted(per.items(), key=lambda kv: -sum(map(len, kv[1].values()))):
        pdir = OUT / "people" / slug
        pdir.mkdir(parents=True, exist_ok=True)
        for y, items in years.items():
            table = re.sub(r"\]\((?!http)", "](../../", md_table(items, None))
            (pdir / f"{y}.md").write_text(f"# {PEOPLE[slug][0]}: {y}\n\n{len(items)} items.\n\n{table}\n", encoding="utf-8")
        ylinks = " · ".join(f"[{y}]({slug}/{y}.md) ({len(years[y])})" for y in sorted(years))
        plines.append(f"| {PEOPLE[slug][0]} | {sum(map(len, years.values()))} | {ylinks} |")
    (OUT / "people" / "README.md").write_text("\n".join(plines) + "\n", encoding="utf-8")

    # top-level map
    src_year = defaultdict(Counter)
    for it in ITEMS:
        src_year[it["file"].split("/")[0]][str(it.get("date") or "?")[:4]] += 1
    years = sorted({y for c in src_year.values() for y in c})
    top = ["# Corpus map", "",
           "Private research corpus. **Do not publish or share** (see the repo README).", "",
           f"**{len(ITEMS)} items**, {sum(i['words'] for i in ITEMS):,} words.", "",
           "- [People](people/README.md): everything that mentions each person, by year",
           "- [index.csv](index.csv): one row per item (for spreadsheets)", "",
           "| Source | " + " | ".join(years) + " | Total |", "|---|" + "---|" * (len(years) + 1)]
    for s, c in sorted(src_year.items()):
        top.append(f"| [{s}]({s}/) | " + " | ".join(str(c.get(y, "")) for y in years) + f" | {sum(c.values())} |")
    (OUT / "README.md").write_text("\n".join(top) + "\n", encoding="utf-8")

    cols = ["file", "source", "date", "title", "author", "official", "type", "url", "archive_url", "archived_from", "text_origin", "people", "words", "duration_min"]
    with open(OUT / "index.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for it in ITEMS:
            w.writerow({**it, "people": ";".join(it["people"])})


def write_db():
    DB.parent.mkdir(exist_ok=True)
    if DB.exists():
        DB.unlink()
    con = sqlite3.connect(DB)
    con.execute("CREATE TABLE items(file TEXT PRIMARY KEY, source, date, title, author, official, type, url, people, words INT)")
    con.execute("CREATE VIRTUAL TABLE fts USING fts5(file UNINDEXED, title, body, tokenize='unicode61 remove_diacritics 2')")
    for it in ITEMS:
        con.execute("INSERT INTO items VALUES(?,?,?,?,?,?,?,?,?,?)", (it["file"], it["source"], str(it.get("date")), it.get("title"),
                    it.get("author"), it.get("official"), it.get("type"), it.get("url"), ";".join(it["people"]), it["words"]))
        con.execute("INSERT INTO fts VALUES(?,?,?)", (it["file"], it.get("title") or "", norm(it["_body"])))
    con.commit()
    con.close()


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    for step in (build_youtube, build_mawteni48, build_telegram, build_news, build_wayback, build_whisper):
        n = len(ITEMS)
        step()
        print(f"{step.__name__}: {len(ITEMS) - n} items", flush=True)
    write_indexes()
    write_db()
    print(f"total {len(ITEMS)} items -> {OUT}, db -> {DB}")


if __name__ == "__main__":
    main()
