#!/bin/zsh
# Second pass: extend Wayback to 2014-2017 and YouTube back to 2014, after the first pass finishes.
cd "$(dirname "$0")/.."
( while pgrep -f "scripts/wayback.py" >/dev/null; do sleep 60; done
  for d in pls48.net qpress.ps iaqsa.com sawt-alhaq.com center-cs.net heraa.net eamaar.org sanad-osra.com alsedeek.com eshraka.com eqraa.com negevlb.org; do
    python3 scripts/wayback.py $d 2014 2017; done ) > logs/run_wayback_2014.log 2>&1 &
( while pgrep -f "scripts/youtube.sh" >/dev/null; do sleep 60; done
  export SINCE=20140101
  for c in https://www.youtube.com/@KamalKhateb https://www.youtube.com/@mawteni48 https://www.youtube.com/user/pls48TV https://www.youtube.com/c/QPRESSN; do
    scripts/youtube.sh $c all; done
  for c in https://www.youtube.com/@ahrrarr https://www.youtube.com/@waelawadegy; do
    scripts/youtube.sh $c names; done ) > logs/run_youtube_2014.log 2>&1 &
wait
