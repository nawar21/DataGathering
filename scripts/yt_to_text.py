"""Convert yt-dlp's temporary .info.json + .vtt files (archive/_tmp/yt) into text records, then delete them.

Usage: python scripts/yt_to_text.py [--watch]   (--watch: repeat every 60s until yt-dlp stops)
"""
import glob
import json
import subprocess
import sys
import time
from pathlib import Path

from textstore import ROOT, save_youtube, youtube_record

TMP = ROOT / "archive" / "_tmp" / "yt"


def convert(min_age=60):
    n = 0
    for p in glob.glob(str(TMP / "*.info.json")):
        if time.time() - Path(p).stat().st_mtime < min_age:  # subtitles may still be downloading
            continue
        info = json.load(open(p, encoding="utf-8"))
        base = p[: -len(".info.json")]
        vtts = glob.glob(glob.escape(base) + ".*vtt")
        if info.get("_type") != "playlist":
            save_youtube(youtube_record(info, open(vtts[0], encoding="utf-8").read() if vtts else ""))
            n += 1
        for f in [p, *vtts]:
            Path(f).unlink(missing_ok=True)
    return n


if __name__ == "__main__":
    if "--watch" in sys.argv:
        while subprocess.run(["pgrep", "-f", "yt-dlp"], capture_output=True).returncode == 0:
            print("converted", convert(), flush=True)
            time.sleep(60)
    print("converted", convert(min_age=0), flush=True)
