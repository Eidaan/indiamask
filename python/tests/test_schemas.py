"""The JSON schemas in spec/ describe the files we ship and the policies we accept."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from indimask import Policy

jsonschema = pytest.importorskip("jsonschema")
yaml = pytest.importorskip("yaml")

ROOT = Path(__file__).resolve().parents[2]
SPEC = ROOT / "spec"


def _schema(name: str) -> dict[str, object]:
    schema = json.loads((SPEC / name).read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator.check_schema(schema)
    return schema


def test_entities_json_matches_schema() -> None:
    jsonschema.validate(
        json.loads((SPEC / "entities.json").read_text(encoding="utf-8")), _schema("entities.schema.json")
    )


def test_example_policy_matches_schema_and_loads() -> None:
    path = ROOT / "docs" / "examples" / "policy.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    jsonschema.validate(data, _schema("policy.schema.json"))
    p = Policy.from_file(path)
    assert p.action_for("GSTIN") == "allow"
    assert "PIN_CODE" not in p.enabled_types()
    assert {c.type for c in p.custom} == {"TICKET_ID", "EMPLOYEE_ID"}


@pytest.mark.parametrize("preset", ["llm", "logs", "display", "strict"])
def test_policy_round_trip_matches_schema(preset: str) -> None:
    doc = Policy.preset(preset).to_dict()
    jsonschema.validate(doc, _schema("policy.schema.json"))
    assert Policy.from_dict(doc).to_dict() == doc


def test_schema_rejects_unknown_keys() -> None:
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate({"version": 1, "actions": "token"}, _schema("policy.schema.json"))
