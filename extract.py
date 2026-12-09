"""Collect every Russian text string in the game files into translation tables.

    python extract.py                 # all tables, game folder = the folder above this one
    python extract.py --only items    # just the item descriptions
    python extract.py --game "F:/VK Play/Джаггернаут" --out strings

Writes, in the output folder (default: strings/ next to this file):
    ui.json     interface text from the Flash files (main.swf, main_ui.swf, ...)
    data.json   game data: quests, achievements, monsters, map, recipes, ... (*.amf)
    items.json  item names and descriptions (artifact_artikul_*.amf, ~22,600 files)
    tips.json   loading-screen phrases (epic_phrases.cfg)

Each table is a list of entries keyed by the Russian text, so a translation is kept when
the game updates and the same sentence moves or repeats:
    {"id": "...", "ru": "...", "en": "", "where": [...], "uses": 3, "tokens": [...], ...}
Running it again keeps every "en" already filled in and adds only new strings.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from amf3 import AmfError, walk  # noqa: E402
from swf import Swf, abc_offset, abc_tags, const_names, read_string_pool  # noqa: E402

CYR = re.compile("[А-Яа-яЁё]")
# Things a translation must carry over unchanged: format slots, macros, markup, escapes.
TOKEN = re.compile(
    r"\{[^{}\s]{1,40}\}"          # {0} {name}
    r"|%\d*\$?[sdifx%]"           # %s %d %1$s
    r"|%[A-Za-z_]\w*%"            # %NAME%
    r"|\[\[[^\]]*\]\]"            # [[MAP ...]] game macros
    r"|\$\w+"                     # $var
    r"|<[^<>]{1,200}>"            # <b> </b> <font color="..."> <br/>
    r"|&[a-z]+;|&#\d+;"           # &nbsp; &#160;
    r"|\\[nrt]|\n|\r|\t"          # line breaks
)
# Fields whose Russian values are identifiers, not text to translate.
KEEP_FIELDS = {"code"}
# A Latin identifier with a Cyrillic look-alike letter typed by mistake ("yourСompanions"):
# the code looks it up by name, so it must stay as it is.
LOOKALIKE_ID = re.compile(r"(?=.*[A-Za-z]{3})[A-Za-zА-Яа-яЁё_]+")


def auto_keep(text: str) -> str:
    """Why a string must stay untranslated, or "" if it is ordinary text."""
    if LOOKALIKE_ID.fullmatch(text) and len(re.findall("[A-Za-z]", text)) > len(CYR.findall(text)):
        return "identifier with a Cyrillic letter in it"
    if text.lstrip().startswith(("<Motion", "<?xml")):
        return "animation/XML data"
    return ""
SKIP_SWF_DIRS = ("/smileys/", "/areas/")


def sid(ru: str) -> str:
    return hashlib.sha1(ru.encode("utf-8")).hexdigest()[:12]


def tokens(text: str) -> list[str]:
    return TOKEN.findall(text)


def flags(text: str) -> list[str]:
    out = []
    if re.search(r"<\w[^>]*>", text):
        out.append("html")
    if text != text.strip():
        out.append("spaces")
    if len(text) > 300:
        out.append("long")
    return out


class Game:
    """Reads files from the game folder, using our backup when a file is currently patched."""

    def __init__(self, root: Path):
        self.root = root
        self.pub = root / "Pub1"
        info = HERE / "patch_info.json"
        self.patched = {}
        if info.exists():
            for rel, meta in json.loads(info.read_text(encoding="utf-8")).get("files", {}).items():
                self.patched[rel] = meta.get("patched_md5")
        self.backup = HERE / "backup" / "Pub1"

    def read(self, rel: str) -> bytes:
        data = (self.pub / rel).read_bytes()
        if rel in self.patched and hashlib.md5(data).hexdigest() == self.patched[rel]:
            bak = self.backup / rel
            if bak.exists():
                return bak.read_bytes()
        return data

    def files(self, pattern: str) -> list[str]:
        return sorted(p.relative_to(self.pub).as_posix() for p in self.pub.glob(pattern) if p.is_file())


class Table:
    def __init__(self, name: str):
        self.name = name
        self.rows: dict[str, dict] = {}
        self.where: dict[str, set] = defaultdict(set)

    def add(self, ru: str, where: str, **extra) -> None:
        if not CYR.search(ru):
            return
        row = self.rows.get(ru)
        if row is None:
            row = self.rows[ru] = {"id": sid(ru), "ru": ru, "en": "", "uses": 0}
        row["uses"] += 1
        self.where[ru].add(where)
        why = auto_keep(ru)
        if why:
            extra = {**extra, "keep": True, "note": why}
        for k, v in extra.items():
            if v and not row.get(k):
                row[k] = v

    def save(self, path: Path) -> dict:
        old = {}
        if path.exists():
            for r in json.loads(path.read_text(encoding="utf-8")):
                old[r["ru"]] = r
        out = []
        for ru, row in self.rows.items():
            w = sorted(self.where[ru])
            row["where"] = w[:6] + ([f"... and {len(w) - 6} more"] if len(w) > 6 else [])
            t = tokens(ru)
            if t:
                row["tokens"] = t
            f = flags(ru)
            if f:
                row["flags"] = f
            prev = old.get(ru)
            if prev:
                for k in ("en", "keep", "note", "checked"):
                    if prev.get(k):
                        row[k] = prev[k]
            out.append(row)
        out.sort(key=lambda r: (r["where"][0], -r["uses"], r["ru"]))
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(path)
        kept = sum(1 for r in out if r.get("en"))
        return {"strings": len(out), "chars": sum(len(r["ru"]) for r in out),
                "translated": kept, "dropped": len(set(old) - set(self.rows))}


def official_english(game: Game) -> dict[str, str]:
    """The 2011 English interface text (key -> English), if the game still has it."""
    p = game.pub / "images/locale/en/swf/text.txt"
    if not p.exists():
        return {}
    out = {}
    for line in p.read_bytes().decode("utf-8-sig", "replace").splitlines():
        if "==" in line:
            k, v = line.split("==", 1)
            out[k.lstrip("#").strip()] = v.replace("\\n", "\n")
    return out


def extract_ui(game: Game, table: Table) -> None:
    official = official_english(game)
    swfs = [r for r in game.files("images/swf/**/*.swf") + game.files("images/locale/ru/swf/*.swf")
            if not any(d in "/" + r for d in SKIP_SWF_DIRS)]
    for rel in swfs:
        try:
            swf = Swf.load(game.read(rel))
        except Exception as e:  # LZMA-compressed or broken files: report, don't stop
            print(f"  skip {rel}: {e}")
            continue
        name = rel.split("/")[-1]
        for tag in abc_tags(swf):
            abc = tag.body[abc_offset(tag):]
            pool = read_string_pool(abc)
            try:
                names = const_names(abc)
            except (ValueError, IndexError):
                names = {}
            prev_ascii = ""
            for k, s in enumerate(pool.strings):
                if k and CYR.search(s):
                    key = names.get(k, "")
                    table.add(s, name, key=key, official_en=official.get(key, ""),
                              context="" if key else prev_ascii)
                elif re.fullmatch(r"[A-Za-z_][\w.:$]{2,60}", s):
                    prev_ascii = s


def extract_amf(game: Game, table: Table, rels: list[str], progress: bool = False) -> None:
    t0 = time.time()
    for n, rel in enumerate(rels, 1):
        name = rel.split("/")[-1]
        try:
            spans = walk(game.read(rel))
        except (AmfError, OSError) as e:
            print(f"  skip {rel}: {e}")
            continue
        for s in spans:
            if s.role in ("value", "xml"):
                keep = s.field in KEEP_FIELDS
                table.add(s.text, f"{name}:{s.field}" if s.field else name, field=s.field,
                          keep=keep, note="the game uses this as an identifier" if keep else "")
        if progress and (n % 2000 == 0 or n == len(rels)):
            print(f"  {n}/{len(rels)} files, {len(table.rows)} strings, {time.time() - t0:.0f}s")


def extract_tips(game: Game, table: Table) -> None:
    rel = "images/locale/ru/cfg/epic_phrases.cfg"
    if (game.pub / rel).exists():
        for line in game.read(rel).decode("utf-8-sig", "replace").splitlines():
            if line.strip():
                table.add(line.strip(), "epic_phrases.cfg")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--game", type=Path, default=HERE.parent, help="game folder (contains Pub1)")
    ap.add_argument("--out", type=Path, default=HERE / "strings")
    ap.add_argument("--only", default="ui,data,items,tips")
    a = ap.parse_args(argv)
    game = Game(a.game)
    if not game.pub.is_dir():
        print(f"No Pub1 folder in {a.game}")
        return 1
    amf = game.files("images/locale/ru/amf/*.amf")
    items = [r for r in amf if re.search(r"/artifact_artikul_\d+\.amf$", r)]
    data = [r for r in amf if r not in set(items)]
    jobs = {
        "ui": lambda t: extract_ui(game, t),
        "data": lambda t: extract_amf(game, t, data),
        "items": lambda t: extract_amf(game, t, items, progress=True),
        "tips": lambda t: extract_tips(game, t),
    }
    for name in [x.strip() for x in a.only.split(",") if x.strip()]:
        print(f"{name}:")
        t = Table(name)
        jobs[name](t)
        stats = t.save(a.out / f"{name}.json")
        print(f"  {stats['strings']:,} strings, {stats['chars']:,} characters, "
              f"{stats['translated']:,} already translated -> {a.out / (name + '.json')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
