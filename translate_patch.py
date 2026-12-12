"""Put the English translation into the game files, or take it out again.

    python translate_patch.py apply     # translate the game files (safe to run any time)
    python translate_patch.py restore   # put the original Russian files back
    python translate_patch.py status

Lives in <game folder>/_translation/. The translations are in strings/*.json (made by
extract.py, filled in with English). `apply` builds each translated file fresh from the
game's own current file, so it keeps working after game updates: run it again whenever
the game has updated and the Russian text is back.

For every file it changes it:
  - keeps the original in backup/ (replaced by the newer original after a game update),
  - updates the file's size and MD5 in the game's file list (Build1.lst),
  - records what it did in patch_info.json.
A translation is used only if it passes checks.problems() (same placeholders, markup and
spacing as the Russian); the rest stay Russian and are listed.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import sys
import time
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from amf3 import AmfError, replace as amf_replace  # noqa: E402
from checks import problems  # noqa: E402
from swf import Swf, replace_strings  # noqa: E402

GAME = HERE.parent
PUB = GAME / "Pub1"
BACKUP = HERE / "backup"
INFO = HERE / "patch_info.json"
MANIFEST = GAME / "Build1.lst"
STRINGS = HERE / "strings"
SKIP_SWF_DIRS = ("/smileys/", "/areas/")
TIPS = "images/locale/ru/cfg/epic_phrases.cfg"
HOOK_DIR = HERE / "hook"          # main.swf with the server-text hook (build_hook.py)
SERVER_MAX = 100000               # longest Russian text put into the server-text table (all)


def md5(data: bytes) -> str:
    return hashlib.md5(data).hexdigest()


# ---------------------------------------------------------------- bookkeeping
def load_info() -> dict:
    if INFO.exists():
        info = json.loads(INFO.read_text(encoding="utf-8"))
        info.setdefault("files", {})
        return info
    return {"files": {}}


def save_info(info: dict) -> None:
    tmp = INFO.with_suffix(".tmp")
    tmp.write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(INFO)


def read_manifest() -> list[str]:
    return MANIFEST.read_bytes().decode("utf-8").split("\n")


def write_manifest(lines: list[str]) -> None:
    tmp = MANIFEST.with_suffix(".lst.tmp")
    tmp.write_bytes("\n".join(lines).encode("utf-8"))
    tmp.replace(MANIFEST)


def backup_manifest() -> None:
    BACKUP.mkdir(parents=True, exist_ok=True)
    first = BACKUP / "Build1.lst.original"
    if not first.exists():
        shutil.copy2(MANIFEST, first)
    shutil.copy2(MANIFEST, BACKUP / f"Build1.lst.{time.strftime('%Y%m%d_%H%M%S')}")
    old = sorted(BACKUP.glob("Build1.lst.2*"))
    for p in old[:-5]:  # keep the five newest timestamped copies
        p.unlink()


class Manifest:
    def __init__(self):
        self.lines = read_manifest()
        self.index = {}
        for i, line in enumerate(self.lines):
            name = line.split("\t", 1)[0]
            if "\t" in line:
                self.index[name] = i
        self.changed = False

    def set(self, rel: str, data: bytes) -> bool:
        i = self.index.get(rel)
        if i is None:
            return False
        parts = self.lines[i].split("\t")
        if len(parts) < 4:
            return False
        parts[2], parts[3] = str(len(data)), md5(data)
        new = "\t".join(parts)
        if new != self.lines[i]:
            self.lines[i] = new
            self.changed = True
        return True

    def save(self) -> None:
        if self.changed:
            write_manifest(self.lines)


# ---------------------------------------------------------------- translations
def load_chat_translations() -> dict[str, str]:
    """Translations made in chat: translations/batch_*.json, {text id: English}."""
    out = {}
    folder = HERE / "translations"
    if folder.exists():
        for p in sorted(folder.glob("batch_*.json")):
            out.update(json.loads(p.read_text(encoding="utf-8")))
    return out


def load_tables() -> tuple[dict[str, dict[str, str]], list[str]]:
    """{table: {russian: english}} with only valid translations, and a list of rejects."""
    tables, rejected = {}, []
    chat = load_chat_translations()
    for name in ("ui", "data", "items", "tips"):
        p = STRINGS / f"{name}.json"
        mapping = {}
        if p.exists():
            for row in json.loads(p.read_text(encoding="utf-8")):
                en = row.get("en") or chat.get(row.get("id", "")) or ""
                if not en and name != "ui":
                    # the same word in the interface (stat names like Сила, Защита) counts as done
                    # in chatwork.py, so it never gets a batch: reuse the interface translation
                    en = tables["ui"].get(row["ru"], "")
                if not en or row.get("keep"):
                    continue
                bad = problems(row["ru"], en)
                if bad:
                    rejected.append(f"{name} {row.get('id')}: {'; '.join(bad)} | {row['ru'][:60]!r}")
                    continue
                mapping[row["ru"]] = en
        tables[name] = mapping
    return tables, rejected


def fingerprint(mapping: dict[str, str]) -> str:
    h = hashlib.md5()
    for k in sorted(mapping):
        h.update(k.encode("utf-8") + b"\0" + mapping[k].encode("utf-8") + b"\1")
    return h.hexdigest()[:16]


# ---------------------------------------------------------------- server-text hook
def load_hook() -> dict | None:
    """hook/hook.json + the hooked swf files from build_hook.py, or None.

    {"placeholder": ..., "files": {rel: {"data": bytes, "original_md5": ...}}}"""
    j = HOOK_DIR / "hook.json"
    if not j.exists():
        return None
    hook = json.loads(j.read_text(encoding="utf-8"))
    for rel, rec in list(hook.get("files", {}).items()):
        f = HOOK_DIR / rec["file"]
        if f.exists():
            rec["data"] = f.read_bytes()
        else:
            del hook["files"][rel]
    return hook if hook.get("files") else None


def server_table(tables: dict[str, dict]) -> str:
    """Russian->English pairs for texts the server sends, packed for the hook.

    Every short translated text from the game files, plus hook/server_texts.json (texts
    collected from the server with collect_server_texts.py and translated), which wins.
    """
    m: dict[str, str] = {}
    for name in ("ui", "items", "data"):
        for ru, en in tables[name].items():
            if 2 <= len(ru) <= SERVER_MAX:
                m[ru] = en
    extra = HOOK_DIR / "server_texts.json"
    if extra.exists():
        for ru, en in json.loads(extra.read_text(encoding="utf-8")).items():
            if en and not problems(ru, en):
                m[ru] = en
    return "\x02".join(f"{ru}\x01{en}" for ru, en in sorted(m.items())
                        if ru != en and not any(c in ru + en for c in "\x01\x02"))


def compile_pattern(ru: str, en: str) -> tuple[str, str] | None:
    """A message template from hook/server_patterns.json as (regex source, English) for the hook.

    {1}, {2}... in the Russian stand for any text (a name, a number, a link); the English uses
    the same numbers in any order. Each part is translated by the hook if it is in the table.
    None if the two don't have the same placeholders."""
    parts = re.split(r"\{(\d+)\}", ru)
    order = parts[1::2]
    if not order or len(set(order)) != len(order) or set(re.findall(r"\{(\d+)\}", en)) != set(order):
        return None
    src = "^"
    for i, part in enumerate(parts):
        src += re.sub(r"([\\^$.|?*+()\[\]{}/])", r"\\\1", part) if i % 2 == 0 else "(.+?)"
    src += "$"
    en2 = re.sub(r"\{(\d+)\}", lambda m: "{%d}" % (order.index(m.group(1)) + 1), en)
    if any(c in src + en2 for c in "\x01\x02"):
        return None
    return src, en2


def load_patterns() -> list[tuple[str, str, str]]:
    """(Russian template, regex source, English) from hook/server_patterns.json, most specific first."""
    p = HOOK_DIR / "server_patterns.json"
    if not p.exists():
        return []
    out = []
    for ru, en in json.loads(p.read_text(encoding="utf-8")).items():
        c = compile_pattern(ru, en) if en else None
        if c:
            out.append((ru, *c))
        elif en:
            print(f"  pattern skipped (placeholders differ): {ru[:60]!r}")
    out.sort(key=lambda x: -len(re.sub(r"\{\d+\}", "", x[0])))
    return out


def server_patterns() -> str:
    """The patterns packed for the hook (placeholder @@JT_PATTERNS@@); "-" when there are none."""
    pats = load_patterns()
    return "\x02".join(f"{src}\x01{en}" for _, src, en in pats) if pats else "-"


# ---------------------------------------------------------------- file builders
def _swf_content(data: bytes) -> bytes:
    """The SWF without its compression, to compare files compressed by different tools."""
    return data[:4] + (zlib.decompress(data[8:]) if data[:3] == b"CWS" else data[8:])


def translate_swf(data: bytes, mapping: dict[str, str]) -> bytes | None:
    swf = Swf.load(data)
    if _swf_content(swf.dump()) != _swf_content(data):
        raise ValueError("can't be rewritten exactly; left untouched")
    if not replace_strings(swf, mapping):
        return None
    return swf.dump()


def translate_amf(data: bytes, mapping: dict[str, str]) -> bytes | None:
    new, n = amf_replace(data, mapping)
    return new if n else None


def translate_lines(data: bytes, mapping: dict[str, str]) -> bytes | None:
    text = data.decode("utf-8-sig")
    bom = data.startswith(b"\xef\xbb\xbf")
    out, n = [], 0
    for line in text.split("\n"):
        core = line.rstrip("\r").strip()
        if core in mapping:
            end = "\r" if line.endswith("\r") else ""
            line = line.replace(core, mapping[core]).rstrip("\r") + end
            n += 1
        out.append(line)
    if not n:
        return None
    return (b"\xef\xbb\xbf" if bom else b"") + "\n".join(out).encode("utf-8")


def targets(tables: dict[str, dict]) -> list[tuple[str, str, str]]:
    """(relative path, kind, table) for every game file that could need translating."""
    out = []

    def files(pattern):
        return sorted(p.relative_to(PUB).as_posix() for p in PUB.glob(pattern) if p.is_file())

    if tables["ui"]:
        for rel in files("images/swf/**/*.swf") + files("images/locale/ru/swf/*.swf"):
            if not any(d in "/" + rel for d in SKIP_SWF_DIRS):
                out.append((rel, "swf", "ui"))
    for rel in files("images/locale/ru/amf/*.amf"):
        table = "items" if re.search(r"/artifact_artikul_\d+\.amf$", rel) else "data"
        if tables[table]:
            out.append((rel, "amf", table))
    if tables["tips"] and (PUB / TIPS).exists():
        out.append((TIPS, "lines", "tips"))
    return out


BUILDERS = {"swf": translate_swf, "amf": translate_amf, "lines": translate_lines}


# ---------------------------------------------------------------- commands
def apply() -> int:
    tables, rejected = load_tables()
    total = sum(len(m) for m in tables.values())
    print(f"Translations: " + ", ".join(f"{k} {len(v):,}" for k, v in tables.items()))
    if rejected:
        print(f"  {len(rejected)} translation(s) failed the checks and stay Russian (see rejected.txt)")
        (HERE / "rejected.txt").write_text("\n".join(rejected), encoding="utf-8")
    if not total:
        print("Nothing translated yet.")
        return 1
    info = load_info()
    prints = {k: fingerprint(v) for k, v in tables.items()}
    hook = load_hook()
    if hook:
        hook["table"] = server_table(tables)
        hook["strings"] = {hook["placeholder"]: hook["table"]}
        if hook.get("patterns_placeholder"):
            hook["strings"][hook["patterns_placeholder"]] = server_patterns()
        tp = hashlib.md5("\x03".join(hook["strings"].values()).encode("utf-8")).hexdigest()
        for rec in hook["files"].values():
            rec["print"] = hashlib.md5(rec["data"] + tp.encode()).hexdigest()[:16]
        print(f"Server-text hook: {hook['table'].count(chr(2)) + 1:,} texts in its table"
              + (f", {len(load_patterns())} message patterns" if hook.get("patterns_placeholder") else ""))
    backup_manifest()
    man = Manifest()
    stats = {"translated": 0, "unchanged": 0, "up to date": 0, "skipped": 0}
    t0 = time.time()
    jobs = targets(tables)
    for n, (rel, kind, table) in enumerate(jobs, 1):
        if n % 2000 == 0:
            print(f"  ... {n:,}/{len(jobs):,} files")
        path, bak = PUB / rel, BACKUP / "Pub1" / rel
        try:
            live = path.read_bytes()
        except OSError as e:
            print(f"  skip  {rel}: {e}")
            stats["skipped"] += 1
            continue
        rec = info["files"].get(rel)
        live_md5 = md5(live)
        want_print = prints[table]
        hrec = hook["files"].get(rel) if hook else None
        if hrec:
            want_print += "+" + hrec["print"]
        if rec and live_md5 == rec.get("patched_md5"):
            if rec.get("table_print") == want_print:
                man.set(rel, live)  # file list may have been reset by the game
                stats["up to date"] += 1
                continue
            if not bak.exists():
                print(f"  skip  {rel}: translated earlier but its backup is missing")
                stats["skipped"] += 1
                continue
            original = bak.read_bytes()
        else:
            original = live  # the game's own current file (new or updated)
        try:
            if hrec and md5(original) == hrec["original_md5"]:
                new = translate_swf(hrec["data"], {**tables[table], **hook["strings"]})
                print(f"  hook  {rel}: server texts will be translated")
            else:
                if hrec:
                    print(f"  note  {rel}: the game changed this file; run build_hook.bat, then apply.bat again")
                    want_print = prints[table]
                new = BUILDERS[kind](original, tables[table])
        except (ValueError, AmfError, OSError) as e:
            print(f"  skip  {rel}: {e}")
            stats["skipped"] += 1
            continue
        if new is None:  # nothing in this file is translated (any more)
            if original is not live:
                path.write_bytes(original)
                man.set(rel, original)
            info["files"].pop(rel, None)
            stats["unchanged"] += 1
            continue
        if original is live:
            bak.parent.mkdir(parents=True, exist_ok=True)
            bak.write_bytes(original)
        path.write_bytes(new)
        if not man.set(rel, new):
            print(f"  note  {rel}: not in Build1.lst")
        info["files"][rel] = {"original_md5": md5(original), "patched_md5": md5(new),
                              "table_print": want_print}
        stats["translated"] += 1
        if kind == "swf":
            print(f"  done  {rel}")
    man.save()
    save_info(info)
    print(f"\n{stats['translated']:,} file(s) translated, {stats['up to date']:,} already up to date, "
          f"{stats['skipped']:,} skipped ({time.time() - t0:.0f}s). Start the game to see the result.")
    return 0


def restore() -> int:
    info = load_info()
    man = Manifest()
    restored = 0
    for rel in list(info["files"]):
        bak, path = BACKUP / "Pub1" / rel, PUB / rel
        if not bak.exists():
            print(f"  skip  {rel}: no backup")
            continue
        live = path.read_bytes() if path.exists() else b""
        if md5(live) != info["files"][rel].get("patched_md5"):
            print(f"  skip  {rel}: the game has replaced it already")
            info["files"].pop(rel)
            continue
        data = bak.read_bytes()
        path.write_bytes(data)
        man.set(rel, data)
        info["files"].pop(rel)
        restored += 1
    man.save()
    save_info(info)
    print(f"\n{restored:,} file(s) restored to Russian.")
    return 0


def status() -> int:
    info = load_info()
    tables, rejected = load_tables()
    print("Translations: " + ", ".join(f"{k} {len(v):,}" for k, v in tables.items()))
    if rejected:
        print(f"  {len(rejected)} rejected by the checks")
    translated = replaced = 0
    for rel, rec in info["files"].items():
        p = PUB / rel
        if p.exists() and md5(p.read_bytes()) == rec.get("patched_md5"):
            translated += 1
        else:
            replaced += 1
    print(f"Files translated now: {translated:,}")
    if replaced:
        print(f"Files the game has put back to Russian: {replaced:,} (run apply again)")
    return 0


def game_running() -> bool:
    if sys.platform != "win32":
        return False
    import subprocess
    try:
        out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq juggernautclient.exe", "/NH"],
                             capture_output=True, text=True, timeout=20).stdout
    except (OSError, subprocess.SubprocessError):
        return False
    return "juggernautclient.exe" in out.lower()


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else "status"
    actions = {"apply": apply, "restore": restore, "status": status}
    if command not in actions:
        print(__doc__)
        sys.exit(2)
    if not MANIFEST.exists():
        print(f"Build1.lst not found ({MANIFEST}). Is _translation inside the game folder?")
        sys.exit(1)
    if command != "status" and game_running():
        print("The game is still running. Close it completely, then run this again.")
        sys.exit(1)
    sys.exit(actions[command]())
