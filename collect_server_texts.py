"""Collect the Russian texts the server sent that the hook could not translate yet.

    python collect_server_texts.py

The hooked main.swf (build_hook.py) writes each untranslated server text once per session
to the page console, which the game client saves in <game folder>/Chrome.log as
    ... "JTCAP|<field>|<url-encoded text>" ...
This script reads those lines and merges them into hook/captured.json:
    {russian text: {"field": name, "seen": count}}
It also reads the hook's backup copy in Flash local storage (jt_capture.sol: a start marker
and the first ~15,000 characters of texts), in case the console doesn't reach Chrome.log.
Texts that are already in hook/server_texts.json (translated) are left out.
Chat messages written by the server (hook v10) come in as fields "_sys.<channel>" (the whole
message, with numbers as {n}, links as [[TYPE]] and names as {w}), "_sysm.<link type>.<field>"
(names inside links) and "_syskeys" (which fields such messages have). Translate a "_sys" text
by adding a pattern to hook/server_patterns.json; ones a pattern already matches are left out.
Names (nick, *name*, bare list items), chat, mail and clan texts are never logged by the hook.
"""
from __future__ import annotations

import json
import os
import re
import struct
import sys
from pathlib import Path
from urllib.parse import unquote

HERE = Path(__file__).resolve().parent
LOG = HERE.parent / "Chrome.log"
OUT = HERE / "hook" / "captured.json"
DONE = HERE / "hook" / "server_texts.json"
SO_ROOT = Path(os.environ.get("APPDATA", "")) / "Macromedia" / "Flash Player" / "#SharedObjects"
LINE = re.compile(r'JTCAP\|([^|"]*)\|([^"\s,]*)')


class Amf3:
    """Just enough AMF3 to read the hook's shared object."""

    def __init__(self, b: bytes, i: int):
        self.b, self.i, self.strs, self.objs, self.traits = b, i, [], [], []

    def u8(self) -> int:
        self.i += 1
        return self.b[self.i - 1]

    def u29(self) -> int:
        v = 0
        for n in range(4):
            c = self.u8()
            if n == 3:
                return (v << 8) | c
            v = (v << 7) | (c & 0x7F)
            if not c & 0x80:
                return v
        return v

    def string(self) -> str:
        r = self.u29()
        if not r & 1:
            return self.strs[r >> 1]
        n = r >> 1
        s = self.b[self.i:self.i + n].decode("utf-8", "replace")
        self.i += n
        if s:
            self.strs.append(s)
        return s

    def value(self):
        m = self.u8()
        if m in (0, 1):
            return None
        if m in (2, 3):
            return m == 3
        if m == 4:
            v = self.u29()
            return v - (1 << 29) if v & (1 << 28) else v
        if m == 5:
            self.i += 8
            return struct.unpack(">d", self.b[self.i - 8:self.i])[0]
        if m in (6, 7, 0x0B):
            return self.string()
        if m == 8:
            r = self.u29()
            if r & 1:
                self.i += 8
            return None
        if m == 9:
            r = self.u29()
            if not r & 1:
                return self.objs[r >> 1]
            out: dict = {}
            self.objs.append(out)
            while True:
                k = self.string()
                if not k:
                    break
                out[k] = self.value()
            for n in range(r >> 1):
                out[n] = self.value()
            return out
        if m == 0x0A:
            r = self.u29()
            if not r & 1:
                return self.objs[r >> 1]
            if not r & 2:
                names, dyn = self.traits[r >> 2]
            else:
                dyn = bool(r & 8)
                self.string()
                names = [self.string() for _ in range(r >> 4)]
                self.traits.append((names, dyn))
            out = {}
            self.objs.append(out)
            for k in names:
                out[k] = self.value()
            if dyn:
                while True:
                    k = self.string()
                    if not k:
                        break
                    out[k] = self.value()
            return out
        raise ValueError(f"AMF3 marker {m:#x} not handled")


def read_sol(path: Path) -> dict:
    b = path.read_bytes()
    i = 2 + 4 + 4 + 6
    n = struct.unpack(">H", b[i:i + 2])[0]
    i += 2 + n + 4
    rd = Amf3(b, i)
    out = {}
    while rd.i < len(b):
        k = rd.string()
        out[k] = rd.value()
        rd.i += 1  # trailing 0
    return out


def from_shared_objects() -> tuple[list[tuple[str, str]], list[str]]:
    texts, starts = [], []
    for sol in SO_ROOT.glob("*/s1.jugger.ru/jt_capture.sol"):
        try:
            d = read_sol(sol)
        except (ValueError, IndexError, struct.error) as e:
            print(f"Could not read {sol.name}: {e}")
            continue
        starts.append(f"{d.get('start')} (runs: {d.get('runs')}, texts: {d.get('n')})")
        for text, field in (d.get("t") or {}).items():
            texts.append((str(field), str(text)))
    return texts, starts


def main() -> int:
    if not LOG.exists():
        print(f"No {LOG.name} found in the game folder.")
        return 1
    captured = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    done = json.loads(DONE.read_text(encoding="utf-8")) if DONE.exists() else {}
    try:
        from translate_patch import load_patterns
        pats = [re.compile(src, re.S) for _, src, _ in load_patterns()]
    except Exception as e:  # noqa: BLE001 - collecting must work even if this fails
        print(f"(message patterns not read: {e})")
        pats = []
    new = 0
    found: list[tuple[str, str]] = []
    starts = 0
    files: list[str] = []
    version = 0
    with LOG.open(encoding="utf-8", errors="replace") as f:
        for line in f:
            if "JTCAP|" not in line:
                continue
            for field, enc in LINE.findall(line):
                if field == "_start":
                    starts += 1
                    m = re.match(r"v(\d+)", unquote(enc))
                    version = int(m.group(1)) if m else 0
                    continue
                if version < 11 and (field == "fight.title" or re.fullmatch(r"[0-9a-f]{32}\.macro_text", field)):
                    continue  # player names, logged by hook versions before 11
                if field == "_file":
                    files.append(unquote(enc))
                    continue
                if field.rsplit(".", 1)[-1].isdigit() or re.search(r"(^|\.)(message|msg|body|subject)\.|(^|\.)(from|sender|author|recipient|owner)$", field):
                    continue  # bare list items are lists of player names (old hook versions)
                found.append((field, unquote(enc)))
    if files:
        (HERE / "hook" / "files_seen.txt").write_text("\n".join(files), encoding="utf-8")
        print(f"{len(files)} data file load(s) seen, listed in hook/files_seen.txt")
    so_texts, so_starts = from_shared_objects()
    print(f"Chrome.log: hook started {starts} time(s), {len(found):,} text line(s)")
    for s in so_starts:
        print(f"Flash storage: last start {s}")
    if not so_starts:
        print("Flash storage: no jt_capture data (the hook has not run)")
    seen_log = {t for _, t in found}
    found += [(f, t) for f, t in so_texts if t not in seen_log]
    for field, text in found:
        if not text or text in done:
            continue
        if field.startswith("_sys") and any(p.match(text) for p in pats):
            continue
        rec = captured.get(text)
        if rec is None:
            captured[text] = {"field": field, "seen": 1}
            new += 1
        else:
            rec["seen"] += 1
    captured = {k: v for k, v in captured.items() if k not in done
                and not (v["field"].startswith("_sys") and any(p.match(k) for p in pats))}
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(captured, ensure_ascii=False, indent=1), encoding="utf-8")
    fields: dict[str, int] = {}
    for rec in captured.values():
        fields[rec["field"]] = fields.get(rec["field"], 0) + 1
    print(f"{new:,} new text(s); {len(captured):,} untranslated server texts collected in hook/captured.json")
    for k, v in sorted(fields.items(), key=lambda x: -x[1])[:15]:
        print(f"  {v:6,}  {k}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
