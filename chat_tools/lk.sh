#!/bin/bash
# lk.sh 'regex' ... : quick glossary lookups, 4 hits each
cd "$(dirname "$0")"; export PYTHONIOENCODING=utf-8 PYTHONUTF8=1
for q in "$@"; do python helpers/lookup.py grep "$q" | head -4 | cut -c1-${W:-300}; done
