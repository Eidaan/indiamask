from __future__ import annotations

import itertools
import random

from hypothesis import given, settings
from hypothesis import strategies as st

from indimask import detect
from indimask.validators import gstin_check_char, luhn_ok, verhoeff_check_digit, verhoeff_ok

digits = st.text(alphabet="0123456789", min_size=1, max_size=30)


@given(digits)
def test_verhoeff_roundtrip(d):
    assert verhoeff_ok(d + verhoeff_check_digit(d))


@given(st.text(alphabet="0123456789", min_size=11, max_size=11).filter(lambda s: s[0] in "23456789"))
@settings(max_examples=300)
def test_every_valid_aadhaar_is_found(base):
    num = base + verhoeff_check_digit(base)
    if len(set(num)) == 1:
        return
    spaced = f"{num[:4]} {num[4:8]} {num[8:]}"
    assert [e.type for e in detect(f"Aadhaar {spaced}")] == ["AADHAAR"]


@given(
    st.text(alphabet="0123456789", min_size=11, max_size=11).filter(lambda s: s[0] in "23456789"), st.integers(0, 11)
)
@settings(max_examples=300)
def test_single_digit_error_is_caught(base, pos):
    num = list(base + verhoeff_check_digit(base))
    num[pos] = str((int(num[pos]) + 1 + random.Random(pos).randrange(9)) % 10)
    bad = "".join(num)
    assert not verhoeff_ok(bad)


def test_luhn_known():
    assert luhn_ok("4111111111111111")
    assert not luhn_ok("4111111111111112")


def test_gstin_known():
    assert gstin_check_char("27AAPFU0939F1Z") == "V"
    assert gstin_check_char("29AAGCB7383J1Z") == "4"


@given(st.text(max_size=400))
@settings(max_examples=400)
def test_detect_never_crashes_and_spans_are_exact(text):
    for e in detect(text):
        assert text[e.start : e.end] == e.text
        assert e.start < e.end


@given(st.text(alphabet="0123456789 -​०१२ABCPEFZ@.ybl", max_size=200))
@settings(max_examples=400)
def test_spans_non_overlapping(text):
    found = detect(text)
    for a, b in itertools.pairwise(found):
        assert a.end <= b.start
