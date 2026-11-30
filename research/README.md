# Public-speech research (interviews, radio, broadcasts)

This folder follows the workflow in the *Public Speech Research Guide*. The question: how did Raed Salah and Kamal Khatib explain issues, justify positions or express uncertainty in comparable public appearances, before and after the ban of 17 Nov 2015? Recordings show what a speaker said to an audience. They do not show private belief.

## Files

| File | What it is | Built by |
|---|---|---|
| [search_log.csv](search_log.csv) | Every search run: catalog, query, date window, hits, new unique finds, notes. Misses are kept. | `scripts/find_youtube.py` plus hand-logged rows |
| [youtube_candidates.json](youtube_candidates.json) | Every YouTube video whose title or channel names a subject, with the queries that found it. Dates and caption status are filled in for the interview-like subset. | `scripts/find_youtube.py` (`--details`) |
| [leads_manual.csv](leads_manual.csv) | Leads from the press, MEMRI, Ashams and the local-corpus scan (`scripts/find_local.py`). | by hand |
| [media_sources.csv](media_sources.csv) | One row per upload, page or article (`source_id`). | `scripts/build_research.py` |
| [appearances.csv](appearances.csv) | One row per broadcast or interview (`appearance_id`). Reposts and articles quoting the same broadcast share one id, so they count once. | `scripts/build_research.py` |
| [coverage.csv](coverage.csv) | Person × year × format × outlet: candidates, distinct appearances, playable audio, minutes transcribed, minutes human-verified, status (`found`, `found but unavailable`, `searched, no hit`). | `scripts/build_research.py` |
| [transcripts/](transcripts/) | Readable Whisper transcripts. Each timestamp links to that moment in the upload. | `scripts/build_research.py` |
| [annotations/](annotations/) | Pilot speaker turns and claims, one JSON per appearance (see [CODEBOOK.md](CODEBOOK.md)). | annotation pass |
| [CODEBOOK.md](CODEBOOK.md) | Fields, issue codes and rules for annotation. | by hand |
| [FINDINGS.md](FINDINGS.md) | What the search found, the pilot's first comparison, and the written prediction. | by hand |

## Transcription

Recordings without captions were transcribed with **faster-whisper large-v3** (Arabic) on a rented GPU (Vast.ai), not on the local machine (`scripts/remote_whisper.py`). Each audio file was deleted on the GPU box as soon as its transcript was written. No audio or video is stored in this repo or on the Mac; only text comes back (`archive/text/whisper_vast/`, git-ignored, rendered into `transcripts/`).

ASR text is a **draft**. Palestinian Arabic pronunciation shows up in the spelling (for example «الكدس» for «القدس»). Names, negation and Quran quotations need a human reviewer before anything is quoted.

## Rebuild

```bash
python scripts/find_youtube.py                 # search pass (resumable; skips logged queries)
python scripts/find_youtube.py --details ids.json
python scripts/build_research.py               # register, coverage, transcripts
python scripts/build_site.py                   # website: docs/index.html (+ site/tracker.html)
```
