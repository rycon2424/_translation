"""Template batches: apply an ordered phrase table, then look up names left between tags.
    python helpers/phr.py vN.txt pairs.py [keys] > tN.txt     (leftovers with Cyrillic -> stderr)
pairs.py defines P = [(russian, english), ...] (plain replace, in order) and optionally
RX = [(regex, replacement), ...]. keys: e.g. 1,3-5 (default: all lines).
After the table, any text between > and < that is still Russian is looked up exactly in earlier
translations (same sources as lookup.py)."""
import glob, json, re, sys, runpy
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent.parent
pairs = {}
for f in sorted(glob.glob(str(HERE / "chat_work/batch_*.en.json"))):
    n = f.split("_")[-1].split(".")[0]
    try:
        src = open(HERE / f"chat_work/batch_{n}.txt", encoding="utf-8").read()
    except OSError:
        continue
    lines = {}
    for l in src.splitlines():
        m = re.match(r"(\d+)\| (.*)", l)
        if m:
            lines[m.group(1)] = m.group(2)
    for k, v in json.load(open(f, encoding="utf-8")).items():
        if k in lines:
            pairs[lines[k]] = v
pairs.update(json.load(open(HERE / "chat_work/extra_pairs.json", encoding="utf-8")))

cfg = runpy.run_path(sys.argv[2])
P, RX = cfg.get("P", []), cfg.get("RX", [])
want = None
if len(sys.argv) > 3:
    want = set()
    for part in sys.argv[3].split(","):
        if "-" in part:
            a, b = part.split("-"); want |= {str(i) for i in range(int(a), int(b) + 1)}
        else:
            want.add(part)
CYR = re.compile("[А-Яа-яЁё]")
for line in open(sys.argv[1], encoding="utf-8").read().split("\n")[1:]:
    if "|" not in line:
        continue
    k, t = line.split("|", 1)
    if want is not None and not (set(re.split("[,]", k)) & want or k in want):
        # group keys like 3-5: test first key
        first = re.split("[,-]", k)[0]
        if first not in want:
            continue
    for a, b in P:
        t = t.replace(a, b)
    for a, b in RX:
        t = re.sub(a, b, t)
    def nm(m):
        s = m[1].strip()
        return ">" + (m[1].replace(s, pairs[s]) if s in pairs else m[1]) + "<"
    t = re.sub(r">([^<>]*[А-Яа-яЁё][^<>]*)<", nm, t)
    if CYR.search(t):
        print(f"{k}|{t}", file=sys.stderr)
    else:
        print(f"{k}|{t}")
