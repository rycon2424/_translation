"""Read and rewrite the text constants inside a Flash (SWF) file.

The game's interface text lives in the ActionScript 3 bytecode (ABC) of the SWF,
in the "string constant pool": a list of length-prefixed UTF-8 strings that the
code refers to by index. Changing a string therefore only means rewriting that
entry (and the lengths around it); no code offsets move.
"""
from __future__ import annotations

import struct
import zlib
from dataclasses import dataclass


# ---------------------------------------------------------------- variable-length ints
def read_u30(b: bytes, i: int) -> tuple[int, int]:
    result, shift = 0, 0
    for _ in range(5):
        byte = b[i]
        i += 1
        result |= (byte & 0x7F) << shift
        if not byte & 0x80:
            break
        shift += 7
    return result, i


def write_u30(v: int) -> bytes:
    out = bytearray()
    while True:
        byte = v & 0x7F
        v >>= 7
        if v:
            out.append(byte | 0x80)
        else:
            out.append(byte)
            return bytes(out)


# ---------------------------------------------------------------- SWF container
@dataclass
class Tag:
    code: int
    body: bytes
    long_header: bool


@dataclass
class Swf:
    signature: bytes      # b"CWS" (zlib) or b"FWS" (plain)
    version: int
    header_rest: bytes    # frame rect + frame rate + frame count
    tags: list[Tag]

    @classmethod
    def load(cls, data: bytes) -> "Swf":
        sig, version = data[:3], data[3]
        if sig == b"CWS":
            body = zlib.decompress(data[8:])
        elif sig == b"FWS":
            body = data[8:]
        else:
            raise ValueError(f"unsupported SWF signature {sig!r}")
        nbits = body[0] >> 3
        rect_bytes = (5 + 4 * nbits + 7) // 8
        hdr_len = rect_bytes + 4
        header_rest, pos, tags = body[:hdr_len], hdr_len, []
        while pos < len(body):
            code_len = struct.unpack_from("<H", body, pos)[0]
            pos += 2
            code, length = code_len >> 6, code_len & 0x3F
            long_header = length == 0x3F
            if long_header:
                length = struct.unpack_from("<I", body, pos)[0]
                pos += 4
            tags.append(Tag(code, body[pos:pos + length], long_header))
            pos += length
            if code == 0:  # End
                break
        return cls(sig, version, header_rest, tags)

    def dump(self) -> bytes:
        out = bytearray(self.header_rest)
        for t in self.tags:
            n = len(t.body)
            if n >= 0x3F or t.long_header:
                out += struct.pack("<HI", (t.code << 6) | 0x3F, n)
            else:
                out += struct.pack("<H", (t.code << 6) | n)
            out += t.body
        total = 8 + len(out)
        head = (b"CWS" if self.signature == b"CWS" else b"FWS") + bytes([self.version]) + struct.pack("<I", total)
        return head + (zlib.compress(bytes(out), 9) if self.signature == b"CWS" else bytes(out))


# ---------------------------------------------------------------- ABC string pool
DO_ABC, DO_ABC2 = 72, 82


@dataclass
class StringPool:
    abc: bytes
    start: int              # offset of the string count
    end: int                # offset just after the last string
    strings: list[str]      # index 0 is the implicit empty string


def abc_offset(tag: Tag) -> int:
    """Where the ABC data starts inside a DoABC/DoABC2 tag."""
    if tag.code == DO_ABC:
        return 0
    i = 4                                   # flags
    while tag.body[i] != 0:                 # name, null-terminated
        i += 1
    return i + 1


def read_string_pool(abc: bytes) -> StringPool:
    i = 4                                   # minor + major version
    n, i = read_u30(abc, i)                 # ints (s32, variable length)
    for _ in range(max(0, n - 1)):
        _, i = read_u30(abc, i)
    n, i = read_u30(abc, i)                 # uints
    for _ in range(max(0, n - 1)):
        _, i = read_u30(abc, i)
    n, i = read_u30(abc, i)                 # doubles (8 bytes each)
    i += 8 * max(0, n - 1)
    start = i
    n, i = read_u30(abc, i)
    strings = [""]
    for _ in range(max(0, n - 1)):
        size, i = read_u30(abc, i)
        strings.append(abc[i:i + size].decode("utf-8", "replace"))
        i += size
    return StringPool(abc, start, i, strings)


def write_string_pool(pool: StringPool, strings: list[str]) -> bytes:
    """The ABC with its string pool replaced (same number of strings, same order)."""
    if len(strings) != len(pool.strings):
        raise ValueError("the number of strings must stay the same")
    out = bytearray(write_u30(len(strings)))
    for s in strings[1:]:
        enc = s.encode("utf-8")
        out += write_u30(len(enc)) + enc
    return pool.abc[:pool.start] + bytes(out) + pool.abc[pool.end:]


def abc_tags(swf: Swf):
    for t in swf.tags:
        if t.code in (DO_ABC, DO_ABC2):
            yield t


def strings_in(swf: Swf) -> list[tuple[int, list[str]]]:
    """[(tag index, string pool)] for every ABC block in the SWF."""
    out = []
    for k, t in enumerate(swf.tags):
        if t.code in (DO_ABC, DO_ABC2):
            off = abc_offset(t)
            out.append((k, read_string_pool(t.body[off:]).strings))
    return out


def replace_strings(swf: Swf, mapping: dict[str, str]) -> int:
    """Replace whole string constants (exact matches). Returns how many were changed."""
    changed = 0
    for t in swf.tags:
        if t.code not in (DO_ABC, DO_ABC2):
            continue
        off = abc_offset(t)
        abc = t.body[off:]
        pool = read_string_pool(abc)
        new = [mapping.get(s, s) if k else s for k, s in enumerate(pool.strings)]
        n = sum(1 for a, b in zip(pool.strings, new) if a != b)
        if n:
            t.body = t.body[:off] + write_string_pool(pool, new)
            changed += n
    return changed


def const_names(abc: bytes) -> dict[int, str]:
    """String-pool index -> name of the constant/variable that has it as its default value.

    Interface text is mostly declared as `static const leave_fight:String = "Покинуть бой?"`,
    so the name tells what a string is for (and matches the keys in the old text.txt).
    """
    b = abc
    i = 4

    def u30() -> int:
        nonlocal i
        v, i = read_u30(b, i)
        return v

    def u8() -> int:
        nonlocal i
        v = b[i]
        i += 1
        return v

    for size in (None, None):            # ints, uints
        for _ in range(max(0, u30() - 1)):
            u30()
    n_doubles = u30()                    # doubles (u30() moves i, so read it first)
    i += 8 * max(0, n_doubles - 1)
    strings = [""]
    for _ in range(max(0, u30() - 1)):
        n = u30()
        strings.append(b[i:i + n].decode("utf-8", "replace"))
        i += n
    for _ in range(max(0, u30() - 1)):   # namespaces
        u8(); u30()
    for _ in range(max(0, u30() - 1)):   # namespace sets
        for _ in range(u30()):
            u30()
    mn_name = [0]
    for _ in range(max(0, u30() - 1)):   # multinames
        k = u8()
        if k in (0x07, 0x0D):
            u30(); mn_name.append(u30())
        elif k in (0x0F, 0x10):
            mn_name.append(u30())
        elif k in (0x11, 0x12):
            mn_name.append(0)
        elif k in (0x09, 0x0E):
            mn_name.append(u30()); u30()
        elif k in (0x1B, 0x1C):
            u30(); mn_name.append(0)
        elif k == 0x1D:
            mn_name.append(0); u30()
            for _ in range(u30()):
                u30()
        else:
            raise ValueError(f"unknown multiname kind {k:#x}")
    out: dict[int, str] = {}

    def traits() -> None:
        for _ in range(u30()):
            name = u30()
            kind = u8()
            t = kind & 0x0F
            if t in (0, 6):
                u30(); u30()
                v = u30()
                if v:
                    vk = u8()
                    if vk == 0x01 and name < len(mn_name):
                        out.setdefault(v, strings[mn_name[name]])
            elif t in (1, 2, 3, 4, 5):
                u30(); u30()
            else:
                raise ValueError(f"unknown trait kind {kind:#x}")
            if kind & 0x40:
                for _ in range(u30()):
                    u30()

    methods = u30()
    for _ in range(methods):
        pc = u30(); u30()
        for _ in range(pc):
            u30()
        u30()
        fl = u8()
        if fl & 0x08:
            for _ in range(u30()):
                u30(); u8()
        if fl & 0x80:
            for _ in range(pc):
                u30()
    for _ in range(u30()):               # metadata
        u30()
        n = u30()
        for _ in range(2 * n):
            u30()
    classes = u30()
    for _ in range(classes):             # instances
        u30(); u30()
        fl = u8()
        if fl & 0x08:
            u30()
        for _ in range(u30()):
            u30()
        u30()
        traits()
    for _ in range(classes):             # classes
        u30()
        traits()
    for _ in range(u30()):               # scripts
        u30()
        traits()
    for _ in range(u30()):               # method bodies
        u30(); u30(); u30(); u30(); u30()
        code_len = u30()
        i += code_len
        for _ in range(u30()):
            for _ in range(5):
                u30()
        traits()
    return out
