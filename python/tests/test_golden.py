"""The shared golden fixtures. The TypeScript package runs the same files."""

from __future__ import annotations

import json

import pytest

from indimask import Masker, Policy, StreamUnmasker, detect, unmask

from .conftest import SPEC_DIR, load_jsonl

DETECTION = load_jsonl("detection.jsonl")
MASKING = load_jsonl("masking.jsonl")
UNMASK = json.loads((SPEC_DIR / "fixtures" / "unmask.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", DETECTION, ids=[c["id"] for c in DETECTION])
def test_detection(case):
    found = detect(case["text"])
    assert [{"type": e.type, "text": e.text} for e in found] == case["expected"]
    for e in found:
        assert case["text"][e.start : e.end] == e.text
        assert 0.0 < e.score <= 1.0


@pytest.mark.parametrize("case", MASKING, ids=[c["id"] for c in MASKING])
def test_masking(case):
    r = Masker(Policy.from_dict(case["policy"]), hash_key=case.get("hash_key")).mask(case["text"])
    assert r.text == case["expected_text"]
    assert r.counts() == case["expected_counts"]


def _vault():
    return Masker().mask(UNMASK["source_text"]).vault


@pytest.mark.parametrize("case", UNMASK["unmask"], ids=[c["id"] for c in UNMASK["unmask"]])
def test_unmask(case):
    assert unmask(case["text"], _vault(), lenient=case["lenient"]) == case["expected"]


@pytest.mark.parametrize("case", UNMASK["stream"], ids=[c["id"] for c in UNMASK["stream"]])
def test_stream(case):
    s = StreamUnmasker(_vault())
    assert "".join(s.feed(c) for c in case["chunks"]) + s.flush() == case["expected"]


def test_fixture_ids_unique():
    for rows in (DETECTION, MASKING):
        ids = [c["id"] for c in rows]
        assert len(ids) == len(set(ids))
