#!/bin/bash
# loop.sh N : imports batch N from $W/tN.txt, then keeps going through following batches that are
# pure recipe / blank texts (helpers/rec.py translates them); stops at the first batch needing hand work.
# Env: W = folder with t/v files (default ../w), OUT = where step.sh copies results, PY = python command.
cd "$(dirname "$0")"
W=${W:-../w}; mkdir -p "$W"
export PYTHONIOENCODING=utf-8 PYTHONUTF8=1 PY=${PY:-python}
n=$1
while true; do
  $PY tr.py $n $W/t$n.txt | grep -i "missing\|error"
  r=$(./step.sh $n 2>&1 | head -3); echo "$r" | head -1
  echo "$r" | grep -q "all .* saved" || { echo "$r"; break; }
  n=$((n+1)); $PY view.py $n 2>/dev/null > $W/v$n.txt
  $PY helpers/rec.py $W/v$n.txt > $W/t$n.txt 2> $W/left$n.txt
  nonrec=$(tail -n +2 $W/v$n.txt | grep -Evc '^[0-9,-]*\|Для (изготовления|превращения заготовки|того, чтобы изготовить)')
  if [ -s $W/left$n.txt ] || [ "$nonrec" != 0 ]; then echo "stop at $n: $(head -1 $W/v$n.txt), leftovers $(wc -l < $W/left$n.txt), non-recipe $nonrec"; break; fi
done
