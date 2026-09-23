#!/bin/zsh
# Text-only collection, 2014 onward. Each stream is sequential per host to respect rate limits.
# Nothing but text is kept (archive/text). Rebuild the readable corpus afterwards: python3 scripts/build_corpus.py
cd "$(dirname "$0")/.."
( for d in pls48.net qpress.ps iaqsa.com sawt-alhaq.com center-cs.net heraa.net eamaar.org sanad-osra.com alsedeek.com eshraka.com eqraa.com negevlb.org; do
    python3 scripts/wayback.py $d 2014 2017; done ) > logs/run_wayback.log 2>&1 &
python3 scripts/telegram.py kamalkhatib > logs/run_telegram.log 2>&1 &
( export SINCE=20140101
  for c in https://www.youtube.com/@KamalKhateb https://www.youtube.com/@mawteni48 https://www.youtube.com/user/pls48TV https://www.youtube.com/c/QPRESSN; do
    scripts/youtube.sh $c all; done
  for c in https://www.youtube.com/@ahrrarr https://www.youtube.com/@waelawadegy; do
    scripts/youtube.sh $c names; done ) > logs/run_youtube.log 2>&1 &
( sleep 120; python3 scripts/yt_to_text.py --watch ) > logs/run_yt_to_text.log 2>&1 &
wait
python3 scripts/yt_to_text.py
