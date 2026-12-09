"""Find and replace the text strings inside AMF3 data files (images/locale/ru/amf/*.amf).

AMF3 stores each distinct string once ("inline") and later uses of it as a reference
to its position in a string table. Nothing in the format points at byte offsets, so a
string can be rewritten at a different length by splicing in new bytes and a new
length header: the string table keeps the same entries in the same order.

walk(data) parses the whole file and returns every inline string with its byte span.
replace(data, mapping) rewrites the strings found in mapping (exact whole-string match).
A replacement must not be empty: AMF3 never puts "" in the string table, so an empty
replacement would shift every later reference.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass


class AmfError(ValueError):
    pass


@dataclass
class Span:
    start: int        # where the length header starts
    text_start: int   # where the UTF-8 bytes start
    end: int          # one past the last byte
    text: str
    role: str         # "value", "key" (object/array key or trait name), "class", "xml"
    field: str = ""   # for values: the object key / trait name this value belongs to


class _Walker:
    def __init__(self, data: bytes):
        self.b = data
        self.i = 0
        self.table: list[str] = []  # string table (inline non-empty strings, in order)
        self.field = ""
        self.objects = 0          # object table size
        self.traits: list[tuple[bool, bool, list[str]]] = []  # (externalizable, dynamic, sealed names)
        self.trait_class: list[str] = []
        self.spans: list[Span] = []

    def u8(self) -> int:
        if self.i >= len(self.b):
            raise AmfError(f"unexpected end of data at {self.i}")
        v = self.b[self.i]
        self.i += 1
        return v

    def u29(self) -> int:
        v = 0
        for n in range(4):
            byte = self.u8()
            if n < 3:
                v = (v << 7) | (byte & 0x7F)
                if not byte & 0x80:
                    return v
            else:
                v = (v << 8) | byte
        return v

    def string(self, role: str) -> str:
        """Reads a string (inline or reference) and returns its text."""
        start = self.i
        h = self.u29()
        if not h & 1:
            ref = h >> 1
            if ref >= len(self.table):
                raise AmfError(f"bad string reference {ref} at {start}")
            return self.table[ref]
        n = h >> 1
        text_start = self.i
        self.i += n
        if self.i > len(self.b):
            raise AmfError(f"string runs past the end at {start}")
        if n:
            raw = self.b[text_start:self.i]
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                text = raw.decode("utf-8", "replace")
            self.spans.append(Span(start, text_start, self.i, text, role,
                                   self.field if role == "value" else ""))
            self.table.append(text)
            return text
        return ""

    def value(self) -> None:
        marker = self.u8()
        if marker in (0, 1, 2, 3):
            return
        if marker == 4:
            self.u29()
        elif marker == 5:
            self.i += 8
        elif marker == 6:
            self.string("value")
        elif marker in (7, 0x0B):  # XMLDocument / XML: object table, UTF-8 inline
            start = self.i
            h = self.u29()
            if h & 1:
                n = h >> 1
                text_start = self.i
                self.i += n
                self.spans.append(Span(start, text_start, self.i,
                                       self.b[text_start:self.i].decode("utf-8", "replace"), "xml"))
                self.objects += 1
        elif marker == 8:  # Date
            h = self.u29()
            if h & 1:
                self.i += 8
                self.objects += 1
        elif marker == 9:  # Array
            h = self.u29()
            if not h & 1:
                return
            self.objects += 1
            dense = h >> 1
            parent = self.field
            while True:
                key = self.string("key")
                if key == "":
                    break
                self.field = key
                self.value()
            self.field = parent
            for _ in range(dense):
                self.value()
        elif marker == 0x0A:
            self.object()
        elif marker == 0x0C:  # ByteArray
            h = self.u29()
            if h & 1:
                self.i += h >> 1
                self.objects += 1
        elif marker in (0x0D, 0x0E, 0x0F):  # Vector<int>, Vector<uint>, Vector<Number>
            h = self.u29()
            if h & 1:
                self.objects += 1
                self.i += 1 + (h >> 1) * (8 if marker == 0x0F else 4)
        elif marker == 0x10:  # Vector<Object>
            h = self.u29()
            if h & 1:
                self.objects += 1
                self.i += 1
                self.string("class")
                for _ in range(h >> 1):
                    self.value()
        elif marker == 0x11:  # Dictionary
            h = self.u29()
            if h & 1:
                self.objects += 1
                self.i += 1
                for _ in range(h >> 1):
                    self.value()
                    self.value()
        else:
            raise AmfError(f"unknown AMF3 marker 0x{marker:02x} at {self.i - 1}")

    def object(self) -> None:
        h = self.u29()
        if not h & 1:
            return  # object reference
        self.objects += 1
        if not h & 2:  # traits reference
            ext, dyn, names = self.traits[h >> 2]
            cls = self.trait_class[h >> 2]
        else:
            ext = bool(h & 4)
            dyn = bool(h & 8)
            count = h >> 4
            cls = self.string("class")
            names = [] if ext else [self.string("key") for _ in range(count)]
            self.traits.append((ext, dyn, names))
            self.trait_class.append(cls)
        if ext:
            if cls in ("flex.messaging.io.ArrayCollection", "flex.messaging.io.ObjectProxy"):
                self.value()
                return
            raise AmfError(f"externalizable class {cls!r} can't be parsed")
        parent = self.field
        for name in names:
            self.field = name
            self.value()
        if dyn:
            while True:
                key = self.string("key")
                if key == "":
                    break
                self.field = key
                self.value()
        self.field = parent


def walk(data: bytes) -> list[Span]:
    """Every inline string in an AMF3 file, in file order. Raises AmfError if unparsable."""
    w = _Walker(data)
    while w.i < len(data):
        w.value()
    if w.i != len(data):
        raise AmfError("trailing bytes")
    return w.spans


def _u29_bytes(v: int) -> bytes:
    if v < 0x80:
        return bytes([v])
    if v < 0x4000:
        return bytes([(v >> 7) | 0x80, v & 0x7F])
    if v < 0x200000:
        return bytes([(v >> 14) | 0x80, ((v >> 7) & 0x7F) | 0x80, v & 0x7F])
    if v < 0x40000000:
        return bytes([(v >> 22) | 0x80, ((v >> 15) & 0x7F) | 0x80, ((v >> 8) & 0x7F) | 0x80, v & 0xFF])
    raise AmfError("string too long for AMF3")


def replace(data: bytes, mapping: dict[str, str], roles=("value", "xml")) -> tuple[bytes, int]:
    """Rewrite strings whose whole text is a key of mapping. Returns (new data, count)."""
    out = bytearray()
    pos = count = 0
    for s in walk(data):
        if s.role not in roles or s.text not in mapping:
            continue
        new = mapping[s.text]
        if not new:
            raise AmfError(f"empty replacement for {s.text[:40]!r}")
        raw = new.encode("utf-8")
        out += data[pos:s.start]
        out += _u29_bytes((len(raw) << 1) | 1) + raw
        pos = s.end
        count += 1
    out += data[pos:]
    return bytes(out), count
