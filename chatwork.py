"""Translate the game data in chat, one batch at a time, most visible text first.

    python chatwork.py status                    # progress per tier
    python chatwork.py next [--chars 12000]      # make the next batch: chat_work/batch_NNNN.txt
    python chatwork.py import chat_work/batch_NNNN.en.json   # check and save a translated batch

Order (tiers):
  1  names and short labels (items, monsters, places, achievement and recipe titles)
  2  gameplay texts (achievement goals, quests and events, skills, item effects, loading tips)
  3  long lore (item flavor stories, bestiary legends, long event texts)

Texts that differ only in their numbers are translated once ("Убить ⟨1⟩ монстров") and the
numbers are put back into every copy. Names translated in tier 1 go into glossary.json, and
every later batch lists the glossary names it contains, so names stay the same everywhere.

Saved translations live in translations/batch_NNNN.json ({text id: English}); apply.bat reads
them together with strings/*.json. STYLE.md has the translation rules.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from checks import TOKEN, problems  # noqa: E402

STRINGS = HERE / "strings"
TRANS = HERE / "translations"
WORK = HERE / "chat_work"
GLOSSARY = HERE / "glossary.json"
OPEN = WORK / "open.json"
TABLES = ("data", "items", "tips")

NAME_FIELDS = {
    "title", "nick", "area_title", "type_title", "kind_title", "create_title", "create_artikul_title",
    "artifact_title", "trend_title", "cat_name", "resource_title", "header", "group_title", "rune_prefix",
    "genitive", "lang", "country", "title2", "supress_name", "1", "2",
}
LORE_FIELDS = {"legend", "description_full", "rules", "receipt", "area_info"}
GLOSSARY_SOURCES = ("bestiary", "bots_info", "world_map", "instance", "quest_info", "events", "bg",
                    "companions", "pets")
TIER_NAMES = {1: "names and short labels", 2: "gameplay texts", 3: "long lore"}
NUM = re.compile(r"\d+(?:[.,]\d+)?")
MARK = re.compile(r"⟨(\d+)⟩")


def sid(ru: str) -> str:
    return hashlib.sha1(ru.encode("utf-8")).hexdigest()[:12]


def mask(text: str) -> tuple[str, list[str]]:
    """Numbers outside markup/macros replaced by ⟨1⟩, ⟨2⟩...; returns (template, numbers)."""
    out, nums, pos = [], [], 0

    def sub(seg: str) -> str:
        def rep(m):
            nums.append(m.group(0))
            return f"⟨{len(nums)}⟩"
        return NUM.sub(rep, seg)

    for m in TOKEN.finditer(text):
        out.append(sub(text[pos:m.start()]))
        out.append(m.group(0))
        pos = m.end()
    out.append(sub(text[pos:]))
    return "".join(out), nums


def unmask(template_en: str, nums: list[str]) -> str:
    return MARK.sub(lambda m: nums[int(m.group(1)) - 1] if 0 < int(m.group(1)) <= len(nums) else m.group(0),
                    template_en)


def tier_of(ru: str, field: str, table: str) -> int:
    n = len(ru)
    if field in NAME_FIELDS or n <= 40:
        return 1
    if table == "items" and field == "text":
        return 2 if n <= 300 else 3
    if field in LORE_FIELDS or n > 400:
        return 3
    return 2


# ---------------------------------------------------------------- data
def load_translations() -> dict[str, str]:
    out = {}
    if TRANS.exists():
        for p in sorted(TRANS.glob("batch_*.json")):
            out.update(json.loads(p.read_text(encoding="utf-8")))
    return out


def load_units():
    """Units of work: {unit id: {...}} for every Russian data text without a translation."""
    done = load_translations()
    ui_en = {}
    if (STRINGS / "ui.json").exists():
        for r in json.loads((STRINGS / "ui.json").read_text(encoding="utf-8")):
            if r.get("en") and not r.get("keep"):
                ui_en[r["ru"]] = r["en"]
    texts = {}
    for t in TABLES:
        p = STRINGS / f"{t}.json"
        if not p.exists():
            continue
        for r in json.loads(p.read_text(encoding="utf-8")):
            ru = r["ru"]
            if r.get("keep") or ru in texts:
                continue
            src = r["where"][0].split(":")[0] if r.get("where") else t
            src = re.sub(r"_\d+\.amf$|\.amf$|\.cfg$", "", src)
            src = "item" if src.startswith("artifact_artikul") else src
            texts[ru] = {"ru": ru, "id": sid(ru), "field": r.get("field", ""), "src": src, "table": t,
                         "en": r.get("en") or done.get(sid(ru)) or (ui_en.get(ru) if ru in ui_en else None)}
    groups = defaultdict(list)
    for info in texts.values():
        template, nums = mask(info["ru"])
        groups[template].append((info, nums))
    units = {}
    for template, members in groups.items():
        first = members[0][0]
        multi = len(members) > 1
        uid = "u" + hashlib.sha1(template.encode("utf-8")).hexdigest()[:10]
        units[uid] = {
            "id": uid,
            "text": template if multi else first["ru"],
            "multi": multi,
            "members": [(m["ru"], m["id"], nums) for m, nums in members],
            "done": all(m["en"] for m, _ in members),
            "tier": min(tier_of(m["ru"], m["field"], m["table"]) for m, _ in members),
            "src": first["src"],
            "field": first["field"],
        }
    return units


def load_glossary() -> dict[str, str]:
    base = json.loads(GLOSSARY.read_text(encoding="utf-8")) if GLOSSARY.exists() else {}
    return base


def stems(name: str) -> list[str]:
    return [w[:-2] if len(w) > 5 else w for w in re.findall(r"[а-яё]+", name.lower())]


def glossary_hits(texts: list[str], glossary: dict[str, str], limit: int = 80) -> dict[str, str]:
    blob = " ".join(texts).lower()
    words = set(re.findall(r"[а-яё]+", blob))
    prefixes = {w[:4] for w in words}
    hits = {}
    for ru in sorted(glossary, key=len, reverse=True):
        st = stems(ru)
        if st and st[0][:4] in prefixes and all(s in blob for s in st):
            hits[ru] = glossary[ru]
            if len(hits) >= limit:
                break
    return hits


def read_open() -> dict:
    return json.loads(OPEN.read_text(encoding="utf-8")) if OPEN.exists() else {}


def write_open(d: dict) -> None:
    WORK.mkdir(parents=True, exist_ok=True)
    OPEN.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


# ---------------------------------------------------------------- commands
def cmd_status(_a) -> int:
    units = load_units()
    print(f"{'tier':6}{'what':28}{'units done':>18}{'characters done':>26}")
    for t in (1, 2, 3):
        us = [u for u in units.values() if u["tier"] == t]
        d = [u for u in us if u["done"]]
        ch = sum(len(u["text"]) for u in us)
        chd = sum(len(u["text"]) for u in d)
        print(f"{t:<6}{TIER_NAMES[t]:28}{len(d):>8,} / {len(us):<8,}{chd:>12,} / {ch:<12,}")
    op = read_open()
    if op:
        print(f"Open batches (made but not imported): {', '.join(sorted(op))}")
    return 0


def cmd_next(a) -> int:
    units = load_units()
    op = read_open()
    reserved = {uid for b in op.values() for uid in b.values()}
    pending = [u for u in units.values() if not u["done"] and u["id"] not in reserved]
    if not pending:
        print("Nothing left to translate." if not op else "Everything else is in open batches.")
        return 0
    pending.sort(key=lambda u: (u["tier"], u["src"], u["field"], u["text"]))
    tier = pending[0]["tier"]
    batch, chars = [], 0
    max_units = 450 if tier == 1 else 120
    for u in pending:
        if u["tier"] != tier:
            break
        n = len(u["text"])
        if batch and (chars + n > a.chars or len(batch) >= max_units):
            break
        batch.append(u)
        chars += n
    nums = [int(p.stem.split("_")[1]) for p in WORK.glob("batch_*.txt")] if WORK.exists() else []
    no = max(nums + [int(k) for k in op] + [0]) + 1
    gl = glossary_hits([u["text"] for u in batch], load_glossary(), limit=40)
    lines = [f"BATCH {no:04d} | tier {tier}: {TIER_NAMES[tier]} | {len(batch)} texts, {chars:,} characters",
             f"Answer: chat_work/batch_{no:04d}.en.json as {{\"1\": \"English\", \"2\": ...}}. "
             "Rules in STYLE.md; ⟨1⟩ ⟨2⟩ are numbers, keep each once."]
    if gl:
        lines.append("Glossary: " + "; ".join(f"{k} = {v}" for k, v in gl.items()))
    ids, group = {}, None
    for n, u in enumerate(batch, 1):
        g = f"{u['src']} / {u['field']}" if u["field"] else u["src"]
        if g != group:
            lines.append(f"## {g}")
            group = g
        ids[str(n)] = u["id"]
        lines.append(f"{n}| " + json.dumps(u["text"], ensure_ascii=False)[1:-1])
    WORK.mkdir(parents=True, exist_ok=True)
    path = WORK / f"batch_{no:04d}.txt"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    op[f"{no:04d}"] = ids
    write_open(op)
    print(path)
    return 0


def cmd_import(a) -> int:
    path = Path(a.file)
    no = re.search(r"batch_(\d+)", path.name).group(1)
    answer = json.loads(path.read_text(encoding="utf-8"))
    op = read_open()
    if no not in op:
        print(f"Batch {no} is not open (already imported?)")
        return 1
    units = load_units()
    out_path = TRANS / f"batch_{no}.json"
    saved = json.loads(out_path.read_text(encoding="utf-8")) if out_path.exists() else {}
    glossary = load_glossary()
    remaining, issues = {}, []
    for short, uid in op[no].items():
        u = units.get(uid)
        if u is None or u["done"]:
            continue
        en = answer.get(short)
        if en is None:
            remaining[short] = uid
            issues.append(f"{short}: missing")
            continue
        markers = sorted(int(x) for x in MARK.findall(en))
        need = sorted(int(x) for x in MARK.findall(u["text"])) if u["multi"] else []
        if markers != need:
            remaining[short] = uid
            issues.append(f"{short}: number markers {markers} should be {need}")
            continue
        bad = None
        results = {}
        for ru, rid, nums in u["members"]:
            final = unmask(en, nums) if u["multi"] else en
            p = problems(ru, final)
            if p:
                bad = f"{short}: {'; '.join(p)}"
                break
            results[rid] = final
        if bad:
            remaining[short] = uid
            issues.append(bad)
            continue
        saved.update(results)
        if (u["tier"] == 1 and not u["multi"] and re.match("[А-ЯЁ]", u["text"]) and len(u["text"]) <= 40
                and (u["field"] in ("nick", "area_title", "macro_text")
                     or (u["field"] == "title" and u["src"].startswith(GLOSSARY_SOURCES)))):
            glossary[u["text"]] = en
    TRANS.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(saved, ensure_ascii=False, indent=0), encoding="utf-8")
    GLOSSARY.write_text(json.dumps(glossary, ensure_ascii=False, indent=0), encoding="utf-8")
    if remaining:
        op[no] = remaining
        print(f"Batch {no}: {len(saved):,} texts saved so far; {len(remaining)} need fixing:")
        for i in issues[:60]:
            print("  " + i)
    else:
        del op[no]
        print(f"Batch {no}: all {len(saved):,} texts saved.")
    write_open(op)
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("status")
    n = sub.add_parser("next")
    n.add_argument("--chars", type=int, default=12000)
    i = sub.add_parser("import")
    i.add_argument("file")
    a = ap.parse_args(argv)
    return {"status": cmd_status, "next": cmd_next, "import": cmd_import}.get(a.cmd, lambda _: ap.print_help() or 2)(a)


if __name__ == "__main__":
    sys.exit(main())
