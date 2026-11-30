"""Build verbatim speaker turns from a Whisper transcript and a hand-made spec.

spec JSON: {"appearance_id": "...", "video_id": "...", "summary": "...",
            "turns": [{"segs": [first, last], "speaker": "raed-salah", "speaker_evidence": "handoff", "question_ref": 3}, ...],
            "claims": [{"turn": 4, "evidence": "...", "issue": "...", ...}, ...]}
segs are 0-based inclusive indexes into the transcript's "segments". raw_text, start and end are copied from the
transcript so the text can never drift from the ASR output.
Usage: python scripts/make_turns.py spec.json   -> writes research/annotations/<appearance_id>.json
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = json.load(open(sys.argv[1], encoding="utf-8"))
tr = json.load(open(ROOT / "archive" / "text" / "whisper_vast" / f"{spec['video_id']}.json", encoding="utf-8"))
segs = tr["segments"]
turns = []
for i, t in enumerate(spec["turns"], 1):
    a, b = t["segs"]
    turns.append({"turn": i, "start": segs[a]["start"], "end": segs[b]["end"], "speaker": t["speaker"],
                  "speaker_evidence": t.get("speaker_evidence", ""), "question_ref": t.get("question_ref", ""),
                  "segs": [a, b], "raw_text": " ".join(s["text"] for s in segs[a:b + 1]),
                  "corrected_text": "", "review_status": "machine draft"})
out = {"appearance_id": spec["appearance_id"], "source_id": f"YT:{spec['video_id']}",
       "transcript_origin": f"ASR draft: {tr['engine']}", "summary": spec.get("summary", ""),
       "annotator": spec.get("annotator", "Claude (model-assisted draft, no audio)"), "turns": turns, "claims": spec.get("claims", [])}
dest = ROOT / "research" / "annotations" / f"{spec['appearance_id']}.json"
dest.parent.mkdir(parents=True, exist_ok=True)
dest.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
missing = [c for c in out["claims"] if c.get("evidence", "") not in next((t["raw_text"] for t in turns if t["turn"] == c.get("turn")), "")]
print(f"{dest.name}: {len(turns)} turns, {len(out['claims'])} claims, {len(missing)} evidence spans not verbatim")
