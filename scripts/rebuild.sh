#!/bin/zsh
# Rebuild everything derived from the text store, in order:
#   corpus/ (readable text + indexes) -> analysis/ (end-times scan) -> corpus/own-words + site/tracker.html
cd "$(dirname "$0")/.."
PY=${PY:-/Users/nawarsgier/miniconda3/bin/python3}
$PY scripts/build_corpus.py && $PY scripts/esch_scan.py | tail -1 && $PY scripts/build_site.py
