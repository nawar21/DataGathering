"""Runs ON a rented GPU box (Vast.ai), not on the Mac. Transcribe a list of recordings to text, keeping no media.

For each job: fetch audio (yt-dlp, or an already-uploaded file in ./inbox/<id>.*), transcribe with faster-whisper
large-v3 (Arabic, VAD on), write out/<id>.json with time-aligned segments, then delete the audio immediately.
Usage on the box: python3 remote_whisper.py jobs.json
jobs.json: [{"id": "<video id>", "url": "https://www.youtube.com/watch?v=..."}]
"""
import json
import subprocess
import sys
import time
from pathlib import Path

from faster_whisper import BatchedInferencePipeline, WhisperModel

OUT, INBOX, TMP = Path("out"), Path("inbox"), Path("tmp")
for p in (OUT, INBOX, TMP):
    p.mkdir(exist_ok=True)
model = BatchedInferencePipeline(WhisperModel("large-v3", device="cuda", compute_type="float16"))
ENGINE = "faster-whisper large-v3 batched (ar, float16, VAD on, beam 5, word timestamps)"


def resegment(words, gap=0.6, longest=12.0):
    """Batched decoding returns ~30 s chunks; re-cut at pauses so speaker changes can be located."""
    out, cur = [], []
    for w in words:
        if cur and (w.start - cur[-1].end > gap or w.end - cur[0].start > longest):
            out.append(cur)
            cur = []
        cur.append(w)
    if cur:
        out.append(cur)
    return [{"start": round(c[0].start, 2), "end": round(c[-1].end, 2), "text": "".join(w.word for w in c).strip()} for c in out]

for job in json.load(open(sys.argv[1])):
    vid, dest = job["id"], OUT / f"{job['id']}.json"
    if dest.exists():
        continue
    t0 = time.time()
    audio = next(INBOX.glob(f"{vid}.*"), None)
    if audio is None:
        r = subprocess.run(["yt-dlp", job["url"], "-f", "bestaudio", "-o", str(TMP / f"{vid}.%(ext)s"), "-q", "--no-warnings"],
                           capture_output=True, text=True)
        audio = next(TMP.glob(f"{vid}.*"), None)
        if r.returncode or audio is None:
            print(f"FAIL {vid} download: {r.stderr[-300:]}", flush=True)
            continue
    try:
        raw, info = model.transcribe(str(audio), language="ar", beam_size=5, batch_size=16, word_timestamps=True)
        segs = resegment(w for s in raw for w in (s.words or []))
    finally:
        audio.unlink(missing_ok=True)  # never keep media
    dest.write_text(json.dumps({**job, "engine": ENGINE, "duration": round(info.duration, 1), "segments": segs},
                               ensure_ascii=False), encoding="utf-8")
    print(f"OK {vid} {info.duration / 60:.0f} min audio, {len(segs)} segments, {time.time() - t0:.0f}s", flush=True)
