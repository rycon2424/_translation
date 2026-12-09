"""Compact view of a batch's hand lines: placeholders -> {0},{1}..., identical templates grouped.
    python3 view.py N"""
import json, re, sys, subprocess
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from autofill import rows
W = Path(__file__).resolve().parent / "chat_work"
no = sys.argv[1].zfill(4)
subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "autofill.py"), sys.argv[1]], capture_output=True)
src = rows(W / f"batch_{no}.txt")
af = W / f"batch_{no}.auto.json"
auto = json.loads(af.read_text(encoding="utf-8")) if af.exists() else {}
groups = {}
order = []
for k, ru in src.items():
    if k in auto:
        continue
    i = iter(range(100))
    t = re.sub(r"\[\[[^\]]+\]\]", lambda m: "{%d}" % next(i), ru)
    t = t.replace("\r", "\\r").replace("\n", "\\n")
    if t not in groups:
        groups[t] = []; order.append(t)
    groups[t].append(int(k))
def rng(ks):
    out = []; s = p = ks[0]
    for x in ks[1:]:
        if x == p + 1: p = x; continue
        out.append(f"{s}-{p}" if p > s else f"{s}"); s = p = x
    out.append(f"{s}-{p}" if p > s else f"{s}")
    return ",".join(out)
print(f"{len(src)-len(auto)} hand of {len(src)}")
for t in order:
    print(f"{rng(groups[t])}|{t}")
