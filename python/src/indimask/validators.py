"""Checksum and structure validators.

Each validator receives the matched (normalised) value and the spec lists, and returns either
``None`` (reject the match) or an integer score adjustment in points (0 to 100 scale).
The TypeScript package implements the same functions with the same results.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping

__all__ = [
    "VALIDATORS",
    "gstin_check_char",
    "luhn_ok",
    "verhoeff_check_digit",
    "verhoeff_ok",
]

Lists = Mapping[str, frozenset[str]]
Validator = Callable[[str, Lists], "int | None"]

_D = (
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9),
    (1, 2, 3, 4, 0, 6, 7, 8, 9, 5),
    (2, 3, 4, 0, 1, 7, 8, 9, 5, 6),
    (3, 4, 0, 1, 2, 8, 9, 5, 6, 7),
    (4, 0, 1, 2, 3, 9, 5, 6, 7, 8),
    (5, 9, 8, 7, 6, 0, 4, 3, 2, 1),
    (6, 5, 9, 8, 7, 1, 0, 4, 3, 2),
    (7, 6, 5, 9, 8, 2, 1, 0, 4, 3),
    (8, 7, 6, 5, 9, 3, 2, 1, 0, 4),
    (9, 8, 7, 6, 5, 4, 3, 2, 1, 0),
)
_P = (
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9),
    (1, 5, 7, 6, 2, 8, 3, 0, 9, 4),
    (5, 8, 0, 3, 7, 9, 6, 1, 4, 2),
    (8, 9, 1, 6, 0, 4, 3, 5, 2, 7),
    (9, 4, 5, 3, 1, 2, 6, 8, 7, 0),
    (4, 2, 8, 6, 5, 7, 3, 9, 0, 1),
    (2, 7, 9, 3, 8, 0, 6, 4, 1, 5),
    (7, 0, 4, 6, 9, 1, 3, 2, 5, 8),
)
_INV = (0, 4, 3, 2, 1, 5, 6, 7, 8, 9)
_B36 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def _digits(value: str) -> str:
    return "".join(ch for ch in value if "0" <= ch <= "9")


def _alnum_upper(value: str) -> str:
    return "".join(ch for ch in value.upper() if ch.isascii() and ch.isalnum())


def verhoeff_ok(digits: str) -> bool:
    """True when ``digits`` ends in a valid Verhoeff check digit."""
    c = 0
    for i, ch in enumerate(reversed(digits)):
        c = _D[c][_P[i % 8][ord(ch) - 48]]
    return c == 0


def verhoeff_check_digit(digits: str) -> str:
    """The Verhoeff check digit to append to ``digits``."""
    c = 0
    for i, ch in enumerate(reversed(digits)):
        c = _D[c][_P[(i + 1) % 8][ord(ch) - 48]]
    return str(_INV[c])


def luhn_ok(digits: str) -> bool:
    total = 0
    for i, ch in enumerate(reversed(digits)):
        n = ord(ch) - 48
        if i % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return total % 10 == 0


def gstin_check_char(first14: str) -> str:
    """Mod-36 check character for the first 14 characters of a GSTIN."""
    total = 0
    for i, ch in enumerate(first14.upper()):
        product = _B36.index(ch) * (1 if i % 2 == 0 else 2)
        total += product // 36 + product % 36
    return _B36[(36 - total % 36) % 36]


def _case_penalty(value: str) -> int:
    return 0 if value == value.upper() else -40


def v_aadhaar(value: str, lists: Lists) -> int | None:
    d = _digits(value)
    if len(d) != 12 or d[0] in "01" or len(set(d)) == 1 or not verhoeff_ok(d):
        return None
    if d[:2] == "91" and d[2] in "6789" and len(value.strip()) == 12:
        return -20  # also reads as +91 and a mobile number; let phone context decide
    return 0


def v_aadhaar_vid(value: str, lists: Lists) -> int | None:
    d = _digits(value)
    if len(d) != 16 or len(set(d)) == 1 or not verhoeff_ok(d):
        return None
    return 0


def v_upper_or_context(value: str, lists: Lists) -> int | None:
    return _case_penalty(value)


def v_gstin(value: str, lists: Lists) -> int | None:
    g = value.upper()
    if len(g) != 15 or g[:2] not in lists.get("gst_state_codes", frozenset()):
        return None
    if g[5] not in lists.get("pan_holder_types", frozenset()):
        return None
    if any(ch not in _B36 for ch in g) or gstin_check_char(g[:14]) != g[14]:
        return None
    return _case_penalty(value) // 2


def v_ifsc(value: str, lists: Lists) -> int | None:
    bonus = 40 if value[:4].upper() in lists.get("ifsc_bank_codes", frozenset()) else 0
    return bonus + _case_penalty(value)


def v_bank_account(value: str, lists: Lists) -> int | None:
    d = _digits(value)
    if not 9 <= len(d) <= 18 or len(set(d)) == 1:
        return None
    return 0


def v_upi(value: str, lists: Lists) -> int | None:
    handle, _, psp = value.rpartition("@")
    psp = psp.lower()
    if psp in ("abdm", "sbx") or not handle:
        return None
    return 45 if psp in lists.get("upi_psp_handles", frozenset()) else 0


def v_phone(value: str, lists: Lists) -> int | None:
    d = _digits(value)
    prefixed = True
    if len(d) == 14 and d.startswith("0091"):
        d = d[4:]
    elif len(d) == 12 and d.startswith("91"):
        d = d[2:]
    elif len(d) == 11 and d.startswith("0"):
        d = d[1:]
    else:
        prefixed = value.lstrip().startswith("+")
    if len(d) != 10 or d[0] not in "6789" or len(set(d)) <= 2:
        return None
    v = value.strip()
    if v[:2] == "91" and v[2:3].isdigit():
        return -15  # "91" glued to 10 digits looks like any 12-digit reference; needs context
    return 20 if prefixed else 0


def _iin(d: str) -> int | None:
    """Score adjustment for the card prefix: 0 for major networks, -35 for Maestro-only
    ranges (often bank account numbers), None for no known network."""
    if d[0] == "4":
        return 0  # Visa
    two = int(d[:2])
    four = int(d[:4])
    if 51 <= two <= 55 or 2221 <= four <= 2720:
        return 0  # Mastercard
    if two in (34, 37, 36, 38, 30, 35):
        return 0  # Amex, Diners, JCB
    if two in (60, 65, 81, 82) or d[:3] == "508" or d[:4] == "6011" or 644 <= int(d[:3]) <= 649:
        return 0  # RuPay, Discover
    if two == 50 or 56 <= two <= 69:
        return -35  # Maestro
    return None


def v_card(value: str, lists: Lists) -> int | None:
    d = _digits(value)
    if not 13 <= len(d) <= 19 or len(set(d)) == 1 or not luhn_ok(d):
        return None
    return _iin(d)


def v_driving_licence(value: str, lists: Lists) -> int | None:
    a = _alnum_upper(value)
    if len(a) != 15 or a[:2] not in lists.get("state_codes", frozenset()):
        return None
    year = int(a[4:8])
    if not 1950 <= year <= 2099:
        return None
    return _case_penalty(value)


def v_vehicle(value: str, lists: Lists) -> int | None:
    a = _alnum_upper(value)
    if "BH" in a[2:4] and a[:2].isdigit():
        return _case_penalty(value)
    if a[:2] not in lists.get("state_codes", frozenset()):
        return None
    return _case_penalty(value)


def v_person(value: str, lists: Lists) -> int | None:
    stop = lists.get("person_stopwords", frozenset())
    words = [w for w in value.replace(" ", " ").split(" ") if w]
    if not words:
        return None
    if any(w.lower().strip(".'") in stop for w in words):
        return None
    if len(words) == 1 and len(words[0].strip(".'")) < 2:
        return None
    return 0


VALIDATORS: dict[str, Validator] = {
    "aadhaar": v_aadhaar,
    "aadhaar_vid": v_aadhaar_vid,
    "upper_or_context": v_upper_or_context,
    "gstin": v_gstin,
    "ifsc": v_ifsc,
    "bank_account": v_bank_account,
    "upi": v_upi,
    "phone": v_phone,
    "card": v_card,
    "driving_licence": v_driving_licence,
    "vehicle": v_vehicle,
    "person": v_person,
}
