"""Public-speech research sections for the website (imported by build_site.py).

Reads research/appearances.csv, coverage.csv, search_log.csv and research/annotations/*.json and returns the
extra nav buttons, tab sections, CSS and JS that build_site.py splices into the page.
"""
import csv
import html
import json
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
R = ROOT / "research"
REPO = "https://github.com/nawar21/DataGathering"
BLOB = f"{REPO}/blob/main"
esc = html.escape
NAME = {"raed-salah": "Raed Salah", "kamal-khatib": "Kamal Khatib"}
PERIODS = ["P0 pre-ban", "P1 2015-11-17 to 2021", "P2 2022 onward"]
PLABEL = {"P0 pre-ban": "Before the ban", "P1 2015-11-17 to 2021": "Ban to end of 2021", "P2 2022 onward": "2022 onward"}
YEARS = [str(y) for y in range(2014, 2027)]


def rows(name):
    p = R / name
    return list(csv.DictReader(open(p, encoding="utf-8"))) if p.exists() else []


def build(img_prefix, own_counts):
    """own_counts: {(person_slug, year, type): n} from the corpus own-words list (sermons etc.)."""
    apps = rows("appearances.csv")
    cov = rows("coverage.csv")
    log = rows("search_log.csv")
    ann = [json.load(open(p, encoding="utf-8")) for p in sorted((R / "annotations").glob("*.json"))] if (R / "annotations").exists() else []
    app_by_id = {a["appearance_id"]: a for a in apps}

    # ---- appearances data -------------------------------------------------------------------
    data = [[a["appearance_id"], "S" if a["person"] == "raed-salah" else "K", a["date"], a["date_basis"], a["date_flag"],
             PERIODS.index(a["period"]) if a["period"] in PERIODS else 3, a["format"], a["outlet"], a["program"], a["title"],
             a["evidence"], int(a["n_sources"]), int(a["playable_uploads"]), int(float(a["minutes"] or 0)), a["transcript"],
             a["whisper_id"], a["canonical_url"], a["mirror_urls"], a["thumb"], a["found_by"]] for a in apps]
    fmts = sorted({a["format"] for a in apps})
    gap = [a for a in apps if a["period"] == PERIODS[1] and a["format"] in ("TV / video interview", "radio interview", "print interview", "published interview text")]
    n_whisper = sum(1 for a in apps if a["transcript"] == "whisper (GPU)")
    min_whisper = sum(float(a["minutes"] or 0) for a in apps if a["transcript"] == "whisper (GPU)")

    # ---- coverage grid ----------------------------------------------------------------------
    inter = Counter()
    play = Counter()
    for a in apps:
        if a["format"] in ("TV / video interview", "radio interview", "print interview", "published interview text") and a["date"][:4] in YEARS:
            inter[(a["person"], a["date"][:4])] += 1
            play[(a["person"], a["date"][:4])] += 1 if int(a["playable_uploads"]) else 0
    head = "".join(f'<th scope="col">{y}</th>' for y in YEARS)
    grid = []
    for slug, nm in NAME.items():
        grid.append(f'<tr class="grp"><th colspan="{len(YEARS) + 1}" scope="rowgroup">{nm}</th></tr>')
        cells = []
        for y in YEARS:
            n, p = inter[(slug, y)], play[(slug, y)]
            ban = ' ban' if y in ("2015", "2016") else ""
            cells.append(f'<td class="cv{min(4, n) if n else 0}{ban}" title="{nm} {y}: {n} distinct interviews, {p} with playable audio">'
                         + (f'{n}<small>{p}▶</small>' if n else '<span class="miss">searched<br>no hit</span>') + "</td>")
        grid.append(f'<tr><th scope="row">Interviews<small>distinct appearances · ▶ playable</small></th>{"".join(cells)}</tr>')
        for typ, lab in (("sermon", "Sermons"), ("article", "Articles"), ("speech / lecture", "Speeches")):
            cells = "".join(f'<td class="cs">{own_counts.get((slug, y, typ), 0) or "·"}</td>' for y in YEARS)
            grid.append(f'<tr><th scope="row">{lab}<small>in the corpus (own words)</small></th>{cells}</tr>')

    # ---- search log ---------------------------------------------------------------------------
    cat = Counter(r["catalog"] for r in log)
    misses = [r for r in log if str(r["hits"]).strip() in ("0", "0 / 0") or "no hit" in r["notes"] or "unsearched" in r["notes"]]
    log_rows = "".join(
        f'<tr class="{"miss" if r in misses else ""}"><td class="num">{esc(r["search_date"])}</td><td>{esc(r["catalog"])}</td>'
        f'<td dir="auto">{esc(r["query"])}</td><td>{esc(r["date_window"])}</td><td class="num">{esc(str(r["hits"]))}</td>'
        f'<td class="num">{esc(str(r["new_unique"]))}</td><td>{esc(r["notes"])}</td></tr>' for r in log)

    # ---- pilot annotations ----------------------------------------------------------------------
    pilot_cards, stance_tab = [], defaultdict(Counter)
    issue_by = defaultdict(lambda: defaultdict(set))
    prompted = defaultdict(Counter)
    for f in ann:
        a = app_by_id.get(f["appearance_id"], {})
        person = a.get("person", "")
        per = a.get("period", "")
        kind = "Sermons" if a.get("format") == "sermon" else "Interviews"
        claims = f.get("claims", [])
        turns = f.get("turns", [])
        subj_turns = [t for t in turns if t.get("speaker") == person]
        for c in claims:
            if c.get("whose_view", "speaker") != "speaker":
                continue
            stance_tab[(person, kind, per)][c.get("stance", "")] += 1
            issue_by[(person, kind, per)][c.get("issue", "other")].add(f["appearance_id"])
            prompted[(person, kind, per)][c.get("prompted", "")] += 1
        crow = "".join(
            f'<tr><td class="num">{esc(str(c.get("turn", "")))}</td><td><span class="iss">{esc(c.get("issue", ""))}</span></td>'
            f'<td><span class="st st-{esc(c.get("stance", ""))}">{esc(c.get("stance", ""))}</span></td>'
            f'<td>{esc(c.get("position", ""))}<small>Reason: {esc(c.get("reason", ""))}'
            + (f' · Hedge: <span lang="ar" dir="rtl">{esc(c.get("condition_or_uncertainty", ""))}</span>' if c.get("condition_or_uncertainty") else "")
            + (f' · View of: {esc(c.get("whose_view", ""))}' if c.get("whose_view", "speaker") != "speaker" else "")
            + f'</small></td><td lang="ar" dir="rtl" class="ev">«{esc(c.get("evidence", ""))}»</td><td>{esc(c.get("prompted", ""))}</td></tr>'
            for c in claims)
        thumb = a.get("thumb", "")
        tr_link = f'{BLOB}/research/transcripts/{quote(a.get("whisper_id", ""))}.md' if a.get("whisper_id") else ""
        pilot_cards.append(
            f'<details class="pilot"><summary><img src="{esc(thumb)}" alt="" loading="lazy" width="160" height="90">'
            f'<span><b>{esc(NAME.get(person, person))}</b> · {esc(a.get("date", ""))} · {esc(a.get("format", ""))}'
            f'<br><span class="muted">{esc(a.get("outlet", ""))} — {esc(PLABEL.get(per, per))}</span>'
            f'<br><span dir="auto">{esc(a.get("title", "")[:110])}</span>'
            f'<br><span class="pill">{len(turns)} turns · {len(subj_turns)} by the subject · {len(claims)} claims</span></span></summary>'
            f'<div class="pbody"><p class="muted">{esc(f.get("summary", ""))}</p>'
            f'<div class="links"><a href="{esc(a.get("canonical_url", ""))}" target="_blank" rel="noopener">Watch / listen ↗</a>'
            + (f'<a href="{tr_link}" target="_blank" rel="noopener">Full transcript (GitHub)</a>' if tr_link else "")
            + f'<a href="{BLOB}/research/annotations/{quote(f["appearance_id"])}.json" target="_blank" rel="noopener">Annotation file</a></div>'
            f'<div class="scroll"><table class="claims"><thead><tr><th>Turn</th><th>Issue</th><th>Stance</th><th>Position and reason</th>'
            f'<th>Evidence (raw ASR)</th><th>Host prompted</th></tr></thead><tbody>{crow}</tbody></table></div></div></details>')

    comp = []
    kind_of = lambda aid: "Sermons" if app_by_id.get(aid, {}).get("format") == "sermon" else "Interviews"
    for slug, nm in NAME.items():
        for kind in ("Interviews", "Sermons"):
            for p in PERIODS:
                st = stance_tab.get((slug, kind, p), Counter())
                iss = issue_by.get((slug, kind, p), {})
                pr = prompted.get((slug, kind, p), Counter())
                tot = sum(st.values())
                n_app = len({f["appearance_id"] for f in ann if app_by_id.get(f["appearance_id"], {}).get("person") == slug
                             and app_by_id.get(f["appearance_id"], {}).get("period") == p and kind_of(f["appearance_id"]) == kind})
                top = ", ".join(f"{k} ({len(v)})" for k, v in sorted(iss.items(), key=lambda kv: -len(kv[1]))[:6])
                comp.append(f'<tr><th scope="row">{nm}</th><td>{kind}</td><td>{PLABEL[p]}</td><td class="num">{n_app}</td><td class="num">{tot}</td>'
                            f'<td>{esc(top) or "—"}</td><td class="num">' + " · ".join(f"{k} {v}" for k, v in st.most_common()) +
                            f'</td><td class="num">{pr.get("yes", 0)} / {tot}</td></tr>')

    nav = ('<button role="tab" id="t-apps" aria-controls="apps">Appearances</button>'
           '<button role="tab" id="t-coverage" aria-controls="coverage">Coverage &amp; search log</button>'
           '<button role="tab" id="t-pilot" aria-controls="pilot">Pilot annotations</button>')
    overview_cards = (f'<button class="card" data-go="apps"><b>{len(apps):,}</b>Broadcast appearances<span>Interviews, radio, TV and talks found across YouTube, the press and the corpus. '
                      f'{len(gap)} interviews fall in the 2016–2021 gap.</span></button>'
                      f'<button class="card" data-go="coverage"><b>{len(log)}</b>Searches logged<span>Every query run, hits and misses, and a person × year grid of what exists.</span></button>'
                      f'<button class="card" data-go="pilot"><b>{len(ann)}</b>Pilot annotations<span>Speaker turns and claims for a 12-appearance pilot, in draft and not yet reviewed.</span></button>')
    sections = f"""
<section class="tab" id="apps" role="tabpanel" aria-labelledby="t-apps" hidden>
  <div><h2>Broadcast appearances</h2><p class="lede">One card per appearance. Reposts of the same broadcast are grouped under one ID, so the radio original, a YouTube repost and an article quoting it count once. {n_whisper} appearances ({min_whisper / 60:.0f} hours) were transcribed with Whisper on a rented GPU; their transcripts are on GitHub.</p></div>
  <form class="filters" id="af" autocomplete="off">
    <label>Search<input type="search" id="aq" placeholder="title, outlet, programme"></label>
    <label>Person<select id="ap"><option value="">Both</option><option value="S">Raed Salah</option><option value="K">Kamal Khatib</option></select></label>
    <label>Period<select id="apr"><option value="">All periods</option>{''.join(f'<option value="{i}">{PLABEL[p]}</option>' for i, p in enumerate(PERIODS))}</select></label>
    <label>Format<select id="afm"><option value="">All formats</option>{''.join(f'<option>{esc(f)}</option>' for f in fmts)}</select></label>
    <label class="chk"><input type="checkbox" id="atr"> Transcribed only</label>
    <label class="chk"><input type="checkbox" id="anoabout"> Hide items about them</label>
  </form>
  <div class="count" id="acnt" aria-live="polite"></div>
  <div class="agrid" id="agrid"></div>
  <button class="more" id="amore" type="button">Show 60 more</button>
  <p class="note">Dates are the broadcaster's airdate where known. Otherwise they are upload dates, which can be years after the broadcast. Uploads that fall while the speaker was in custody are flagged, because the airdate must be earlier. "About them" items are programmes where others speak about the leaders; they count zero turns for the leaders.</p>
</section>

<section class="tab" id="coverage" role="tabpanel" aria-labelledby="t-coverage" hidden>
  <div><h2>Coverage</h2><p class="lede">What exists per person and year. The interview row counts distinct appearances in the register; the other rows count items already in the corpus. "Searched, no hit" means YouTube, the press and the corpus were all searched for that year and returned nothing. It does not mean the person was silent.</p></div>
  <div class="scroll"><table class="heat cov"><thead><tr><th scope="col" style="text-align:start"></th>{head}</tr></thead><tbody>{''.join(grid)}</tbody></table></div>
  <p class="note">Full sheet with outlet-level rows: <a href="{BLOB}/research/coverage.csv" target="_blank" rel="noopener">coverage.csv</a> · register: <a href="{BLOB}/research/appearances.csv" target="_blank" rel="noopener">appearances.csv</a> and <a href="{BLOB}/research/media_sources.csv" target="_blank" rel="noopener">media_sources.csv</a>.</p>
  <div><h2>Search log</h2><p class="lede">{len(log)} searches across {len(cat)} catalogs. Rows shaded red returned nothing or could not be run; misses are recorded as well as hits.</p></div>
  <div class="scroll"><table class="items log"><thead><tr><th>Date</th><th>Catalog</th><th>Query</th><th>Window</th><th>Hits</th><th>New</th><th>Notes</th></tr></thead><tbody>{log_rows}</tbody></table></div>
</section>

<section class="tab" id="pilot" role="tabpanel" aria-labelledby="t-pilot" hidden>
  <div><h2>Pilot annotations</h2><p class="lede">Twelve appearances: one interview and one sermon per speaker, before the ban, 2016–2021, and 2022 on. Each claim records the issue, the position, the reason the speaker gave, any hedge, and whether the host's question raised it. Interviews are compared with interviews and sermons with sermons. Counts in the table are claims by the speaker himself; claims he only reported are left out. This measures reasoning stated in public. It does not show private belief.</p></div>
  <p class="note warn"><b>Machine draft.</b> Speaker turns were split from raw Whisper text by reading it, without audio, and claims were drafted the same way. Nothing here has been replayed by an Arabic-speaking reviewer yet. Treat quotes as approximate until two reviewers have checked them against the recording (see the <a href="{BLOB}/research/CODEBOOK.md" target="_blank" rel="noopener">codebook</a>).</p>
  <div class="scroll"><table class="items"><thead><tr><th>Person</th><th>Format</th><th>Period</th><th>Appearances</th><th>Claims</th><th>Issues raised (appearances)</th><th>Stances</th><th>Host prompted</th></tr></thead><tbody>{''.join(comp)}</tbody></table></div>
  <p class="note">Each row is a single recording, and annotators capped claims at about 20 per recording, so these are descriptions of 12 appearances, not trends. The write-up, counterexamples, missing-source counts and a prediction fixed before reading the 25 held-out 2016–2021 interviews are in <a href="{BLOB}/research/FINDINGS.md" target="_blank" rel="noopener">FINDINGS.md</a>.</p>
  <div class="pilots">{''.join(pilot_cards) or '<p>Annotations are being produced.</p>'}</div>
</section>
"""
    css = """
section.tab[hidden]{display:none}
.agrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:14px}
.app{background:var(--panel);border:1px solid var(--line);border-radius:6px;overflow:hidden;display:grid;align-content:start}
.app .th{position:relative;aspect-ratio:16/9;background:var(--sunk)}
.app .th img{width:100%;height:100%;object-fit:cover;display:block}
.app .th .who{position:absolute;inset-block-start:8px;inset-inline-start:8px}
.app .th .dur{position:absolute;inset-block-end:8px;inset-inline-end:8px;background:rgba(0,0,0,.75);color:#fff;font:500 11px var(--mono);padding:2px 5px;border-radius:3px}
.app .bd{padding:10px 12px 12px;display:grid;gap:6px;font-size:13.5px}
.app .bd .t{font-size:14px;line-height:1.4;max-height:4.2em;overflow:hidden}
.app .meta2{font:12px var(--mono);color:var(--muted)}
.app .flag2{font-size:12px;color:var(--warn)}
.app .links a{padding:4px 8px;font-size:12.5px}
.cov td{font:13px var(--mono);min-width:52px} .cov td small{display:block;font-size:10.5px;color:inherit;opacity:.8}
.cov th small{display:block;font-weight:400;color:var(--muted);font-size:11.5px}
.cov .cv0{background:var(--noBg);color:var(--no)} .cov .cv1{background:var(--h1)} .cov .cv2{background:var(--h2)} .cov .cv3{background:var(--h3)} .cov .cv4{background:var(--h4);color:var(--hInk)}
.cov .miss{font-size:9.5px;line-height:1.1;display:block} .cov td.cs{color:var(--muted)} .cov td.ban{box-shadow:inset 2px 0 0 var(--no)}
table.log tr.miss td{background:var(--noBg)} table.log td{font-size:13px}
.note.warn{border-color:var(--warn);background:var(--warnBg)}
.pilots{display:grid;gap:10px}
details.pilot{background:var(--panel);border:1px solid var(--line);border-radius:6px}
details.pilot summary{display:flex;gap:14px;padding:12px;cursor:pointer;align-items:flex-start;font-size:14px;list-style:none}
details.pilot summary::-webkit-details-marker{display:none}
details.pilot summary img{border-radius:4px;object-fit:cover;flex:none;background:var(--sunk)}
details.pilot[open] summary{border-bottom:1px solid var(--line)}
.pbody{padding:12px;display:grid;gap:10px}
.pill{display:inline-block;margin-top:4px;font:500 11.5px var(--mono);background:var(--sunk);padding:2px 7px;border-radius:3px;color:var(--muted)}
table.claims td,table.claims th{text-align:start;font-size:13px} table.claims td small{display:block;color:var(--muted);margin-top:3px}
table.claims td.ev{font-size:14px;min-width:240px;max-width:420px}
.iss{font:500 11.5px var(--mono);background:var(--h1);padding:1px 6px;border-radius:3px;white-space:nowrap}
.st{font:500 11.5px var(--mono);padding:1px 6px;border-radius:3px;white-space:nowrap;background:var(--sunk)}
.st-conditional,.st-uncertain{background:var(--warnBg);color:var(--warn)} .st-reported{background:var(--sunk);color:var(--muted)} .st-rejects{background:var(--noBg);color:var(--no)} .st-unqualified{background:var(--okBg);color:var(--ok)}
.person .ph{width:72px;height:72px;border-radius:50%;object-fit:cover;flex:none;background:var(--sunk);border:1px solid var(--line)}
.person .ini{width:72px;height:72px;border-radius:50%;flex:none;display:grid;place-items:center;font:600 22px var(--sans);background:var(--sunk);color:var(--muted);border:1px solid var(--line)}
.person .phw{display:flex;gap:14px;align-items:center} .person .credit{font-size:11px;color:var(--muted)}
"""
    js = """
(function () {
  var A = JSON.parse(document.getElementById('app-data').textContent);
  var BLOB = %s, WHO = {S: 'Salah', K: 'Khatib'}, PL = %s;
  function norm(s) { return (s || '').replace(/[\\u064B-\\u0652\\u0640]/g, '').replace(/[أإآٱ]/g, 'ا').replace(/ى/g, 'ي').replace(/ة/g, 'ه').toLowerCase(); }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]; }); }
  A.forEach(function (a) { a.n = norm(a[9] + ' ' + a[7] + ' ' + a[8]); });
  var q = document.getElementById('aq'), p = document.getElementById('ap'), pr = document.getElementById('apr'), fm = document.getElementById('afm'),
      tr = document.getElementById('atr'), na = document.getElementById('anoabout'), grid = document.getElementById('agrid'),
      cnt = document.getElementById('acnt'), more = document.getElementById('amore'), shown = 60, list = A;
  function render(reset) {
    if (reset) shown = 60;
    var nq = norm(q.value.trim());
    list = A.filter(function (a) {
      return (!p.value || a[1] === p.value) && (pr.value === '' || String(a[5]) === pr.value) && (!fm.value || a[6] === fm.value)
        && (!tr.checked || a[14]) && (!na.checked || a[6].indexOf('about') < 0 && a[6].indexOf('relayed') < 0) && (!nq || a.n.indexOf(nq) > -1);
    }).sort(function (x, y) { return x[2] < y[2] ? 1 : -1; });
    cnt.textContent = list.length.toLocaleString() + ' of ' + A.length.toLocaleString() + ' appearances';
    grid.innerHTML = list.slice(0, shown).map(function (a) {
      var tlink = a[15] ? '<a href="' + BLOB + '/research/transcripts/' + encodeURIComponent(a[15]) + '.md" target="_blank" rel="noopener">Transcript</a>' : '';
      var mir = a[17] ? a[17].split(' ').filter(Boolean).map(function (u, i) { return '<a href="' + esc(u) + '" target="_blank" rel="noopener">Copy ' + (i + 2) + '</a>'; }).join('') : '';
      return '<article class="app"><div class="th">' + (a[18] ? '<img src="' + esc(a[18]) + '" alt="" loading="lazy">' : '')
        + '<span class="who ' + a[1] + '">' + WHO[a[1]] + '</span>' + (a[13] ? '<span class="dur">' + a[13] + ' min</span>' : '') + '</div>'
        + '<div class="bd"><div class="meta2">' + esc(a[2]) + ' · ' + esc(a[3]) + ' · ' + esc(a[0]) + '</div>'
        + '<div><span class="tag">' + esc(a[6]) + '</span>' + (a[14] ? '<span class="tag t-official">' + esc(a[14]) + '</span>' : '') + '</div>'
        + '<div class="t" dir="auto">' + esc(a[9]) + '</div>'
        + '<div class="meta2">' + esc(PL[a[5]] || '') + ' · <bdi>' + esc(a[7]) + '</bdi>' + (a[8] ? ' · <bdi>' + esc(a[8]) + '</bdi>' : '') + '</div>'
        + '<div class="meta2">' + esc(a[10]) + ' · ' + a[11] + ' source' + (a[11] > 1 ? 's' : '') + '</div>'
        + (a[4] ? '<div class="flag2">⚠ ' + esc(a[4]) + '</div>' : '')
        + '<div class="links"><a href="' + esc(a[16]) + '" target="_blank" rel="noopener">Open ↗</a>' + tlink + mir + '</div></div></article>';
    }).join('') || '<p>No appearances match. Clear a filter to see more.</p>';
    more.hidden = list.length <= shown;
  }
  ['input', 'change'].forEach(function (ev) { document.getElementById('af').addEventListener(ev, function () { render(true); }); });
  document.getElementById('af').addEventListener('submit', function (e) { e.preventDefault(); });
  more.addEventListener('click', function () { shown += 60; render(false); });
  render(true);
})();
""" % (json.dumps(BLOB), json.dumps([PLABEL[p] for p in PERIODS] + ["Undated"]))
    data_json = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return {"nav": nav, "sections": sections, "css": css, "js": js, "data": data_json, "cards": overview_cards,
            "n_apps": len(apps), "n_gap": len(gap)}
