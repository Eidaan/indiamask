"""Text normalisation that keeps a map back to the caller's original offsets.

* Indic, Arabic-Indic and full-width digits become ASCII digits (``२३४५`` reads as ``2345``).
* Invisible characters often used to split numbers (zero-width space/joiners, word joiner,
  BOM, soft hyphen) are dropped, so ``2345\\u200b6789 0124`` is still found.

Detection runs on the normalised text; spans are mapped back so masking edits the original.
"""

from __future__ import annotations

__all__ = ["DIGIT_BLOCKS", "INVISIBLE", "normalize"]

# Start code point of each 0-9 block that is folded to ASCII.
DIGIT_BLOCKS: tuple[int, ...] = (
    0x0660,  # Arabic-Indic
    0x06F0,  # Extended Arabic-Indic (Urdu)
    0x0966,  # Devanagari
    0x09E6,  # Bengali
    0x0A66,  # Gurmukhi
    0x0AE6,  # Gujarati
    0x0B66,  # Odia
    0x0BE6,  # Tamil
    0x0C66,  # Telugu
    0x0CE6,  # Kannada
    0x0D66,  # Malayalam
    0xFF10,  # Full-width
)
INVISIBLE: frozenset[str] = frozenset("​‌‍⁠﻿­")

_DIGITS: dict[str, str] = {chr(base + i): str(i) for base in DIGIT_BLOCKS for i in range(10)}


def normalize(text: str) -> tuple[str, list[int] | None]:
    """Return ``(normalised, index_map)``.

    ``index_map[i]`` is the original index of normalised character ``i``; it has one extra
    trailing entry equal to ``len(text)``. ``None`` means the lengths are equal and offsets are
    unchanged (the common case, no allocation).
    """
    if not any(ch in INVISIBLE for ch in text):
        if any(ch in _DIGITS for ch in text):
            return "".join(_DIGITS.get(ch, ch) for ch in text), None
        return text, None
    out: list[str] = []
    index: list[int] = []
    for i, ch in enumerate(text):
        if ch in INVISIBLE:
            continue
        out.append(_DIGITS.get(ch, ch))
        index.append(i)
    index.append(len(text))
    return "".join(out), index
