"""Checks that a translation keeps everything the game needs from the Russian original."""
from __future__ import annotations

import collections
import re

TOKEN = re.compile(
    r"#[A-Z_]+\[[^\]]*\]#"   # #MAP[495,площади Бранендаля]# : id stays, text after the comma is translated
    r"|\{[^{}\s]{1,40}\}|%\d*\$?[sdifx%]|%[A-Za-z_]\w*%|\[\[[^\]]*\]\]|\$\w+"
    r"|<[^<>]{1,200}>|&[a-z]+;|&#\d+;|\\[nrt]|\n|\r|\t"
)
PLURAL = re.compile(r"^\[\[(\d+):")
BREAKS = ("\n", "\r", "\t", "\\n", "\\r", "\\t")
CYR = re.compile("[А-Яа-яЁё]")


def _norm(tok: str) -> str:
    if tok.startswith("#"):
        return re.sub(r"^(#[A-Z_]+\[[^,\]]*)(,[^\]]*)?\]#$", lambda m: m.group(1) + (",*" if m.group(2) else "") + "]#", tok)
    m = PLURAL.match(tok)
    if m:  # [[0:секунду,секунды,секунд]] -> the forms are language-specific
        return f"[[{m.group(1)}:plural]]"
    if tok.startswith("<"):
        tok = re.sub(r'(text|title|alt)\s*=\s*"[^"]*"', r'\1="*"', tok)  # visible text inside a tag
        return re.sub(r"\s+", " ", tok)
    return tok


def problems(ru: str, en: str) -> list[str]:
    """What is wrong with `en` as a replacement for `ru` (empty list = fine)."""
    if not en or not en.strip():
        return ["empty translation"]
    out = []
    a = collections.Counter(_norm(t) for t in TOKEN.findall(ru) if t not in BREAKS)
    b = collections.Counter(_norm(t) for t in TOKEN.findall(en) if t not in BREAKS)
    pa = {k for k in a if k.startswith("[[")}
    pb = {k for k in b if k.startswith("[[")}
    if pa != pb:
        out.append(f"[[...]] macros differ: {sorted(pa)} vs {sorted(pb)}")
    a = collections.Counter({k: v for k, v in a.items() if not k.startswith("[[")})
    b = collections.Counter({k: v for k, v in b.items() if not k.startswith("[[")})
    if a != b:
        out.append(f"placeholders/markup differ: missing {dict(a - b)} extra {dict(b - a)}")

    def lead(s):
        return s[:len(s) - len(s.lstrip())]

    def trail(s):
        return s[len(s.rstrip()):]

    if lead(ru) != lead(en) or trail(ru) != trail(en):
        out.append("leading/trailing spaces differ")
    if CYR.search(re.sub(r'color\s*[=:]\s*"?#[^">;\s]*', "", en)):  # a broken color code like #6600сс stays as in the source
        out.append("Cyrillic left in the translation")
    return out
