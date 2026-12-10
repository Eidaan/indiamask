from __future__ import annotations

import json
import os

import pytest

from indimask import Analyzer, CustomRecognizer, Policy, PolicyError, Vault, VaultError, detect


def test_policy_roundtrip(tmp_path):
    p = Policy.from_dict(
        {
            "version": 1,
            "name": "team",
            "min_score": 0.6,
            "default_action": "redact",
            "entities": {
                "PAN": "allow",
                "PHONE": {"action": "partial", "min_score": 0.8},
                "PERSON": {"enabled": False},
            },
            "allow_values": ["27AAPFU0939F1ZV"],
            "custom": [
                {"type": "EMP_ID", "pattern": "EMP-[0-9]{6}", "context": ["employee"], "requires_context": True}
            ],
        }
    )
    assert p.action_for("PAN") == "allow"
    assert p.action_for("AADHAAR") == "redact"
    assert "PERSON" not in p.enabled_types()
    assert "EMP_ID" in p.enabled_types()
    f = tmp_path / "p.json"
    f.write_text(json.dumps(p.to_dict()))
    assert Policy.from_file(f).to_dict() == p.to_dict()
    y = tmp_path / "p.yaml"
    y.write_text("preset: display\nentities:\n  EMAIL: allow\n")
    py = Policy.from_file(y)
    assert py.default_action == "partial"
    assert py.action_for("EMAIL") == "allow"


@pytest.mark.parametrize(
    "bad",
    [
        [],
        {"nope": 1},
        {"version": 2},
        {"min_score": 2},
        {"min_score": True},
        {"default_action": "shred"},
        {"entities": {"NOT_A_TYPE": "token"}},
        {"entities": {"PAN": 5}},
        {"entities": {"PAN": {"colour": "red"}}},
        {"allow_values": "x"},
        {"custom": [{"type": "bad type", "pattern": "x"}]},
        {"custom": [{"type": "OK_TYPE"}]},
        {"custom": [{"type": "OK_TYPE", "pattern": "("}]},
        {"custom": [{"type": "OK_TYPE", "pattern": "x", "extra": 1}]},
        {"custom": ["x"]},
        {"preset": "nope"},
    ],
)
def test_policy_rejects(bad):
    with pytest.raises(PolicyError):
        Policy.from_dict(bad)


def test_custom_recognizer_context():
    a = Analyzer(custom=[CustomRecognizer("EMP_ID", "EMP-[0-9]{6}", context=("employee",), requires_context=True)])
    assert [e.type for e in a.analyze("employee EMP-123456")] == ["EMP_ID"]
    assert a.analyze("code EMP-123456") == []
    with pytest.raises(ValueError):
        CustomRecognizer("EMP_ID", "x", score=1.5)


def test_analyzer_entity_filter_and_limits():
    assert [e.type for e in detect("PAN ABCPE1234F eidaan@ybl", entities=["PAN"])] == ["PAN"]
    with pytest.raises(ValueError):
        Analyzer(entities=["NOPE"])
    with pytest.raises(ValueError):
        Analyzer(max_chars=10).analyze("x" * 11)
    with pytest.raises(TypeError):
        Analyzer().analyze(b"bytes")  # type: ignore[arg-type]
    assert Analyzer().analyze("") == []


def test_vault_json_roundtrip():
    v = Vault()
    t = v.token_for("PAN", "ABCPE1234F", "ABCPE1234F")
    v2 = Vault.from_json(v.to_json())
    assert v2.get(t) == "ABCPE1234F"
    assert v2.token_for("PAN", "ABCPE1234F", "x") == t
    assert v2.token_for("PAN", "ZZZPZ9999Z", "x") == "[PAN_2]"
    assert "ABCPE" not in repr(v2)
    assert t in v2
    assert v2.type_of(t) == "PAN"
    assert v2.types() == {"PAN"}
    v2.clear()
    assert len(v2) == 0


@pytest.mark.parametrize(
    "bad",
    [
        "{",
        "[]",
        '{"version": 9}',
        '{"version": 1}',
        '{"version":1,"entries":[{"token":"x","type":"T","key":"k","value":"v"}]}',
    ],
)
def test_vault_rejects_bad_json(bad):
    with pytest.raises(VaultError):
        Vault.from_json(bad)


def test_vault_seal_unseal_and_tamper():
    key = os.urandom(32)
    v = Vault()
    v.token_for("AADHAAR", "234567890124", "2345 6789 0124")
    blob = v.seal(key)
    assert "2345" not in blob
    assert Vault.unseal(blob, key).get("[AADHAAR_1]") == "2345 6789 0124"
    with pytest.raises(VaultError):
        Vault.unseal(blob, os.urandom(32))
    tampered = blob[:-2] + ("A" if blob[-2] != "A" else "B") + blob[-1]
    with pytest.raises(VaultError):
        Vault.unseal(tampered, key)
    for bad in ("v2.xx", "v1.AAAA", "v1.!!!", 5):
        with pytest.raises(VaultError):
            Vault.unseal(bad, key)  # type: ignore[arg-type]
    with pytest.raises(VaultError):
        v.seal(b"short")
