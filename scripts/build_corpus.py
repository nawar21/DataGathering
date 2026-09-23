"""Build a readable, browsable text corpus (corpus/) from everything collected in archive/_raw.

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

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "archive" / "_raw"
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


def html_text(h):
    soup = BeautifulSoup(h or "", "html.parser")
    for tag in soup(["script", "style", "iframe", "noscript"]):
        tag.decompose()
    for br in soup.find_all("br"):
        br.replace_with("\n")
    blocks = [b.get_text(" ", strip=True) for b in soup.find_all(["p", "h1", "h2", "h3", "h4", "li", "blockquote"])]
    blocks = [b for b in blocks if b]
    txt = "\n\n".join(blocks) if blocks else soup.get_text("\n", strip=True)
    return re.sub(r"\n{3,}", "\n\n", txt).strip()


def esc(s):
    return (s or "").replace("|", "\\|").replace("\n", " ").strip()


def write_item(rel, meta, body):
    """rel: path under corpus/. meta: dict with at least source,title,date,url."""
    path = OUT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    meta["people"] = people_in(meta.get("title"), body)
    meta["words"] = len(body.split())
    meta["file"] = rel
    head = [f"# {meta.get('title') or '(untitled)'}", ""]
    rows = [("Source", meta["source"]), ("Date", meta.get("date")), ("Author / channel", meta.get("author")),
            ("Official", meta.get("official")), ("Type", meta.get("type")), ("Original URL", meta.get("url")),
            ("Archived from", meta.get("archived_from")), ("Text origin", meta.get("text_origin")),
            ("People mentioned", ", ".join(PEOPLE[p][0] for p in meta["people"]) or "-"), ("Words", meta["words"])]
    head += ["| Field | Value |", "|---|---|"] + [f"| {k} | {esc(str(v))} |" for k, v in rows if v not in (None, "")]
    path.write_text("\n".join(head) + "\n\n---\n\n" + body.strip() + "\n", encoding="utf-8")
    meta["_body"] = body
    ITEMS.append(meta)


# --- sources ----------------------------------------------------------------------------------

YT_OFFICIAL = {"KamalKhateb": "yes", "pls48TV": "yes", "mawteni48": "unclear (successor outlet)",
               "QPRESSN": "unclear", "ahrrarr": "no (unofficial re-upload)", "waelawadegy": "no (unofficial re-upload)"}


def vtt_to_text(path, url):
    """Collapse YouTube rolling auto-captions into timestamped paragraphs (one per ~60s)."""
    lines, cur_t = [], None
    auto = False
    raw = open(path, encoding="utf-8").read()
    for cue in raw.split("\n\n"):
        m = re.search(r"(\d\d):(\d\d):(\d\d)\.\d+ -->", cue)
        if not m:
            continue
        t = int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3])
        for ln in cue.split("\n")[1:]:
            if "<c>" in ln or "</c>" in ln:
                auto = True
                lines.append((t, re.sub(r"<[^>]+>", "", ln).strip()))
            elif not auto and ln.strip() and "-->" not in ln:
                lines.append((t, ln.strip()))
    out, prev, block, block_t = [], None, [], None
    for t, ln in lines:
        if not ln or ln == prev:
            continue
        prev = ln
        if block_t is None:
            block_t = t
        block.append(ln)
        if t - block_t >= 60:
            out.append((block_t, " ".join(block)))
            block, block_t = [], None
    if block:
        out.append((block_t, " ".join(block)))
    fmt = lambda s: f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"
    return "\n\n".join(f"**[{fmt(t)}]({url}&t={t}s)** {txt}" for t, txt in out)


def build_youtube():
    for info_path in glob.glob(str(RAW / "youtube" / "*" / "*.info.json")):
        info = json.load(open(info_path, encoding="utf-8"))
        if info.get("_type") == "playlist":
            continue
        base = info_path[: -len(".info.json")]
        handle = (info.get("uploader_id") or info.get("channel") or "unknown").lstrip("@")
        url = info.get("webpage_url") or f"https://www.youtube.com/watch?v={info['id']}"
        vtts = glob.glob(glob.escape(base) + ".ar*.vtt")
        if vtts:
            body, origin = vtt_to_text(vtts[0], url), "YouTube Arabic captions (auto-generated unless uploader-provided; unreviewed)"
        else:
            body, origin = "_No captions available yet; pending Whisper transcription._", "none yet"
        desc = (info.get("description") or "").strip()
        if desc:
            body = f"**Video description:**\n\n{desc}\n\n---\n\n**Transcript:**\n\n{body}"
        d = info.get("upload_date") or "00000000"
        write_item(f"youtube/{handle}/{d[:4]}/{d}_{info['id']}.md", {
            "source": f"YouTube: {info.get('channel')}", "title": info.get("title"), "date": f"{d[:4]}-{d[4:6]}-{d[6:]}",
            "author": info.get("channel"), "official": YT_OFFICIAL.get(handle, "unclear"), "type": "video (audio archived)",
            "url": url, "archived_from": "live", "text_origin": origin,
            "duration_min": round((info.get("duration") or 0) / 60),
            "audio_file": str(Path(base + ".opus").relative_to(ROOT)) if Path(base + ".opus").exists() else "",
        }, body)


def build_mawteni48():
    seen = set()
    for f in sorted(glob.glob(str(RAW / "mawteni48" / "posts" / "*.json"))):
        for p in json.load(open(f, encoding="utf-8"))["posts"]:
            if p["id"] in seen:
                continue
            seen.add(p["id"])
            title = BeautifulSoup(p["title"]["rendered"], "html.parser").get_text()
            author = p.get("author_name") or (p.get("yoast_head_json") or {}).get("author")
            cats = p.get("category_name") or ""
            if isinstance(cats, list):
                cats = ", ".join(map(str, cats))
            d = p["date"][:10]
            write_item(f"mawteni48/{d[:4]}/{d[:7]}/{d}_{p['id']}.md", {
                "source": "Mawteni48 (موطني 48)", "title": title, "date": d, "author": author,
                "official": "unclear (successor outlet)", "type": f"article [{cats}]" if cats else "article",
                "url": p["link"], "archived_from": "live (WordPress API)", "text_origin": "publisher HTML",
            }, html_text(p["content"]["rendered"]))


def build_telegram():
    for f in glob.glob(str(RAW / "telegram" / "*.jsonl")):
        ch = Path(f).stem
        by_month = defaultdict(list)
        for line in open(f, encoding="utf-8"):
            r = json.loads(line)
            by_month[(r["date"] or "0000-00")[:7]].append(r)
        for month, posts in by_month.items():
            posts.sort(key=lambda r: r["id"])
            body = "\n\n---\n\n".join(
                f"### [{r['date'][:16].replace('T', ' ') if r['date'] else '?'}]({r['url']})\n\n{r['text'] or '_(media only)_'}"
                + (f"\n\nMedia: {', '.join(r['media'])}" if r["media"] else "") for r in posts)
            write_item(f"telegram/{ch}/{month[:4]}/{month}.md", {
                "source": f"Telegram: t.me/{ch}", "title": f"t.me/{ch}: {len(posts)} posts, {month}", "date": month,
                "author": ch, "official": "yes" if ch == "kamalkhatib" else "unclear", "type": "telegram posts (month)",
                "url": f"https://t.me/s/{ch}", "archived_from": "live (public web preview)", "text_origin": "post text",
            }, body)


def extract_main(html_bytes, url):
    try:
        import trafilatura
        t = trafilatura.extract(html_bytes, url=url, include_comments=False, include_tables=True, favor_recall=True)
        if t:
            return t
    except Exception:
        pass
    return html_text(html_bytes.decode("utf-8", "replace") if isinstance(html_bytes, bytes) else html_bytes)


def page_title(html_bytes):
    m = re.search(rb"<title[^>]*>(.*?)</title>", html_bytes, re.S | re.I)
    return BeautifulSoup(m.group(1), "html.parser").get_text().strip() if m else None


def url_date(url):
    m = re.search(r"/(20\d\d)[/-](\d\d?)[/-](\d\d?)", url)
    return f"{m[1]}-{int(m[2]):02d}-{int(m[3]):02d}" if m else None


def build_news():
    for log, arch in [(ROOT / "logs" / "news.csv", "live"), (ROOT / "logs" / "news_wayback.csv", "wayback")]:
        if not log.exists():
            continue
        for r in csv.DictReader(open(log, encoding="utf-8")):
            if not r["local_path"] or r["http_status"] != "200":
                continue
            raw = (ROOT / r["local_path"]).read_bytes()
            body = extract_main(raw, r["url"])
            if len(body) < 200:
                continue
            host = Path(r["local_path"]).parent.name
            write_item(f"news/{host}/{Path(r['local_path']).stem[:120]}.md", {
                "source": f"Press: {host}", "title": page_title(raw), "date": url_date(r["url"]),
                "author": host, "official": "no (press)", "type": "press article", "url": r["url"],
                "archived_from": arch, "text_origin": "extracted from HTML",
            }, body)


def build_wayback():
    seen_hash = set()
    for log in glob.glob(str(ROOT / "logs" / "wayback_*.csv")):
        for r in csv.DictReader(open(log, encoding="utf-8")):
            if "html" not in (r["mimetype"] or ""):
                continue
            p = ROOT / r["local_path"]
            if not p.exists():
                continue
            raw = p.read_bytes()
            body = extract_main(raw, r["original"])
            h = hashlib.sha1(body.encode()).hexdigest()
            if len(body) < 300 or h in seen_hash:  # skip nav/boilerplate and exact duplicates
                continue
            seen_hash.add(h)
            ts = r["timestamp"]
            write_item(f"wayback/{r['domain']}/{ts[:4]}/{p.name[:140]}.md", {
                "source": f"Wayback: {r['domain']}", "title": page_title(raw), "date": f"{ts[:4]}-{ts[4:6]}-{ts[6:8]} (capture)",
                "author": r["domain"], "official": "yes (pre-ban official outlet)", "type": "archived web page",
                "url": r["original"], "archived_from": f"wayback {r['wayback_url']}", "text_origin": "extracted from HTML",
            }, body)


# --- indexes ----------------------------------------------------------------------------------

def md_table(items, root_rel):
    rows = ["| Date | Title | Author / channel | People | Words |", "|---|---|---|---|---|"]
    for it in sorted(items, key=lambda x: str(x.get("date")), reverse=True):
        link = Path(it["file"]).relative_to(root_rel).as_posix() if root_rel else it["file"]
        ppl = ", ".join(PEOPLE[p][0] for p in it["people"])
        rows.append(f"| {esc(str(it.get('date')))} | [{esc(it.get('title') or '(untitled)')[:120]}]({link.replace(' ', '%20')}) | {esc(it.get('author'))} | {ppl} | {it['words']} |")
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

    cols = ["file", "source", "date", "title", "author", "official", "type", "url", "archived_from", "text_origin", "people", "words", "duration_min", "audio_file"]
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
    for step in (build_youtube, build_mawteni48, build_telegram, build_news, build_wayback):
        n = len(ITEMS)
        step()
        print(f"{step.__name__}: {len(ITEMS) - n} items", flush=True)
    write_indexes()
    write_db()
    print(f"total {len(ITEMS)} items -> {OUT}, db -> {DB}")


if __name__ == "__main__":
    main()
