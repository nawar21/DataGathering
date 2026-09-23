"""Generate site/tracker.html: a coverage tracker (counts only, no content) linking into the private GitHub repo.

Run after build_corpus.py. Reads corpus/index.csv and collection logs.
"""
import csv
import glob
import html
import json
import math
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = "https://github.com/nawar21/DataGathering"
TREE, BLOB = f"{REPO}/tree/main/corpus", f"{REPO}/blob/main/corpus"
YEARS = [str(y) for y in range(2014, 2027)]

from build_corpus import PEOPLE  # noqa: E402

rows = list(csv.DictReader(open(ROOT / "corpus" / "index.csv", encoding="utf-8")))

# stream = folder that holds year subfolders
LABELS = {"mawteni48": "Mawteni48 articles", "news": "Press articles"}
grid = defaultdict(Counter)
words = Counter()
for r in rows:
    parts = r["file"].split("/")
    stream = parts[0] if parts[0] in ("mawteni48", "news") else "/".join(parts[:2])
    y = (r["date"] or "")[:4]
    grid[stream][y if y in YEARS else "undated"] += 1
    words[stream] += int(r["words"] or 0)


def label(stream):
    if stream in LABELS:
        return LABELS[stream]
    kind, name = stream.split("/", 1)
    return {"youtube": "YouTube", "telegram": "Telegram", "wayback": "Wayback"}[kind] + " · " + name


GROUP = {"mawteni48": "Successor outlet", "youtube": "Video transcripts", "telegram": "Social", "wayback": "Pre-ban official sites", "news": "Press"}
order = sorted(grid, key=lambda s: (list(GROUP).index(s.split("/")[0]), -sum(grid[s].values())))
peak = max(c for s in grid for y, c in grid[s].items() if y in YEARS) or 1

people = defaultdict(Counter)
for r in rows:
    for p in filter(None, r["people"].split(";")):
        y = (r["date"] or "")[:4]
        people[p][y if y in YEARS else "undated"] += 1


def cell(stream, y, n):
    if not n:
        return '<td class="c0"><span class="sr">0</span></td>'
    lvl = 1 + min(4, int(4 * math.log1p(n) / math.log1p(peak)))
    href = f"{TREE}/{stream}/{y}" if stream != "news" else f"{TREE}/news"
    return f'<td class="c{lvl}"><a href="{href}" target="_blank" rel="noopener" title="{label(stream)}, {y}: {n:,} items">{n:,}</a></td>'


def pcell(slug, y, n):
    if not n:
        return '<td class="c0"><span class="sr">0</span></td>'
    pk = max(people[slug].values())
    lvl = 1 + min(4, int(4 * math.log1p(n) / math.log1p(max(pk, 1))))
    return f'<td class="c{lvl}"><a href="{BLOB}/people/{slug}/{y}.md" target="_blank" rel="noopener" title="{PEOPLE[slug][0]}, {y}: {n} items">{n}</a></td>'


# collection status from logs
def lines(p):
    try:
        return sum(1 for _ in open(p, encoding="utf-8"))
    except OSError:
        return 0


status = []
for log in sorted(glob.glob(str(ROOT / "logs" / "wayback_*.csv"))):
    status.append(("Wayback · " + Path(log).stem.removeprefix("wayback_"), f"{max(lines(log) - 1, 0):,} pages fetched"))
yt = len(glob.glob(str(ROOT / "archive" / "text" / "youtube" / "*" / "*.json")))
status.append(("YouTube captions", f"{yt:,} videos converted"))
status.append(("Telegram · kamalkhatib", f"{lines(ROOT / 'archive/text/telegram/kamalkhatib.jsonl'):,} posts"))
failed = max(lines(ROOT / "failed.csv") - 1, 0)

total = len(rows)
total_words = sum(words.values())
stamp = time.strftime("%d %b %Y, %H:%M")

head_years = "".join(f"<th scope=col>{y}</th>" for y in YEARS)
src_rows, last_group = [], None
for s in order:
    g = GROUP[s.split("/")[0]]
    if g != last_group:
        src_rows.append(f'<tr class="grp"><th colspan="{len(YEARS) + 3}" scope=rowgroup>{g}</th></tr>')
        last_group = g
    tot = sum(grid[s].values())
    src_rows.append(f'<tr><th scope=row><a href="{TREE}/{s}" target="_blank" rel="noopener">{html.escape(label(s))}</a></th>'
                    + "".join(cell(s, y, grid[s].get(y, 0)) for y in YEARS)
                    + f'<td class="tot">{tot:,}</td><td class="tot muted">{words[s] / 1e6:.1f}M</td></tr>')

ppl_rows = []
for slug in sorted(people, key=lambda k: -sum(people[k].values())):
    name, _ = PEOPLE[slug]
    tier = "primary" if slug in ("raed-salah", "kamal-khatib") else "secondary"
    ppl_rows.append(f'<tr class="{tier}"><th scope=row><a href="{TREE}/people/{slug}" target="_blank" rel="noopener" lang="ar" dir="rtl">{name}</a></th>'
                    + "".join(pcell(slug, y, people[slug].get(y, 0)) for y in YEARS)
                    + f'<td class="tot">{sum(people[slug].values()):,}</td></tr>')

stat_html = "".join(f"<li><span>{html.escape(a)}</span><b>{html.escape(b)}</b></li>" for a, b in status)

page = f"""<title>Leadership Discourse Corpus</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Arabic:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap">
<style>
:root{{--ground:#F3F5F4;--panel:#FFFFFF;--ink:#16211F;--muted:#5B6966;--line:#D5DDDA;--accent:#0E5E63;
--h1:#DCEBEA;--h2:#A9D0CE;--h3:#6DAFAD;--h4:#2E8386;--h5:#0E5E63;--hInk:#FFFFFF;--prim:#FBEFD9;
--sans:"IBM Plex Sans Arabic",system-ui,-apple-system,"Segoe UI",sans-serif;--mono:"IBM Plex Mono",ui-monospace,Menlo,monospace}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{color-scheme:dark;--ground:#0F1514;--panel:#161E1D;--ink:#E3ECEA;--muted:#93A4A0;--line:#2A3634;--accent:#6CC3C6;
--h1:#18302F;--h2:#1D4A4A;--h3:#256A6B;--h4:#2F8C8E;--h5:#4DB3B6;--hInk:#0F1514;--prim:#2A2417}}}}
:root[data-theme="dark"]{{color-scheme:dark;--ground:#0F1514;--panel:#161E1D;--ink:#E3ECEA;--muted:#93A4A0;--line:#2A3634;--accent:#6CC3C6;
--h1:#18302F;--h2:#1D4A4A;--h3:#256A6B;--h4:#2F8C8E;--h5:#4DB3B6;--hInk:#0F1514;--prim:#2A2417}}
body{{background:var(--ground);color:var(--ink);font-family:var(--sans);font-size:15px;line-height:1.55}}
.wrap{{max-width:1180px;margin:0 auto;padding-inline:20px;padding-block:32px 56px;display:grid;gap:36px}}
header{{display:grid;gap:10px}}
.eyebrow{{font:500 12px/1 var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}}
h1{{font-size:clamp(26px,4vw,38px);line-height:1.15;margin:0;font-weight:600;text-wrap:balance}}
h2{{font-size:19px;margin:0 0 4px;font-weight:600}}
p{{margin:0;max-width:68ch;color:var(--muted)}}
a{{color:var(--accent)}} a:focus-visible{{outline:2px solid var(--accent);outline-offset:2px}}
.figs{{display:flex;flex-wrap:wrap;gap:28px 44px;padding-block:6px}}
.figs div{{display:grid}} .figs b{{font:500 28px/1.1 var(--mono);font-variant-numeric:tabular-nums}} .figs span{{font-size:13px;color:var(--muted)}}
.note{{border-inline-start:3px solid var(--accent);padding:10px 14px;background:var(--panel);font-size:14px;color:var(--ink);max-width:none}}
.scroll{{overflow-x:auto;background:var(--panel);border:1px solid var(--line);border-radius:6px}}
table{{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}}
th,td{{padding:6px 8px;text-align:center;border-bottom:1px solid var(--line);white-space:nowrap}}
thead th{{font:500 12px var(--mono);color:var(--muted);position:sticky;top:0;background:var(--panel)}}
tbody th{{text-align:start;font-weight:500;font-size:14px}} tbody th a{{color:var(--ink);text-decoration:none}} tbody th a:hover{{color:var(--accent);text-decoration:underline}}
tr.grp th{{text-align:start;font:500 11px var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--muted);padding-top:14px;background:var(--panel)}}
td{{font:13px var(--mono);min-width:44px}} td a{{color:inherit;text-decoration:none;display:block}} td a:hover{{text-decoration:underline}}
.c0{{color:var(--line)}} .c0::after{{content:"·"}} .c1{{background:var(--h1)}} .c2{{background:var(--h2)}} .c3{{background:var(--h3)}}
.c4{{background:var(--h4);color:var(--hInk)}} .c5{{background:var(--h5);color:var(--hInk)}}
.tot{{font-weight:500}} .muted{{color:var(--muted)}}
tr.primary th{{background:var(--prim)}}
.sr{{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}}
.cols{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:28px}}
ul.status{{list-style:none;margin:0;padding:0;display:grid}}
ul.status li{{display:flex;justify-content:space-between;gap:16px;padding:7px 0;border-bottom:1px solid var(--line);font-size:14px}}
ul.status b{{font:500 13px var(--mono)}}
.links{{display:flex;flex-wrap:wrap;gap:10px}}
.links a{{border:1px solid var(--line);background:var(--panel);padding:8px 12px;border-radius:4px;text-decoration:none;font-size:14px}}
.links a:hover{{border-color:var(--accent)}}
footer{{font-size:13px;color:var(--muted)}}
</style>
<div class="wrap">
<header>
  <div class="eyebrow">Private research corpus · updated {stamp}</div>
  <h1>Leadership Discourse Corpus, 2014–2026</h1>
  <p>Coverage of the text collected on the Northern Branch leadership: Mawteni48 articles, video transcripts, Telegram posts, pre-ban official sites recovered from the Wayback Machine, and press coverage. Every number links to that slice of the corpus on GitHub, where each item links back to its original source.</p>
  <div class="figs">
    <div><b>{total:,}</b><span>items</span></div>
    <div><b>{total_words / 1e6:.1f}M</b><span>words</span></div>
    <div><b>{len(grid)}</b><span>streams</span></div>
    <div><b>{len(people)}</b><span>people tracked</span></div>
  </div>
  <p class="note">Links open the <b>private</b> GitHub repo, and only accounts with access can see the contents. This page carries counts only, no text.</p>
</header>

<section>
  <h2>Items by source and year</h2>
  <p>Shading is on a log scale. Select a number to open that year's folder.</p>
  <div class="scroll" style="margin-top:12px"><table>
    <thead><tr><th scope=col style="text-align:start">Source</th>{head_years}<th scope=col>Total</th><th scope=col>Words</th></tr></thead>
    <tbody>{''.join(src_rows)}</tbody></table></div>
</section>

<section>
  <h2>Mentions by person and year</h2>
  <p>Items whose text names the person (normalized Arabic match). Primary subjects are highlighted. Select a number for the list of items, with source links.</p>
  <div class="scroll" style="margin-top:12px"><table>
    <thead><tr><th scope=col style="text-align:start">Person</th>{head_years}<th scope=col>Total</th></tr></thead>
    <tbody>{''.join(ppl_rows)}</tbody></table></div>
</section>

<div class="cols">
  <section>
    <h2>Collection status</h2>
    <p>Text-only collection is still running; the counts refresh at each rebuild.</p>
    <ul class="status" style="margin-top:10px">{stat_html}<li><span>Logged failures (login-only platforms, blocked pages)</span><b>{failed:,}</b></li></ul>
  </section>
  <section>
    <h2>Open in GitHub</h2>
    <p>Start points in the repository.</p>
    <div class="links" style="margin-top:12px">
      <a href="{BLOB}/README.md" target="_blank" rel="noopener">Corpus map</a>
      <a href="{BLOB}/people/README.md" target="_blank" rel="noopener">People index</a>
      <a href="{TREE}/youtube" target="_blank" rel="noopener">Video transcripts</a>
      <a href="{TREE}/mawteni48" target="_blank" rel="noopener">Mawteni48</a>
      <a href="{TREE}/wayback" target="_blank" rel="noopener">Pre-ban sites</a>
      <a href="{BLOB}/index.csv" target="_blank" rel="noopener">index.csv</a>
      <a href="{REPO}/blob/main/sources.csv" target="_blank" rel="noopener">sources.csv</a>
      <a href="{REPO}/blob/main/people.csv" target="_blank" rel="noopener">people.csv</a>
    </div>
  </section>
</div>
<footer>Snapshot of <code>corpus/index.csv</code>, generated by <code>scripts/build_tracker.py</code>.</footer>
</div>
"""
out = ROOT / "site" / "tracker.html"
out.parent.mkdir(exist_ok=True)
out.write_text(page, encoding="utf-8")
print(out, f"{len(page) / 1024:.0f} KB")
