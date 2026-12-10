from __future__ import annotations

import json

from indimask import ENTITY_TYPES
from indimask._spec import load_spec
from indimask.validators import VALIDATORS


def test_bundled_spec_matches_source(spec_dir):
    from importlib import resources

    bundled = resources.files("indimask").joinpath("data/entities.json").read_text(encoding="utf-8")
    assert json.loads(bundled) == json.loads((spec_dir / "entities.json").read_text(encoding="utf-8")), (
        "python/src/indimask/data/entities.json is stale: run `python python/scripts/sync_spec.py`"
    )


def test_every_validator_exists():
    for e in load_spec().entities:
        assert e.validator is None or e.validator in VALIDATORS, e.type


def test_types_unique_and_upper():
    assert len(ENTITY_TYPES) == len(set(ENTITY_TYPES)) == 20
    assert all(t == t.upper() for t in ENTITY_TYPES)


def test_every_type_has_a_positive_golden_case(spec_dir):
    seen = set()
    for line in (spec_dir / "fixtures" / "detection.jsonl").read_text(encoding="utf-8").splitlines():
        seen |= {x["type"] for x in json.loads(line)["expected"]}
    assert seen == set(ENTITY_TYPES)
