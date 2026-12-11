"""Hand translations with placeholder shortcuts.
    python3 tr.py N file.txt
file lines: "k|English text" ; {0} {1} ... = the k-th line's [[...]] placeholders in source order;
\\r \\n escapes allowed. Multiple lines may share a template via "k1,k2,k3|text" or "k1-k5|text"."""
import json, re, sys, subprocess
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from autofill import rows
W = Path(__file__).resolve().parent / "chat_work"
no = sys.argv[1].zfill(4)
src = rows(W / f"batch_{no}.txt")
auto = json.loads((W / f"batch_{no}.auto.json").read_text(encoding="utf-8")) if (W / f"batch_{no}.auto.json").exists() else {}
d = {}
for line in Path(sys.argv[2]).read_text(encoding="utf-8").split("\n"):
    if not line.strip() or "|" not in line:
        continue
    keys, text = line.split("|", 1)
    ks = []
    for part in keys.split(","):
        if "-" in part:
            a, b = part.split("-"); ks += [str(i) for i in range(int(a), int(b) + 1)]
        else:
            ks.append(part.strip())
    text = text.replace("\\r", "\r").replace("\\n", "\n")
    for k in ks:
        ph = re.findall(r"\[\[[^\]]+\]\]", src[k])
        try:
            d[k] = text.format(*ph) if "{" in text else text
        except (IndexError, KeyError, ValueError) as e:
            print("format error", k, e); raise
miss = [k for k in src if k not in d and k not in auto]
if miss:
    print("missing:", miss)
(Path(__import__("tempfile").gettempdir()) / f"h{no}.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "manual.py"), sys.argv[1], str(Path(__import__("tempfile").gettempdir()) / f"h{no}.json")])
