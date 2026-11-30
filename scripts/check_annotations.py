"""Validate research/annotations/*.json against the codebook.

Checks: required fields, allowed codes, turn times inside the recording, and that every claim's evidence is an
exact substring of its turn's raw_text (so quotes can always be traced to the transcript).
Usage: python scripts/check_annotations.py   (exit code 1 if any file has errors)
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ISSUES = {"aqsa", "ban-persecution", "knesset", "arab-parties", "self-reliance", "violence-crime", "arab-regimes",
          "gaza-resistance", "identity", "religion-dawa", "eschatology", "other"}
STANCES = {"unqualified", "conditional", "uncertain", "reported", "rejects"}
bad = 0
for p in sorted((ROOT / "research" / "annotations").glob("*.json")):
    errs = []
    try:
        a = json.load(open(p, encoding="utf-8"))
    except json.JSONDecodeError as e:
        print(f"{p.name}: invalid JSON: {e}")
        bad += 1
        continue
    turns = {t.get("turn"): t for t in a.get("turns", [])}
    for k in ("appearance_id", "source_id", "turns", "claims"):
        if k not in a:
            errs.append(f"missing {k}")
    for t in a.get("turns", []):
        if not (isinstance(t.get("start"), (int, float)) and isinstance(t.get("end"), (int, float)) and t["start"] <= t["end"]):
            errs.append(f"turn {t.get('turn')}: bad times")
    for i, c in enumerate(a.get("claims", [])):
        t = turns.get(c.get("turn"))
        if not t:
            errs.append(f"claim {i}: turn {c.get('turn')} not found")
        elif c.get("evidence", "") not in t.get("raw_text", ""):
            errs.append(f"claim {i}: evidence not verbatim in turn {c.get('turn')}")
        if c.get("issue") not in ISSUES:
            errs.append(f"claim {i}: issue {c.get('issue')!r}")
        if c.get("stance") not in STANCES:
            errs.append(f"claim {i}: stance {c.get('stance')!r}")
    subj = sum(1 for t in a.get("turns", []) if t.get("speaker") in ("raed-salah", "kamal-khatib"))
    print(f"{p.name}: {len(turns)} turns ({subj} subject), {len(a.get('claims', []))} claims" + (f" — {len(errs)} errors: {errs[:5]}" if errs else " — ok"))
    bad += bool(errs)
sys.exit(1 if bad else 0)
