"""Pre-fill an open batch's t-file with translations of near-identical texts already done
(same text except trailing spaces / line breaks). Prints which numbers were filled."""
import sys, json, re
sys.argv_saved = sys.argv[:]
import chatwork as cw
N = sys.argv[1].zfill(4); out = sys.argv[2]
units = cw.load_units(); done = cw.load_translations()
tail = re.compile(r'((?:\s|\\r|\\n)*)$')
def split(t):
    m = tail.search(t); return t[:m.start()], t[m.start():]
idx = {}
for u in units.values():
    if u['tier'] != 3 or not u['done'] or u['multi']: continue
    ru, sid, _ = u['members'][0]
    en = done.get(sid)
    if not en: continue
    core, _ = split(ru.replace('\r', '\\r').replace('\n', '\\n'))
    idx.setdefault(core, en)
op = cw.read_open()[N]
lines = []
for k, uid in op.items():
    u = units[uid]; ru = u['text'].replace('\r', '\\r').replace('\n', '\\n')
    core, suf = split(ru)
    hit = idx.get(core)
    if hit is None:
        import difflib
        for c, e in idx.items():
            if abs(len(c) - len(core)) < 40 and c[:100] == core[:100] \
               and difflib.SequenceMatcher(None, c, core, autojunk=False).ratio() > 0.995:
                hit = e; break
    if hit is not None:
        en = hit.replace('\r', '\\r').replace('\n', '\\n')
        en_core, _ = split(en)
        lines.append(f"{k}|{en_core}{suf}")
open(out, 'w', encoding='utf-8').write('\n'.join(lines) + ('\n' if lines else ''))
print('filled', [l.split('|')[0] for l in lines], 'of', list(op))
