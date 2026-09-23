"""Text-only storage: every collector converts what it fetches to text immediately and keeps no media/HTML.

Layout (archive/text/, git-ignored, small):
  youtube/<channel>/<date>_<id>.json   slim metadata + transcript segments [[seconds, text], ...]
  mawteni48.jsonl.gz                   one post per line (text only)
  wayback/<domain>.jsonl               one archived page per line (text only)
  news.jsonl                           one press page per line (text only)
  telegram/<channel>.jsonl             one post per line (written by telegram.py)
"""
import gzip
import json
import re
from pathlib import Path

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
TEXT = ROOT / "archive" / "text"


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


def extract_main(raw, url=None):
    """Main article text from an HTML page (trafilatura, falling back to paragraph extraction)."""
    try:
        import trafilatura
        t = trafilatura.extract(raw, url=url, include_comments=False, include_tables=True, favor_recall=True)
        if t:
            return t
    except Exception:
        pass
    return html_text(raw.decode("utf-8", "replace") if isinstance(raw, bytes) else raw)


def page_title(raw):
    if isinstance(raw, str):
        raw = raw.encode("utf-8", "replace")
    m = re.search(rb"<title[^>]*>(.*?)</title>", raw, re.S | re.I)
    return BeautifulSoup(m.group(1), "html.parser").get_text().strip() if m else None


def vtt_segments(vtt):
    """YouTube captions (rolling auto-captions or plain) -> [[seconds, text], ...] grouped per ~60s."""
    lines, auto = [], False
    for cue in vtt.split("\n\n"):
        m = re.search(r"(\d\d):(\d\d):(\d\d)\.\d+ -->", cue)
        if not m:
            continue
        t = int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3])
        for ln in cue.split("\n")[1:]:
            if "<c>" in ln or "</c>" in ln:
                auto = True
                lines.append((t, re.sub(r"<[^>]+>", "", ln).strip()))
            elif not auto and ln.strip() and "-->" not in ln:
                lines.append((t, re.sub(r"<[^>]+>", "", ln).strip()))
    out, prev, block, block_t = [], None, [], None
    for t, ln in lines:
        if not ln or ln == prev:
            continue
        prev = ln
        block_t = t if block_t is None else block_t
        block.append(ln)
        if t - block_t >= 60:
            out.append([block_t, " ".join(block)])
            block, block_t = [], None
    if block:
        out.append([block_t, " ".join(block)])
    return out


def youtube_record(info, vtt_text):
    return {
        "id": info["id"], "title": info.get("title"), "channel": info.get("channel"),
        "handle": (info.get("uploader_id") or info.get("channel") or "unknown").lstrip("@"),
        "upload_date": info.get("upload_date"), "duration": info.get("duration"),
        "url": info.get("webpage_url") or f"https://www.youtube.com/watch?v={info['id']}",
        "description": info.get("description"),
        "segments": vtt_segments(vtt_text) if vtt_text else [],
    }


def save_youtube(rec):
    d = TEXT / "youtube" / rec["handle"]
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{rec['upload_date'] or '00000000'}_{rec['id']}.json").write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")


def append_jsonl(path, rec):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    op = gzip.open if path.suffix == ".gz" else open
    with op(path, "at", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def read_jsonl(path):
    path = Path(path)
    if not path.exists():
        return
    op = gzip.open if path.suffix == ".gz" else open
    with op(path, "rt", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)
