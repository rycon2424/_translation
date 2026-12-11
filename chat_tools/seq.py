"""Map translations written one per line (in the order autofill printed the 'by hand' lines) onto those lines.
    python3 seq.py NNNN hand.txt      -> writes /tmp/hand_NNNN.json and runs manual.py
A line may hold \\n for a newline. Count must match exactly, else nothing is written."""
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from autofill import rows
W = Path(__file__).resolve().parent / "chat_work"
no = sys.argv[1].zfill(4)
batch = rows(W / f"batch_{no}.txt")
auto = json.loads((W / f"batch_{no}.auto.json").read_text(encoding="utf-8"))
left = [n for n in batch if n not in auto]
lines = [l.replace("\\r", "\r").replace("\\n", "\n") for l in Path(sys.argv[2]).read_text(encoding="utf-8").split("\n")]
while lines and lines[-1] == "":
    lines.pop()
if len(lines) != len(left):
    print(f"count mismatch: {len(lines)} translations for {len(left)} lines")
    for i in range(min(len(lines), len(left))):
        pass
    sys.exit(1)
hand = dict(zip(left, lines))
out = Path(__import__("tempfile").gettempdir()) / f"hand_{no}.json"
out.write_text(json.dumps(hand, ensure_ascii=False), encoding="utf-8")
subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "manual.py"), no, str(out)])
