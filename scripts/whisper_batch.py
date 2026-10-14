"""Transcribe YouTube videos that have no captions, keeping text only.

For each video: download audio to a temp file, transcribe with whisper.cpp large-v3 (Arabic,
max-context 0 to prevent repetition loops), save word-level text to archive/text/whisper/<id>.json, delete the audio.
Resumable: videos with an existing transcript are skipped.

Usage: python scripts/whisper_batch.py candidates.json
candidates.json: [{"id": "...", "who": "...", "date": "YYYY-MM-DD", "title": "...", "ch": "..."}]
"""
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from common import fail
from textstore import TEXT

OUT = TEXT / "whisper"
MODEL = Path.home() / ".cache" / "hyperframes" / "whisper" / "models" / "ggml-large-v3.bin"


def main(cands_path):
    OUT.mkdir(parents=True, exist_ok=True)
    for c in json.load(open(cands_path, encoding="utf-8")):
        dest = OUT / f"{c['id']}.json"
        if dest.exists():
            continue
        url = f"https://www.youtube.com/watch?v={c['id']}"
        t0 = time.time()
        with tempfile.TemporaryDirectory() as tmp:
            audio = Path(tmp) / "a.m4a"
            r = subprocess.run(["yt-dlp", url, "-f", "bestaudio[ext=m4a]/bestaudio", "-o", str(audio), "-q", "--no-warnings",
                                "--sleep-requests", "1"], capture_output=True, text=True)
            if r.returncode or not audio.exists():
                fail(url, f"audio download failed: {r.stderr[-200:]}", "whisper")
                continue
            wav = Path(tmp) / "a.wav"
            subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(audio), "-ar", "16000", "-ac", "1", str(wav)], check=True)
            # -mc 0: no text context between windows -> prevents Whisper's repetition loops on long audio
            r = subprocess.run(["whisper-cli", "-m", str(MODEL), "-f", str(wav), "-l", "ar", "-mc", "0", "-ml", "1", "-sow",
                                "-oj", "-of", str(Path(tmp) / "out"), "-np"], capture_output=True, text=True)
            oj = Path(tmp) / "out.json"
            if not oj.exists():
                fail(url, f"transcription failed: {r.stderr[-300:]}", "whisper")
                continue
            words = [{"text": x["text"].strip(), "start": x["offsets"]["from"] / 1000, "end": x["offsets"]["to"] / 1000}
                     for x in json.loads(oj.read_text(encoding="utf-8"))["transcription"] if x["text"].strip()]
        rec = {**c, "url": url, "engine": "whisper.cpp large-v3 (ar, max-context 0)", "words": words}
        dest.write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
        print(f"{c['id']} {c['who']} {len(words)} words in {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
