from __future__ import annotations

import threading

import pytest

from indimask import (
    Masker,
    MaskingError,
    Policy,
    StreamUnmasker,
    Vault,
    canonical,
    mask,
    mask_json,
    unmask,
)

TEXT = "PAN ABCPE1234F, Aadhaar 2345 6789 0124, UPI eidaan@ybl"


def test_roundtrip_restores_original():
    r = mask(TEXT)
    assert "ABCPE1234F" not in r.text
    assert unmask(r.text, r.vault) == TEXT


def test_shared_vault_keeps_tokens_stable_across_calls():
    v = Vault()
    a = mask("PAN ABCPE1234F", vault=v)
    b = mask("again abcpe1234f? no, ABCPE1234F", vault=v)
    assert a.text == "PAN [PAN_1]"
    assert b.text.endswith("[PAN_1]")
    assert len(v) == 1


def test_audit_has_no_values():
    r = mask(TEXT)
    audit = r.audit()
    flat = repr(audit)
    assert "ABCPE1234F" not in flat
    assert "eidaan" not in flat
    assert audit["entities"] == {"AADHAAR": 1, "PAN": 1, "UPI_ID": 1}
    assert audit["actions"] == {"token": 3}
    assert r.found


def test_hash_needs_key():
    with pytest.raises(MaskingError):
        Masker(Policy.preset("logs"))
    with pytest.raises(MaskingError):
        Masker(Policy.from_dict({"entities": {"PAN": "hash"}}))


def test_hash_stable_and_keyed():
    a = mask("PAN ABCPE1234F", policy=Policy.preset("logs"), hash_key=b"k1").text
    b = mask("PAN ABCPE1234F", policy=Policy.preset("logs"), hash_key="k1").text
    c = mask("PAN ABCPE1234F", policy=Policy.preset("logs"), hash_key=b"k2").text
    assert a == b != c


def test_mask_json_shares_vault_and_skips_keys():
    data = {"id": "ABCPE1234F", "user": {"pan": "ABCPE1234F", "phones": ["9876543210", 42, None]}, "ok": True}
    r = mask_json(data)
    assert r.value["user"]["pan"] == "[PAN_1]"
    assert r.value["id"] == "[PAN_1]"
    assert r.value["user"]["phones"][1:] == [42, None]
    assert r.counts() == {"PAN": 2, "PHONE": 1}
    r2 = Masker().mask_json(data, skip_keys=["id"])
    assert r2.value["id"] == "ABCPE1234F"
    assert r2.audit()["total"] == 2


def test_mask_json_depth_limit():
    deep: list = []
    cur = deep
    for _ in range(70):
        nxt: list = []
        cur.append(nxt)
        cur = nxt
    with pytest.raises(MaskingError):
        mask_json(deep)


def test_canonical_forms():
    assert canonical("AADHAAR", "2345 6789 0124") == canonical("AADHAAR", "२३४५-६७८९-०१२४") == "234567890124"
    assert canonical("PHONE", "+91 98765 43210") == "9876543210"
    assert canonical("EMAIL", " A@B.com ") == "a@b.com"
    assert canonical("UNKNOWN_CUSTOM", "  a   b ") == "a b"


def test_threads_share_one_vault_safely():
    v = Vault()
    m = Masker()
    errors: list[BaseException] = []

    def work(i: int) -> None:
        try:
            for _ in range(50):
                m.mask(f"call 98765{i:05d} and PAN ABCPE1234F", vault=v)
        except BaseException as exc:  # pragma: no cover
            errors.append(exc)

    threads = [threading.Thread(target=work, args=(i,)) for i in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert not errors
    pans = [t for t in v if t.startswith("[PAN_")]
    assert pans == ["[PAN_1]"]


def test_stream_unmasker_long_text_and_no_token():
    r = mask(TEXT)
    s = StreamUnmasker(r.vault)
    reply = "Okay: [PAN_1] / [UPI_ID_1] / [AADHAAR_1] and some trailing words"
    out = "".join(s.feed(reply[i : i + 3]) for i in range(0, len(reply), 3)) + s.flush()
    assert out == unmask(reply, r.vault)
    assert StreamUnmasker(Vault()).feed("plain") == ""


def test_unmask_empty_vault_is_noop():
    assert unmask("[PAN_1]", Vault()) == "[PAN_1]"


def test_partial_styles():
    p = Policy.preset("display")
    assert mask("Name: Eidaan Ansari", policy=p).text == "Name: E*** A***"
    assert mask("IFSC SBIN0001234", policy=p).text == "IFSC [IFSC]"


def test_unmask_json_escape_keeps_json_valid():
    import json

    v = Vault()
    tok = v.token_for("PERSON", 'mansi "m" sharma', 'Mansi "M" Sharma\\')
    args = '{"name": "' + tok + '"}'
    assert json.loads(unmask(args, v, json_escape=True)) == {"name": 'Mansi "M" Sharma\\'}
    s = StreamUnmasker(v, json_escape=True)
    assert json.loads(s.feed(args[:12]) + s.feed(args[12:]) + s.flush())["name"] == 'Mansi "M" Sharma\\'


def test_module_mask_json_skip_keys():
    from indimask import mask_json

    r = mask_json({"pan": "ABCPE1234F", "id": "ABCPE1234F"}, skip_keys=["id"])
    assert r.value == {"pan": "[PAN_1]", "id": "ABCPE1234F"}
