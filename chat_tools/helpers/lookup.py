"""Look up how Russian names/phrases were translated before (run from the chat folder).
    python3 helpers/lookup.py grep  'regex' ...   # up to 6 shortest matches per regex
    python3 helpers/lookup.py exact 'name' ...    # exact text -> English ('??' = never translated)
    python3 helpers/lookup.py full  'regex' ...   # 3 shortest full texts that match, with English
Sources: every translated batch (chat_work/batch_*.txt + .en.json) and chat_work/extra_pairs.json.
For English usage counts use: grep -rhoi 'term' translations/ | sort | uniq -c"""
import glob, json, re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent
pairs = {}
for f in sorted(glob.glob(str(HERE / 'chat_work/batch_*.en.json'))):
    n = f.split('_')[-1].split('.')[0]
    try:
        src = open(HERE / f'chat_work/batch_{n}.txt', encoding='utf-8').read()
    except OSError:
        continue
    lines = {}
    for l in src.splitlines():
        m = re.match(r'(\d+)\| (.*)', l)
        if m:
            lines[m.group(1)] = m.group(2)
    for k, v in json.load(open(f, encoding='utf-8')).items():
        if k in lines:
            pairs[lines[k]] = v
pairs.update(json.load(open(HERE / 'chat_work/extra_pairs.json', encoding='utf-8')))
mode, args = sys.argv[1], sys.argv[2:]
for a in args:
    if mode == 'exact':
        print(a, '=', pairs.get(a, '??'))
        continue
    hits = sorted(((k, v) for k, v in pairs.items() if re.search(a, k)), key=lambda x: len(x[0]))
    if mode == 'grep':
        print(a, '=>', [f'{k} = {v}'[:120] for k, v in hits[:6]])
    else:
        for k, v in hits[:3]:
            print(repr(k)[:300], '\n  =>', repr(v)[:400])
