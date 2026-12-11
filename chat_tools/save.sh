#!/bin/bash
# save.sh N : store own pairs of pN.py into acc.json
cd "$(dirname "$0")"; python -c "
import runpy,sys; sys.path.insert(0,'.'); import common
g=runpy.run_path('p$1.py'); common.save(g.get('OWN',[]))"
