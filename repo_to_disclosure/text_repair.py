"""Repair common UTF-8-as-GBK/ANSI mojibake in generated Chinese text."""

from __future__ import annotations

from functools import lru_cache


MOJIBAKE_MARKERS = frozenset(
    "鎶鏈搴曗鍧愭爣绯诲強璁＄畻鍏紡淇濆畧鐗堬細鏍囧噯璇︾粏"
    "鎻忚堪绠楁硶娴佺▼鍦ㄤ腑鐨勫拰涓嶅寘鍚婧愮爜鍙傝€冪洰褰"
    "杈撳嚭妯″潡淇℃伅椋庨櫓鐢熸垚"
)


@lru_cache(maxsize=1)
def _reverse_gb18030_2byte_map() -> dict[str, bytes]:
    """Map characters produced by mistaken GBK/GB18030 decoding to bytes.

    Most corrupted strings in this repository look like UTF-8 bytes decoded as
    a Chinese legacy encoding, sometimes with byte 0x80 displayed as Euro. The
    standard encoder is not a perfect inverse for those characters, so we build
    a shortest two-byte reverse table from the decoder instead.
    """
    mapping: dict[str, bytes] = {chr(i): bytes([i]) for i in range(0x80)}
    mapping["€"] = b"\x80"
    mapping["�"] = b"\x80"
    for first in range(0x81, 0xFF):
        for second in range(0x40, 0xFF):
            if second == 0x7F:
                continue
            pair = bytes([first, second])
            try:
                char = pair.decode("gb18030")
            except UnicodeDecodeError:
                continue
            mapping.setdefault(char, pair)
    return mapping


def _mojibake_score(text: str) -> int:
    score = 0
    for char in text:
        if char in {"€", "�"} or "\ue000" <= char <= "\uf8ff":
            score += 5
        elif char in MOJIBAKE_MARKERS:
            score += 1
    return score


def _cjk_count(text: str) -> int:
    return sum(1 for char in text if "\u4e00" <= char <= "\u9fff")


def _repair_line(line: str) -> str:
    if _mojibake_score(line) < 2:
        return line

    mapping = _reverse_gb18030_2byte_map()
    raw = bytearray()
    for char in line:
        encoded = mapping.get(char)
        if encoded is None:
            return line
        raw.extend(encoded)

    try:
        repaired = bytes(raw).decode("utf-8")
    except UnicodeDecodeError:
        repaired = bytes(raw).decode("utf-8", errors="replace")

    if "�" in repaired:
        return line
    if _mojibake_score(repaired) >= _mojibake_score(line):
        return line
    if _cjk_count(repaired) == 0 and _cjk_count(line) > 0:
        return line
    return repaired


def repair_mojibake(text: str) -> str:
    """Return text with common generated Chinese mojibake repaired.

    The repair is intentionally conservative and line-oriented so normal source
    excerpts, formulas, paths, JSON keys, and already-correct Chinese text are
    left alone.
    """
    return "\n".join(_repair_line(line) for line in text.split("\n"))

