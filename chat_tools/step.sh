#!/bin/bash
# step.sh N : import batch N, copy results for the device, make the next batch and show it
set -e
cd /home/claude/jugger_translate/chat
N=$(printf "%04d" $1)
python3 chatwork.py import chat_work/batch_$N.en.json
O=/mnt/user-data/outputs/_translation
cp translations/batch_$N.json $O/translations/ && cp glossary.json $O/glossary.json && cp chat_work/open.json $O/open.json 2>/dev/null || true
python3 chatwork.py next >/dev/null
NEXT=$(ls chat_work/batch_*.txt | sort | tail -1)
echo "== next: $NEXT"
sed -n '1p;4,2000p' $NEXT

mkdir -p "$O/chat_tools"; cp autofill.py manual.py seq.py tr.py view.py step.sh chat_work/extra_pairs.json chat_work/plural_extra.json /mnt/user-data/outputs/_translation/chat_tools/ 2>/dev/null
