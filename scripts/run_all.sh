#!/bin/zsh
# Launch all collection streams (each stream is sequential per host to respect rate limits).
cd "$(dirname "$0")/.."
( for d in pls48.net qpress.ps iaqsa.com sawt-alhaq.com center-cs.net heraa.net eamaar.org sanad-osra.com alsedeek.com eshraka.com eqraa.com; do
    python3 scripts/wayback.py $d 2015 2016; done ) > logs/run_wayback.log 2>&1 &
python3 scripts/mawteni48.py > logs/run_mawteni48.log 2>&1 &
python3 scripts/telegram.py kamalkhatib > logs/run_telegram.log 2>&1 &
( for c in https://www.youtube.com/@KamalKhateb https://www.youtube.com/@mawteni48 https://www.youtube.com/user/pls48TV https://www.youtube.com/c/QPRESSN; do
    scripts/youtube.sh $c all; done
  for c in https://www.youtube.com/@ahrrarr https://www.youtube.com/@waelawadegy; do
    scripts/youtube.sh $c names; done ) > logs/run_youtube.log 2>&1 &
wait
