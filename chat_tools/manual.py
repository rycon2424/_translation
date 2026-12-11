"""Merge auto + hand translations for a batch, save sized-item bases for later autofill.
    python3 manual.py N hand.json"""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from autofill import rows
W = Path(__file__).resolve().parent / "chat_work"
no = sys.argv[1].zfill(4)
hand = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
batch = rows(W / f"batch_{no}.txt")
out = json.loads((W / f"batch_{no}.auto.json").read_text(encoding="utf-8"))
for k, v in hand.items():
    out.setdefault(k, v)
extra = json.loads((W / "extra_pairs.json").read_text(encoding="utf-8"))
SIZES = {"Большая": "Large", "Большой": "Large", "Большое": "Large", "Большие": "Large", "Малая": "Small", "Малый": "Small",
         "Малое": "Small", "Малые": "Small", "Средняя": "Medium", "Средний": "Medium", "Среднее": "Medium", "Средние": "Medium",
         "Великая": "Great", "Великий": "Great", "Великое": "Great", "Великие": "Great",
         "Мифическая": "Mythic", "Мифический": "Mythic", "Мифическое": "Mythic", "Мифические": "Mythic",
         "Легендарная": "Legendary", "Легендарный": "Legendary", "Легендарное": "Legendary", "Легендарные": "Legendary",
         "Божественная": "Divine", "Божественный": "Divine", "Божественное": "Divine", "Божественные": "Divine",
         "Эпическая": "Epic", "Эпический": "Epic", "Эпическое": "Epic", "Эпические": "Epic"}
for k, en in out.items():
    ru = batch.get(k, "")
    w = ru.split(" ", 1)
    if len(w) == 2 and w[0] in SIZES and en.startswith(SIZES[w[0]] + " "):
        extra.setdefault("size:" + w[1].lower(), en[len(SIZES[w[0]]) + 1:])
for k in list(out):   # leading/trailing spaces must match the Russian exactly
    ru = batch.get(k)
    if ru is not None:
        lead = ru[:len(ru) - len(ru.lstrip())]
        trail = ru[len(ru.rstrip()):]
        out[k] = lead + out[k].strip() + trail
(W / "extra_pairs.json").write_text(json.dumps(extra, ensure_ascii=False, indent=0), encoding="utf-8")
(W / f"batch_{no}.en.json").write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
miss = [f"{n}| {r}" for n, r in batch.items() if n not in out]
print(len(out), "of", len(batch))
print("\n".join(miss))
