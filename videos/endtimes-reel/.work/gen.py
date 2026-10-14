"""Generate the HyperFrames project (index.html, compositions/*.html, STORYBOARD.md) from .work/reel.json.

Run from the project root: python .work/gen.py
"""
import html
import json
from pathlib import Path

P = Path(__file__).resolve().parent.parent
R = json.loads((P / ".work" / "reel.json").read_text(encoding="utf-8"))
esc = html.escape

W, H = 1920, 1080
INK, PAPER, BRASS, MUTED = "#0F1514", "#ECE6D8", "#C9A24A", "#A9B3AE"
TITLE_D, BAN_D, CONTRAST_D, ELEC_D, END_D = 3.5, 2.0, 3.4, 7.0, 6.0

# ---- timing -----------------------------------------------------------------------------------
clips = R["clips"]                 # pinned on the time rail, chronological
contrast = R.get("contrast", [])   # comparison section after the rail
ALL = clips + contrast
for c in ALL:
    if c.get("kind", "video") == "video":
        c["dur"] = round(c["out"] - c["in"], 2)

seq, t = [], 0.0
seq.append(("title", t, TITLE_D)); t += TITLE_D
for c in clips:
    c["start"] = round(t, 2); seq.append((c["id"], t, c["dur"])); t += c["dur"]
    if c["id"] == R["ban_after"]:
        seq.append(("ban", round(t, 2), BAN_D)); t += BAN_D
if contrast:
    seq.append(("contrast", round(t, 2), CONTRAST_D)); t += CONTRAST_D
    for c in contrast:
        c["start"] = round(t, 2); seq.append((c["id"], t, c["dur"])); t += c["dur"]
seq.append(("election", round(t, 2), ELEC_D)); t += ELEC_D
seq.append(("end", round(t, 2), END_D)); t += END_D
TOTAL = round(t, 2)
start_of = {k: round(s, 2) for k, s, _ in seq}
dur_of = {k: round(d, 2) for k, _, d in seq}

# ---- rail geometry (pre-computed, never measured at tween time) --------------------------------
RAIL_X0, RAIL_W = 96, 1728
Y0, Y1 = 2014.0, 2027.0


def yfrac(date):
    y, m, d = (int(x) for x in date.split("-"))
    return y + (m - 1 + (d - 1) / 31) / 12


def rx(date):
    return round(RAIL_X0 + (yfrac(date) - Y0) / (Y1 - Y0) * RAIL_W, 1)


ELECTIONS = R["elections"]
BAN_DATE = "2015-11-17"

FONT_FACE = """
@font-face { font-family: "Amiri"; src: url("assets/fonts/Amiri-Regular.ttf") format("truetype"); font-weight: 400; font-style: normal; }
@font-face { font-family: "Amiri"; src: url("assets/fonts/Amiri-Bold.ttf") format("truetype"); font-weight: 700; font-style: normal; }
"""

# ================================================================================================
# quote overlay sub-compositions
# ================================================================================================
def quote_html(i, c):
    cid = f"quote-{c['id']}"
    d = c["dur"]
    words = c["words"]  # [{w, s, e}] local seconds
    spans = "".join(f'<span class="w" data-i="{k}">{esc(x["w"])}</span>' for k, x in enumerate(words))
    timings = json.dumps([[round(x["s"], 3), round(x["e"], 3)] for x in words])
    who = R["people"][c["who"]]
    note = f'<div id="{cid}-note" class="note">{esc(c["note"])}</div>' if c.get("note") else ""
    return f"""<!doctype html>
<html>
  <head><meta charset="UTF-8" /></head>
  <body>
    <template>
      <style>{FONT_FACE}
        #root {{ position: absolute; inset: 0; color: {PAPER}; font-family: "IBM Plex Mono", monospace; }}
        #{cid}-scrimb {{ position: absolute; left: 0; right: 0; bottom: 0; height: 520px;
          background: linear-gradient(to top, rgba(15,21,20,0.94) 0%, rgba(15,21,20,0.78) 42%, rgba(15,21,20,0) 100%); }}
        #{cid}-scrimt {{ position: absolute; left: 0; right: 0; top: 0; height: 240px;
          background: linear-gradient(to bottom, rgba(15,21,20,0.82) 0%, rgba(15,21,20,0) 100%); }}
        #{cid}-tag {{ position: absolute; left: 80px; top: 52px; display: flex; align-items: center; gap: 22px; padding: 10px 16px; background: rgba(15,21,20,0.72); }}
        #{cid}-tag .idx {{ font-size: 24px; font-weight: 700; color: {BRASS}; letter-spacing: 0.06em; }}
        #{cid}-tag .rule {{ width: 72px; height: 3px; background: {BRASS}; transform-origin: left center; }}
        #{cid}-tag .theme {{ font-size: 24px; letter-spacing: 0.12em; text-transform: uppercase; color: {PAPER}; }}
        #{cid}-badges {{ position: absolute; right: 96px; top: 60px; display: flex; flex-direction: column; align-items: flex-end; gap: 12px; }}
        .period {{ font-size: 20px; letter-spacing: 0.14em; text-transform: uppercase; padding: 8px 14px; border: 2px solid {PAPER}; color: {PAPER}; background: rgba(15,21,20,0.55); }}
        .note {{ font-size: 20px; letter-spacing: 0.1em; text-transform: uppercase; padding: 8px 14px; background: {BRASS}; color: {INK}; font-weight: 700; }}
        #{cid}-name {{ position: absolute; left: 96px; bottom: 212px; width: 640px; display: flex; flex-direction: column; gap: 10px; }}
        #{cid}-name .ar {{ font-family: "Amiri", serif; font-weight: 700; font-size: 60px; line-height: 1.05; color: {PAPER}; direction: rtl; text-align: left; }}
        #{cid}-name .en {{ font-size: 24px; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; color: {PAPER}; }}
        #{cid}-name .role {{ font-size: 20px; color: {PAPER}; opacity: 0.85; }}
        #{cid}-name .meta {{ font-size: 20px; letter-spacing: 0.04em; color: {MUTED}; }}
        #{cid}-name .src {{ font-size: 20px; letter-spacing: 0.02em; color: {BRASS}; }}
        #{cid}-cap {{ position: absolute; right: 96px; bottom: 212px; max-width: 1060px; direction: rtl; background: rgba(15,21,20,0.82); padding: 10px 30px 14px;
          display: flex; flex-wrap: wrap; justify-content: flex-start; align-items: baseline; column-gap: 20px; row-gap: 4px;
          font-family: "Amiri", serif; font-weight: 700; font-size: 70px; line-height: 1.35; }}
        #{cid}-cap .w {{ display: inline-block; color: rgb(150,157,153); transform-origin: 50% 70%; }}
      </style>
      <div id="root" data-composition-id="{cid}" data-width="{W}" data-height="{H}">
        <div id="{cid}-scrimt"></div>
        <div id="{cid}-scrimb"></div>
        <div id="{cid}-tag"><span class="idx">{i + 1:02d} / {len(ALL):02d}</span><span class="rule"></span><span class="theme">{esc(c["theme"])}</span></div>
        <div id="{cid}-badges"><div class="period">{esc(c["period"])}</div>{note}</div>
        <div id="{cid}-name">
          <div class="ar" lang="ar">{esc(who["ar"])}</div>
          <div class="en">{esc(who["en"])} · {esc(c["date_label"])}</div>
          <div class="role">{esc(who.get("role", ""))}</div>
          <div class="meta">{esc(c["venue"])}</div>
          <div class="src">{esc(c["channel"])} · youtu.be/{esc(c["yt"])} @ {esc(c["src_time"])}</div>
        </div>
        <div id="{cid}-cap" lang="ar">{spans}</div>
      </div>
      <script>
        (function () {{
          const ID = "{cid}";
          const D = {d};
          const T = {timings};
          const tl = gsap.timeline({{ paused: true }});
          // entrances: tag slides from the left edge, rule draws, badges drop, name block wipes, caption rises
          tl.fromTo("#" + ID + "-tag .idx", {{ opacity: 0, x: -24 }}, {{ opacity: 1, x: 0, duration: 0.35, ease: "power3.out" }}, 0.05);
          tl.fromTo("#" + ID + "-tag .rule", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.45, ease: "expo.out" }}, 0.12);
          tl.fromTo("#" + ID + "-tag .theme", {{ opacity: 0, x: -16 }}, {{ opacity: 1, x: 0, duration: 0.4, ease: "power2.out" }}, 0.2);
          tl.fromTo("#" + ID + "-badges > div", {{ opacity: 0, y: -18 }}, {{ opacity: 1, y: 0, duration: 0.4, ease: "back.out(1.6)", stagger: 0.08 }}, 0.15);
          tl.fromTo("#" + ID + "-name", {{ clipPath: "inset(0% 100% 0% 0%)" }}, {{ clipPath: "inset(0% 0% 0% 0%)", duration: 0.55, ease: "power4.out" }}, 0.1);
          tl.fromTo("#" + ID + "-cap", {{ opacity: 0, y: 26 }}, {{ opacity: 1, y: 0, duration: 0.4, ease: "sine.out" }}, 0.0);
          // karaoke: one linear driver, per-word attack/sustain/release envelope (asr-keyword-glow, karaoke variant)
          const words = Array.prototype.slice.call(document.querySelectorAll("#" + ID + "-cap .w"));
          const REST = [150, 157, 153], ACT = [236, 230, 216], ATTACK = 0.12, RELEASE = 0.35, REST_LEVEL = 0.75;
          function env(t, s, e) {{
            if (t < s) return 0;
            if (t < e) return Math.min((t - s) / ATTACK, 1);
            if (t < e + RELEASE) return 1 - ((t - e) / RELEASE) * (1 - REST_LEVEL);
            return REST_LEVEL;
          }}
          function paint(t) {{
            words.forEach(function (el, k) {{
              const a = env(t, T[k][0], T[k][1]);
              const peak = (t >= T[k][0] && t < T[k][1] + RELEASE) ? a : 0;
              el.style.color = "rgb(" + Math.round(REST[0] + (ACT[0] - REST[0]) * a) + "," + Math.round(REST[1] + (ACT[1] - REST[1]) * a) + "," + Math.round(REST[2] + (ACT[2] - REST[2]) * a) + ")";
              el.style.transform = "scale(" + (1 + 0.1 * peak).toFixed(4) + ")";
              el.style.textShadow = "0 0 " + (26 * peak).toFixed(1) + "px rgba(201,162,74," + (0.55 * peak).toFixed(3) + ")";
            }});
          }}
          const drv = {{ t: 0 }};
          tl.fromTo(drv, {{ t: 0 }}, {{ t: D, duration: D, ease: "none", onUpdate: function () {{ paint(drv.t); }} }}, 0);
          // exit: text fades in the last 0.22s (inner nodes only; the framework owns the clip)
          tl.to(["#" + ID + "-tag", "#" + ID + "-badges", "#" + ID + "-name", "#" + ID + "-cap"], {{ opacity: 0, duration: 0.2, ease: "power1.in" }}, D - 0.22);
          window.__timelines[ID] = tl;
        }})();
      </script>
    </template>
  </body>
</html>
"""


# ================================================================================================
# cards
# ================================================================================================
CARD_BG_CSS = f"""
        #root {{ position: absolute; inset: 0; background: {INK}; color: {PAPER}; overflow: hidden; font-family: "IBM Plex Mono", monospace; }}
        .glow {{ position: absolute; width: 1400px; height: 1400px; left: 820px; top: -420px; border-radius: 50%;
          background: radial-gradient(circle, rgba(201,162,74,0.24) 0%, rgba(201,162,74,0.08) 38%, rgba(201,162,74,0) 70%); }}
        .ghost {{ position: absolute; right: -40px; bottom: -150px; width: 1600px; height: 520px; }}
        .ghost::before {{ content: "آخر الزمان"; position: absolute; right: 0; bottom: 0; font-family: "Amiri", serif; font-weight: 700; font-size: 460px;
          line-height: 1; color: rgba(236,230,216,0.10); direction: rtl; white-space: nowrap; }}
        .grid {{ position: absolute; inset: 0;
          background-image: linear-gradient(rgba(236,230,216,0.07) 2px, transparent 2px), linear-gradient(90deg, rgba(236,230,216,0.07) 2px, transparent 2px);
          background-size: 144px 144px; background-position: 96px 72px; }}
        .eyebrow {{ font-size: 24px; letter-spacing: 0.16em; text-transform: uppercase; color: {BRASS}; font-weight: 700; }}
"""


def ambient_js(cid, d):
    return f"""
          tl.fromTo("#{cid}-glow", {{ scale: 0.92, opacity: 0.75 }}, {{ scale: 1.06, opacity: 1, duration: {d / 2:.2f}, ease: "sine.inOut", yoyo: true, repeat: 1 }}, 0);
          tl.fromTo("#{cid}-ghost", {{ x: 40 }}, {{ x: -60, duration: {d:.2f}, ease: "none" }}, 0);
          tl.fromTo("#{cid}-grid", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.6, ease: "power1.out" }}, 0);"""


def card(cid, d, body_css, markup, js):
    return f"""<!doctype html>
<html>
  <head><meta charset="UTF-8" /></head>
  <body>
    <template>
      <style>{FONT_FACE}{CARD_BG_CSS}{body_css}
      </style>
      <div id="root" data-composition-id="{cid}" data-width="{W}" data-height="{H}">
        <div id="{cid}-grid" class="grid"></div>
        <div id="{cid}-glow" class="glow" data-layout-allow-overflow></div>
        <div id="{cid}-ghost" class="ghost" aria-hidden="true" data-layout-allow-overflow></div>
        {markup}
      </div>
      <script>
        (function () {{
          const tl = gsap.timeline({{ paused: true }});{ambient_js(cid, d)}
{js}
          window.__timelines["{cid}"] = tl;
        }})();
      </script>
    </template>
  </body>
</html>
"""


def title_card():
    cid, d = "title", TITLE_D
    css = f"""
        #title-box {{ position: absolute; left: 96px; top: 150px; width: 1500px; display: flex; flex-direction: column; gap: 26px; }}
        #title-box .h {{ font-family: "Amiri", serif; font-weight: 700; font-size: 132px; line-height: 1.0; letter-spacing: -0.02em; color: {PAPER}; }}
        #title-box .h span {{ display: block; }}
        #title-names {{ position: absolute; left: 96px; bottom: 120px; display: flex; flex-direction: column; gap: 14px; }}
        #title-names .ar {{ font-family: "Amiri", serif; font-weight: 700; font-size: 58px; direction: rtl; text-align: left; color: {PAPER}; }}
        #title-names .ar2 {{ font-family: "Amiri", serif; font-weight: 400; font-size: 40px; direction: rtl; text-align: left; color: {MUTED}; }}
        #title-names .en {{ font-size: 24px; letter-spacing: 0.12em; text-transform: uppercase; color: {MUTED}; }}
        #title-rule {{ position: absolute; left: 96px; bottom: 330px; width: 1728px; height: 3px; background: {BRASS}; transform-origin: left center; }}
"""
    markup = f"""<div id="title-box"><div class="eyebrow">Research compilation · unaltered footage</div>
          <div class="h"><span id="title-l1">The end times,</span><span id="title-l2">in their own words</span></div></div>
        <div id="title-rule"></div>
        <div id="title-names"><div class="ar" lang="ar">رائد صلاح · كمال خطيب</div>
          <div class="ar2" lang="ar">{esc(R["title_others_ar"])}</div>
          <div class="en">{esc(R["title_en"])} · {len(ALL)} excerpts</div></div>"""
    js = """
          tl.fromTo("#title-box .eyebrow", { opacity: 0, x: -30 }, { opacity: 1, x: 0, duration: 0.45, ease: "power3.out" }, 0.15);
          tl.fromTo("#title-l1", { opacity: 0, y: 60 }, { opacity: 1, y: 0, duration: 0.7, ease: "expo.out" }, 0.25);
          tl.fromTo("#title-l2", { opacity: 0, y: 60 }, { opacity: 1, y: 0, duration: 0.7, ease: "expo.out" }, 0.42);
          tl.fromTo("#title-rule", { scaleX: 0 }, { scaleX: 1, duration: 0.9, ease: "power4.inOut" }, 0.6);
          tl.fromTo("#title-names .ar", { opacity: 0, x: 40 }, { opacity: 1, x: 0, duration: 0.55, ease: "back.out(1.4)" }, 0.95);
          tl.fromTo("#title-names .ar2", { opacity: 0, x: 30 }, { opacity: 1, x: 0, duration: 0.5, ease: "power2.out" }, 1.1);
          tl.fromTo("#title-names .en", { opacity: 0 }, { opacity: 1, duration: 0.5, ease: "sine.out" }, 1.3);
          tl.to(["#title-box", "#title-names", "#title-rule"], { opacity: 0, duration: 0.25, ease: "power1.in" }, """ + f"{d - 0.27:.2f}" + ");"
    return card(cid, d, css, markup, js)


def ban_card():
    cid, d = "ban", BAN_D
    css = f"""
        #ban-box {{ position: absolute; left: 96px; top: 210px; display: flex; flex-direction: column; gap: 20px; }}
        #ban-date {{ font-size: 150px; font-weight: 700; letter-spacing: -0.02em; color: {BRASS}; line-height: 1; }}
        #ban-en {{ font-family: "Amiri", serif; font-weight: 700; font-size: 84px; line-height: 1.05; color: {PAPER}; }}
        #ban-ar {{ font-family: "Amiri", serif; font-weight: 400; font-size: 52px; direction: rtl; text-align: left; color: {MUTED}; }}
"""
    markup = """<div id="ban-box"><div class="eyebrow">Event</div><div id="ban-date">17·11·2015</div>
          <div id="ban-en">Northern Branch outlawed</div><div id="ban-ar" lang="ar">حظر الحركة الإسلامية – الشق الشمالي</div></div>"""
    js = """
          tl.fromTo("#ban-box .eyebrow", { opacity: 0 }, { opacity: 1, duration: 0.3, ease: "power1.out" }, 0.05);
          tl.fromTo("#ban-date", { opacity: 0, scale: 1.18 }, { opacity: 1, scale: 1, duration: 0.45, ease: "power4.out", transformOrigin: "0% 50%" }, 0.08);
          tl.fromTo("#ban-en", { opacity: 0, y: 30 }, { opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }, 0.3);
          tl.fromTo("#ban-ar", { opacity: 0, x: 30 }, { opacity: 1, x: 0, duration: 0.45, ease: "sine.out" }, 0.45);
          tl.to("#ban-box", { opacity: 0, duration: 0.2, ease: "power1.in" }, """ + f"{d - 0.22:.2f}" + ");"
    return card(cid, d, css, markup, js)


def election_card():
    cid, d = "election", ELEC_D
    E = R["election_stats"]
    MAXP = 30.0
    rows, js_bars = [], []
    for gi, g in enumerate(E):
        bars = []
        for bi, b in enumerate(g["bars"]):
            k = f"{gi}{bi}"
            bars.append(f"""<div class="row"><div class="lab">{esc(b["label"])}</div>
              <div class="track"><div id="election-fill-{k}" class="fill {'acc' if bi == 0 else ''}" style="width:{b['pct'] / MAXP * 100:.1f}%"></div></div>
              <div class="pct">{b['pct']}%</div><div class="n">n = {b['n']:,}</div></div>""")
            js_bars.append(f'tl.fromTo("#election-fill-{k}", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.8, ease: "power3.out" }}, {0.55 + gi * 0.45 + bi * 0.15:.2f});')
        rows.append(f"""<div class="grp" id="election-g{gi}"><div class="who"><span class="ar" lang="ar">{esc(g['ar'])}</span><span class="en">{esc(g['en'])}</span></div>{''.join(bars)}</div>""")
    css = f"""
        #election-h {{ position: absolute; left: 96px; top: 80px; width: 1500px; display: flex; flex-direction: column; gap: 16px; }}
        #election-h .h {{ font-family: "Amiri", serif; font-weight: 700; font-size: 76px; line-height: 1.05; color: {PAPER}; }}
        #election-grid {{ position: absolute; left: 96px; top: 300px; width: 1728px; display: flex; flex-direction: column; gap: 40px; }}
        .grp {{ display: flex; flex-direction: column; gap: 14px; }}
        .who {{ display: flex; align-items: baseline; gap: 22px; }}
        .who .ar {{ font-family: "Amiri", serif; font-weight: 700; font-size: 48px; direction: rtl; color: {PAPER}; }}
        .who .en {{ font-size: 22px; letter-spacing: 0.12em; text-transform: uppercase; color: {MUTED}; }}
        .row {{ display: grid; grid-template-columns: 470px 860px 130px 200px; align-items: center; column-gap: 22px; height: 52px; }}
        .lab {{ font-size: 24px; color: {PAPER}; }}
        .track {{ height: 30px; background: rgba(236,230,216,0.12); }}
        .fill {{ height: 100%; background: {MUTED}; transform-origin: left center; }}
        .fill.acc {{ background: {BRASS}; }}
        .pct {{ font-size: 40px; line-height: 1; font-weight: 700; color: {PAPER}; font-variant-numeric: tabular-nums; }}
        .n {{ font-size: 20px; color: {MUTED}; font-variant-numeric: tabular-nums; }}
        #election-verdict {{ position: absolute; left: 96px; bottom: 150px; width: 1728px; font-family: "Amiri", serif; font-weight: 700; font-size: 44px; line-height: 1.2; color: {BRASS}; white-space: nowrap; }}
        #election-foot {{ position: absolute; left: 96px; bottom: 82px; width: 1728px; font-size: 20px; color: {MUTED}; }}
"""
    markup = f"""<div id="election-h"><div class="eyebrow">Election timing</div><div class="h">{esc(R['election_q'])}</div></div>
        <div id="election-grid">{''.join(rows)}</div>
        <div id="election-verdict">{esc(R['election_verdict'])}</div>
        <div id="election-foot">{esc(R['election_foot'])}</div>"""
    js = f"""
          tl.fromTo("#election-h .eyebrow", {{ opacity: 0, x: -30 }}, {{ opacity: 1, x: 0, duration: 0.4, ease: "power3.out" }}, 0.05);
          tl.fromTo("#election-h .h", {{ opacity: 0, y: 34 }}, {{ opacity: 1, y: 0, duration: 0.6, ease: "expo.out" }}, 0.12);
          tl.fromTo("#election-g0", {{ opacity: 0, x: -40 }}, {{ opacity: 1, x: 0, duration: 0.45, ease: "power2.out" }}, 0.4);
          tl.fromTo("#election-g1", {{ opacity: 0, x: -40 }}, {{ opacity: 1, x: 0, duration: 0.45, ease: "power2.out" }}, 0.85);
          {chr(10).join('          ' + j for j in js_bars)}
          tl.fromTo("#election-verdict", {{ opacity: 0, y: 20 }}, {{ opacity: 1, y: 0, duration: 0.5, ease: "back.out(1.5)" }}, 1.9);
          tl.fromTo("#election-foot", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.5, ease: "sine.out" }}, 2.2);
          tl.to(["#election-h", "#election-grid", "#election-verdict", "#election-foot"], {{ opacity: 0, duration: 0.22, ease: "power1.in" }}, {d - 0.24:.2f});"""
    return card(cid, d, css, markup, js)


def end_card():
    cid, d = "end", END_D
    srcs = "".join(f'<div class="s"><b>{i + 1:02d}</b> {esc(c["date_label"])} · ' + (f'youtu.be/{esc(c["yt"])} @ {esc(c["src_time"])}' if c.get("kind", "video") == "video" else esc(c["short_url"])) + '</div>' for i, c in enumerate(ALL))
    css = f"""
        #end-l {{ position: absolute; left: 96px; top: 96px; width: 900px; display: flex; flex-direction: column; gap: 22px; }}
        #end-l .h {{ font-family: "Amiri", serif; font-weight: 700; font-size: 84px; line-height: 1.0; color: {PAPER}; }}
        #end-l p {{ font-size: 24px; line-height: 1.5; color: {PAPER}; }}
        #end-r {{ position: absolute; left: 1080px; top: 110px; width: 744px; display: flex; flex-direction: column; gap: 9px; }}
        #end-r .s {{ font-size: 19px; color: {MUTED}; font-variant-numeric: tabular-nums; }}
        #end-r .s b {{ color: {BRASS}; margin-right: 10px; }}
        #end-stamp {{ position: absolute; left: 96px; bottom: 90px; font-size: 22px; letter-spacing: 0.14em; text-transform: uppercase; color: {INK}; background: {BRASS}; padding: 10px 16px; font-weight: 700; }}
"""
    markup = f"""<div id="end-l"><div class="eyebrow">Method</div><div class="h">How this was made</div>
          {''.join(f'<p>{esc(p)}</p>' for p in R['method'])}</div>
        <div id="end-r"><div class="eyebrow">Sources</div>{srcs}</div>
        <div id="end-stamp">Private research compilation · not for distribution</div>"""
    js = f"""
          tl.fromTo("#end-l > *", {{ opacity: 0, y: 24 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out", stagger: 0.1 }}, 0.05);
          tl.fromTo("#end-r > *", {{ opacity: 0, x: 24 }}, {{ opacity: 1, x: 0, duration: 0.35, ease: "power2.out", stagger: 0.05 }}, 0.3);
          tl.fromTo("#end-stamp", {{ opacity: 0, scale: 0.9 }}, {{ opacity: 1, scale: 1, duration: 0.4, ease: "back.out(1.7)", transformOrigin: "0% 50%" }}, 0.9);"""
    return card(cid, d, css, markup, js)


def textcard_html(i, c):
    """A written quote (column / article): full card, words appear in reading order, rail stays on top."""
    cid, d = f"quote-{c['id']}", c["dur"]
    who = R["people"][c["who"]]
    words = c["text"].split()
    words[0], words[-1] = "«" + words[0], words[-1] + "»"
    spans = "".join(f'<span class="w">{esc(w)}</span>' for w in words)
    css = f"""
        #{cid}-tag {{ position: absolute; left: 96px; top: 64px; display: flex; align-items: center; gap: 22px; }}
        #{cid}-tag .idx {{ font-size: 24px; font-weight: 700; color: {BRASS}; letter-spacing: 0.06em; }}
        #{cid}-tag .rule {{ width: 72px; height: 3px; background: {BRASS}; transform-origin: left center; }}
        #{cid}-tag .theme {{ font-size: 24px; letter-spacing: 0.12em; text-transform: uppercase; color: {PAPER}; }}
        #{cid}-badges {{ position: absolute; right: 96px; top: 60px; display: flex; flex-direction: column; align-items: flex-end; gap: 12px; }}
        #{cid}-badges .period {{ font-size: 20px; letter-spacing: 0.14em; text-transform: uppercase; padding: 8px 14px; border: 2px solid {PAPER}; color: {PAPER}; }}
        #{cid}-badges .note {{ font-size: 20px; letter-spacing: 0.1em; text-transform: uppercase; padding: 8px 14px; background: {BRASS}; color: {INK}; font-weight: 700; }}
        #{cid}-q {{ position: absolute; right: 96px; top: 200px; width: 1560px; direction: rtl; display: flex; flex-wrap: wrap; column-gap: 18px; row-gap: 2px;
          font-family: "Amiri", serif; font-weight: 700; font-size: 66px; line-height: 1.38; color: {PAPER}; }}
        #{cid}-q .w {{ display: inline-block; }}
        #{cid}-name {{ position: absolute; left: 96px; bottom: 212px; width: 900px; display: flex; flex-direction: column; gap: 10px; }}
        #{cid}-name .ar {{ font-family: "Amiri", serif; font-weight: 700; font-size: 56px; line-height: 1.05; color: {PAPER}; direction: rtl; text-align: left; }}
        #{cid}-name .en {{ font-size: 24px; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; color: {PAPER}; }}
        #{cid}-name .role {{ font-size: 20px; color: {PAPER}; opacity: 0.85; }}
        #{cid}-name .meta {{ font-size: 20px; color: {MUTED}; }}
        #{cid}-name .src {{ font-size: 20px; color: {BRASS}; }}
"""
    note = f'<div class="note">{esc(c["note"])}</div>' if c.get("note") else ""
    markup = f"""<div id="{cid}-tag"><span class="idx">{i + 1:02d} / {len(ALL):02d}</span><span class="rule"></span><span class="theme">{esc(c["theme"])}</span></div>
        <div id="{cid}-badges"><div class="period">{esc(c["period"])}</div>{note}</div>
        <div id="{cid}-q" lang="ar">{spans}</div>
        <div id="{cid}-name"><div class="ar" lang="ar">{esc(who["ar"])}</div>
          <div class="en">{esc(who["en"])} · {esc(c["date_label"])}</div><div class="role">{esc(who.get("role", ""))}</div>
          <div class="meta">{esc(c["venue"])}</div><div class="src">{esc(c["short_url"])}</div></div>"""
    step = min(0.12, (d - 1.6) / max(len(words), 1))
    js = f"""
          tl.fromTo("#{cid}-tag .idx", {{ opacity: 0, x: -24 }}, {{ opacity: 1, x: 0, duration: 0.35, ease: "power3.out" }}, 0.05);
          tl.fromTo("#{cid}-tag .rule", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.45, ease: "expo.out" }}, 0.12);
          tl.fromTo("#{cid}-tag .theme", {{ opacity: 0, x: -16 }}, {{ opacity: 1, x: 0, duration: 0.4, ease: "power2.out" }}, 0.2);
          tl.fromTo("#{cid}-badges > div", {{ opacity: 0, y: -18 }}, {{ opacity: 1, y: 0, duration: 0.4, ease: "back.out(1.6)", stagger: 0.08 }}, 0.15);
          tl.fromTo("#{cid}-q .w", {{ opacity: 0.12, y: 14 }}, {{ opacity: 1, y: 0, duration: 0.3, ease: "power2.out", stagger: {step:.3f} }}, 0.3);
          tl.fromTo("#{cid}-name", {{ clipPath: "inset(0% 100% 0% 0%)" }}, {{ clipPath: "inset(0% 0% 0% 0%)", duration: 0.55, ease: "power4.out" }}, 0.4);
          tl.to(["#{cid}-tag", "#{cid}-badges", "#{cid}-q", "#{cid}-name"], {{ opacity: 0, duration: 0.2, ease: "power1.in" }}, {d - 0.22:.2f});"""
    return card(cid, d, css, markup, js)


def contrast_card():
    cid, d = "contrast", CONTRAST_D
    K = R["contrast_head"]
    css = f"""
        #contrast-box {{ position: absolute; left: 96px; top: 230px; width: 1600px; display: flex; flex-direction: column; gap: 26px; }}
        #contrast-h {{ font-family: "Amiri", serif; font-weight: 700; font-size: 96px; line-height: 1.02; color: {PAPER}; }}
        #contrast-ar {{ font-family: "Amiri", serif; font-weight: 400; font-size: 46px; direction: rtl; text-align: left; color: {MUTED}; }}
        #contrast-p {{ font-size: 28px; line-height: 1.45; color: {PAPER}; max-width: 1500px; }}
"""
    markup = f"""<div id="contrast-box"><div class="eyebrow">Comparison</div><div id="contrast-h">{esc(K["h"])}</div>
          <div id="contrast-ar" lang="ar">{esc(K["ar"])}</div><div id="contrast-p">{esc(K["p"])}</div></div>"""
    js = f"""
          tl.fromTo("#contrast-box .eyebrow", {{ opacity: 0, x: -30 }}, {{ opacity: 1, x: 0, duration: 0.4, ease: "power3.out" }}, 0.05);
          tl.fromTo("#contrast-h", {{ opacity: 0, y: 50 }}, {{ opacity: 1, y: 0, duration: 0.6, ease: "expo.out" }}, 0.12);
          tl.fromTo("#contrast-ar", {{ opacity: 0, x: 30 }}, {{ opacity: 1, x: 0, duration: 0.5, ease: "back.out(1.4)" }}, 0.4);
          tl.fromTo("#contrast-p", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.5, ease: "sine.out" }}, 0.7);
          tl.to("#contrast-box", {{ opacity: 0, duration: 0.2, ease: "power1.in" }}, {d - 0.22:.2f});"""
    return card(cid, d, css, markup, js)


# ================================================================================================
# index.html
# ================================================================================================
def index_html():
    vids, hosts = [], []
    z = 1
    for c in [x for x in ALL if x.get("kind", "video") == "video"]:
        s, d = c["start"], c["dur"]
        lane = json.dumps({"version": 1, "lanes": [{"target": "volume", "points": [
            {"t": 0, "v": 0}, {"t": 0.06, "v": 1}, {"t": round(d - 0.08, 3), "v": 1}, {"t": d, "v": 0}]}]})
        vids.append(f"""      <video id="v-{c['id']}" class="clip vid" src="assets/clips/{c['id']}.mp4" data-start="{s}" data-duration="{d}"
        data-media-start="{c['media_start']}" data-track-index="0" playsinline data-has-audio="true" data-volume="1"
        data-automation='{lane}' style="object-position: {c.get('pos', '50% 40%')}; {('transform: scale(' + str(c['zoom'][0]) + '); transform-origin: ' + c['zoom'][1] + ';') if c.get('zoom') else ''} z-index: {z}"></video>""")
        z += 1
    for c in ALL:
        hosts.append(f"""      <div id="h-quote-{c['id']}" data-composition-id="quote-{c['id']}" data-composition-src="compositions/quote-{c['id']}.html"
        data-start="{c['start']}" data-duration="{c['dur']}" data-track-index="2" data-width="{W}" data-height="{H}" style="z-index: 20"></div>""")
    for k in ("title", "ban", "election", "end") + (("contrast",) if contrast else ()):
        hosts.append(f"""      <div id="h-{k}" data-composition-id="{k}" data-composition-src="compositions/{k}.html"
        data-start="{start_of[k]}" data-duration="{dur_of[k]}" data-track-index="1" data-width="{W}" data-height="{H}" style="z-index: 15"></div>""")

    # rail: its own sub-composition (local time = global time - rail_start)
    rail_start = start_of[clips[0]["id"]]
    rail_end = start_of["contrast"] if contrast else start_of["election"]
    rd = round(rail_end - rail_start, 2)
    L = lambda g: round(g - rail_start, 2)
    years = "".join(f'<div class="yr" style="left:{(y - Y0) / (Y1 - Y0) * RAIL_W:.1f}px"><i></i><span>{y}</span></div>' for y in range(2014, 2027))
    elec = "".join(f'<div class="el" style="left:{rx(e) - RAIL_X0:.1f}px"></div>' for e in ELECTIONS)
    ban = f'<div class="banmk" style="left:{rx(BAN_DATE) - RAIL_X0:.1f}px"><span>BAN</span></div>'
    labels = "".join(f'<div id="rail-lab-{c["id"]}" class="dl" style="left:{rx(c["date"]) - RAIL_X0:.1f}px">{esc(c["date_label"])}</div>' for c in clips)
    labels += f'<div id="rail-lab-ban" class="dl" style="left:{rx(BAN_DATE) - RAIL_X0:.1f}px">17 Nov 2015</div>'
    mjs = []
    first = clips[0]
    mjs.append('tl.fromTo("#rail-in", { opacity: 0, y: 20 }, { opacity: 1, y: 0, duration: 0.5, ease: "power3.out" }, 0);')
    mjs.append(f'tl.fromTo("#rail-mk", {{ x: {rx(first["date"]) - RAIL_X0 - 60:.1f} }}, {{ x: {rx(first["date"]) - RAIL_X0:.1f}, duration: 0.6, ease: "power3.out" }}, 0);')
    stops = []
    for c in clips:
        stops.append((c["start"], c["dur"], rx(c["date"]) - RAIL_X0, f"#rail-lab-{c['id']}"))
        if c["id"] == R["ban_after"]:
            stops.append((start_of["ban"], BAN_D, rx(BAN_DATE) - RAIL_X0, "#rail-lab-ban"))
    prev_x = None
    for st, d, x, lab in stops:
        if prev_x is not None:
            mjs.append(f'tl.fromTo("#rail-mk", {{ x: {prev_x:.1f} }}, {{ x: {x:.1f}, duration: 0.55, ease: "power3.inOut", immediateRender: false }}, {L(st):.2f});')
        mjs.append(f'tl.fromTo("{lab}", {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.3, ease: "power2.out", immediateRender: false }}, {L(st) + 0.25:.2f});')
        mjs.append(f'tl.to("{lab}", {{ opacity: 0, duration: 0.18, ease: "power1.in" }}, {L(st) + d - 0.2:.2f});')
        prev_x = x
    mjs.append(f'tl.fromTo("#rail-dot", {{ scale: 1 }}, {{ scale: 1.35, duration: 0.7, ease: "sine.inOut", yoyo: true, repeat: {int(rd / 1.4)} }}, 0);')
    mjs.append(f'tl.fromTo("#rail-ban", {{ opacity: 0.8 }}, {{ opacity: 1, duration: 0.3, ease: "power1.out" }}, {L(start_of["ban"]):.2f});')
    mjs.append(f'tl.to("#rail-in", {{ opacity: 0, duration: 0.3, ease: "power1.in" }}, {rd - 0.32:.2f});')
    ban = ban.replace('class="banmk"', 'id="rail-ban" class="banmk"')
    global RAIL_HTML
    RAIL_HTML = f"""<!doctype html>
<html>
  <head><meta charset="UTF-8" /></head>
  <body>
    <template>
      <style>
        #root {{ position: absolute; inset: 0; font-family: "IBM Plex Mono", monospace; color: {PAPER}; }}
        #rail-box {{ position: absolute; left: {RAIL_X0}px; width: {RAIL_W}px; bottom: 76px; height: 112px; }}
        #rail-in {{ position: absolute; inset: 0; }}
        #rail-line {{ position: absolute; left: 0; right: 0; bottom: 44px; height: 3px; background: rgba(236,230,216,0.6); }}
        .yr {{ position: absolute; bottom: 0; width: 0; }}
        .yr i {{ position: absolute; left: -1px; bottom: 36px; width: 2px; height: 18px; background: rgba(236,230,216,0.6); }}
        .yr span {{ position: absolute; left: 6px; bottom: 0; font-size: 20px; color: {MUTED}; font-variant-numeric: tabular-nums; }}
        .el {{ position: absolute; bottom: 38px; width: 14px; height: 14px; margin-left: -7px; background: {PAPER}; transform: rotate(45deg); }}
        .banmk {{ position: absolute; bottom: 30px; width: 4px; margin-left: -2px; height: 46px; background: {BRASS}; }}
        .banmk span {{ position: absolute; right: 10px; bottom: -30px; font-size: 18px; font-weight: 700; letter-spacing: 0.1em; color: {BRASS}; }}
        #rail-mk {{ position: absolute; left: 0; bottom: 45px; width: 0; height: 0; }}
        #rail-dot {{ position: absolute; left: -10px; top: -10px; width: 20px; height: 20px; border-radius: 50%; background: {BRASS}; box-shadow: 0 0 0 5px rgba(201,162,74,0.3); }}
        .dl {{ position: absolute; bottom: 64px; margin-left: -110px; width: 220px; text-align: center; font-size: 20px; font-weight: 700; letter-spacing: 0.06em; color: {BRASS}; opacity: 0; }}
        #rail-legend {{ position: absolute; right: 0; bottom: -40px; font-size: 18px; letter-spacing: 0.08em; color: {MUTED}; text-transform: uppercase; }}
        #rail-legend b {{ display: inline-block; width: 12px; height: 12px; background: {PAPER}; transform: rotate(45deg); margin-right: 10px; }}
      </style>
      <div id="root" data-composition-id="rail" data-width="{W}" data-height="{H}">
        <div id="rail-box"><div id="rail-in">
          <div id="rail-line"></div>{years}{elec}{ban}
          <div id="rail-legend"><b></b>Knesset / municipal election</div>
          {labels}
          <div id="rail-mk"><div id="rail-dot"></div></div>
        </div></div>
      </div>
      <script>
        (function () {{
          const tl = gsap.timeline({{ paused: true }});
          {chr(10).join('          ' + m for m in mjs)}
          window.__timelines["rail"] = tl;
        }})();
      </script>
    </template>
  </body>
</html>
"""
    hosts.append(f"""      <div id="h-rail" data-composition-id="rail" data-composition-src="compositions/rail.html"
        data-start="{rail_start}" data-duration="{rd}" data-track-index="3" data-width="{W}" data-height="{H}" style="z-index: 40"></div>""")

    return f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={W}, height={H}" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
    <style>
      {FONT_FACE}
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: {W}px; height: {H}px; overflow: hidden; background: {INK}; }}
      #root {{ position: relative; width: 100%; height: 100%; background: {INK}; font-family: "IBM Plex Mono", monospace; color: {PAPER}; }}
      .vid {{ position: absolute; left: 0; top: 0; width: {W}px; height: {H}px; object-fit: cover; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{TOTAL}" data-width="{W}" data-height="{H}">
{chr(10).join(vids)}
{chr(10).join(hosts)}
    </div>
    <script>
      const tl = gsap.timeline({{ paused: true }});
      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
"""


def storyboard():
    lines = ["---", "status: building", "mode: autonomous", f"message: \"{R['message']}\"", "aspect: 1920x1080", "length: 60s", "---", ""]
    n = 1
    for k, s, d in seq:
        if k in ("title", "ban", "election", "end", "contrast"):
            src, cite = f"compositions/{k}.html", "rules: ambient-glow-bloom, sine-wave-loop" + (", stat-bars-and-fills" if k == "election" else "")
            beat = {"title": "Title: The end times, in their own words", "ban": "Event card: 17 Nov 2015 ban", "contrast": "Comparison: other leaders, other register",
                    "election": "Election timing data card", "end": "Method and sources"}[k]
        else:
            c = next(x for x in ALL if x["id"] == k)
            src, cite = f"compositions/quote-{k}.html", ("rules: ambient-glow-bloom (text card)" if c.get("kind") == "text" else "rules: asr-keyword-glow (karaoke)")
            beat = f"{R['people'][c['who']]['en']} {c['date']} — {c['theme']}: " + (c["text"] if c.get("kind") == "text" else " ".join(w["w"] for w in c["words"]))
        lines += [f"## Frame {n}", "status: built", f"src: {src}", f"start: {s:.2f}", f"duration: {d:.2f}", f"cite: {cite}", f"beat: {beat}", ""]
        n += 1
    return "\n".join(lines)


(P / "compositions").mkdir(exist_ok=True)
for i, c in enumerate(ALL):
    html_ = quote_html(i, c) if c.get("kind", "video") == "video" else textcard_html(i, c)
    (P / "compositions" / f"quote-{c['id']}.html").write_text(html_, encoding="utf-8")
if contrast:
    (P / "compositions" / "contrast.html").write_text(contrast_card(), encoding="utf-8")
(P / "compositions" / "title.html").write_text(title_card(), encoding="utf-8")
(P / "compositions" / "ban.html").write_text(ban_card(), encoding="utf-8")
(P / "compositions" / "election.html").write_text(election_card(), encoding="utf-8")
(P / "compositions" / "end.html").write_text(end_card(), encoding="utf-8")
(P / "index.html").write_text(index_html(), encoding="utf-8")
(P / "compositions" / "rail.html").write_text(RAIL_HTML, encoding="utf-8")
(P / "STORYBOARD.md").write_text(storyboard(), encoding="utf-8")
print("timeline:")
for k, s, d in seq:
    print(f"  {k:9s} {s:6.2f} → {s + d:6.2f}  ({d:.2f}s)")
