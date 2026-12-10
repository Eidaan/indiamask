from __future__ import annotations

import base64
import hashlib
import logging

import pytest
from fastapi.testclient import TestClient

from indimask.server import Settings, create_app
from indimask.server.settings import SettingsError

KEY = "test-api-key-not-secret"
VKEY = bytes(range(32))
TEXT = "Name: Eidaan Ansari, PAN ABCPE1234F, mobile +91 98765 43210"


@pytest.fixture
def client() -> TestClient:
    s = Settings(api_keys=(KEY,), vault_key=VKEY, hash_key="h", max_body_bytes=4096, max_batch=3)
    return TestClient(create_app(s))


H = {"Authorization": f"Bearer {KEY}"}


def test_auth_required(client: TestClient) -> None:
    assert client.post("/v1/mask", json={"text": "x"}).status_code == 401
    assert client.post("/v1/mask", json={"text": "x"}, headers={"Authorization": "Bearer nope"}).status_code == 401
    assert client.post("/v1/mask", json={"text": "x"}, headers={"X-API-Key": KEY}).status_code == 200


def test_hashed_key_and_anonymous() -> None:
    digest = hashlib.sha256(b"k2").hexdigest()
    c = TestClient(create_app(Settings(api_keys=(f"sha256:{digest}",), vault_key=VKEY)))
    assert c.get("/v1/entities", headers={"X-API-Key": "k2"}).status_code == 200
    assert c.get("/v1/entities", headers={"X-API-Key": "k3"}).status_code == 401
    anon = TestClient(create_app(Settings(allow_anonymous=True, vault_key=VKEY)))
    assert anon.get("/v1/entities").status_code == 200


def test_refuses_to_start_without_keys() -> None:
    with pytest.raises(SettingsError):
        Settings(vault_key=VKEY)


def test_mask_unmask_roundtrip_and_stable_tokens(client: TestClient) -> None:
    r = client.post("/v1/mask", json={"text": TEXT}, headers=H)
    assert r.status_code == 200
    body = r.json()
    assert body["text"] == "Name: [PERSON_1], PAN [PAN_1], mobile [PHONE_1]"
    assert "ABCPE" not in r.text.replace(body["vault"], "")
    assert body["audit"]["total"] == 3
    assert r.headers["x-request-id"]
    assert r.headers["cache-control"] == "no-store"
    r2 = client.post(
        "/v1/mask", json={"text": "PAN ABCPE1234F again, UPI eidaan@ybl", "vault": body["vault"]}, headers=H
    )
    assert r2.json()["text"] == "PAN [PAN_1] again, UPI [UPI_ID_1]"
    u = client.post("/v1/unmask", json={"text": "Sent [PAN_1] to UPI_ID_1", "vault": r2.json()["vault"]}, headers=H)
    assert u.json()["text"] == "Sent ABCPE1234F to eidaan@ybl"
    strict = client.post(
        "/v1/unmask", json={"text": "UPI_ID_1", "vault": r2.json()["vault"], "strict": True}, headers=H
    )
    assert strict.json()["text"] == "UPI_ID_1"


def test_tampered_vault(client: TestClient) -> None:
    v = client.post("/v1/mask", json={"text": TEXT}, headers=H).json()["vault"]
    bad = v[:-4] + ("AAAA" if not v.endswith("AAAA") else "BBBB")
    r = client.post("/v1/unmask", json={"text": "x", "vault": bad}, headers=H)
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "invalid_vault"
    other = TestClient(create_app(Settings(api_keys=(KEY,), vault_key=b"\x01" * 32)))
    assert other.post("/v1/unmask", json={"text": "x", "vault": v}, headers=H).status_code == 400


def test_policies(client: TestClient) -> None:
    r = client.post("/v1/mask", json={"text": "PAN ABCPE1234F", "policy": "strict"}, headers=H)
    assert r.json()["text"] == "PAN [PAN]"
    r = client.post("/v1/mask", json={"text": "PAN ABCPE1234F", "policy": "logs"}, headers=H)
    assert r.json()["text"].startswith("PAN [PAN:")
    r = client.post("/v1/mask", json={"text": "PAN ABCPE1234F", "policy": {"entities": {"PAN": "allow"}}}, headers=H)
    assert r.json()["text"] == "PAN ABCPE1234F"
    r = client.post("/v1/mask", json={"text": "x", "policy": {"default_action": "shred"}}, headers=H)
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "invalid_policy"
    locked = TestClient(create_app(Settings(api_keys=(KEY,), vault_key=VKEY, allow_request_policy=False)))
    assert locked.post("/v1/mask", json={"text": "x", "policy": "strict"}, headers=H).status_code == 403


def test_detect(client: TestClient) -> None:
    r = client.post("/v1/detect", json={"text": TEXT}, headers=H).json()
    assert [e["type"] for e in r["entities"]] == ["PERSON", "PAN", "PHONE"]
    assert "text" not in r["entities"][0]
    r = client.post("/v1/detect", json={"text": TEXT, "entities": ["PAN"], "include_text": True}, headers=H).json()
    assert r["entities"] == [{"type": "PAN", "start": 25, "end": 35, "score": 1.0, "text": "ABCPE1234F"}]
    bad = client.post("/v1/detect", json={"text": "x", "entities": ["NOPE"]}, headers=H)
    assert bad.status_code == 400


def test_json_and_batch(client: TestClient) -> None:
    r = client.post(
        "/v1/mask/json",
        json={"data": {"id": "ABCPE1234F", "pan": "ABCPE1234F", "n": [1, "9876543210"]}, "skip_keys": ["id"]},
        headers=H,
    ).json()
    assert r["data"] == {"id": "ABCPE1234F", "pan": "[PAN_1]", "n": [1, "[PHONE_1]"]}
    b = client.post("/v1/mask/batch", json={"items": ["PAN ABCPE1234F", "again ABCPE1234F"]}, headers=H).json()
    assert [x["text"] for x in b["results"]] == ["PAN [PAN_1]", "again [PAN_1]"]
    assert b["audit"]["total"] == 2
    too_many = client.post("/v1/mask/batch", json={"items": ["a"] * 4}, headers=H)
    assert too_many.json()["error"]["code"] == "batch_too_large"
    deep: list[object] = []
    cur = deep
    for _ in range(70):
        nxt: list[object] = []
        cur.append(nxt)
        cur = nxt
    assert client.post("/v1/mask/json", json={"data": deep}, headers=H).status_code == 400


def test_limits_and_validation_do_not_echo_input(client: TestClient) -> None:
    big = client.post("/v1/mask", json={"text": "a" * 5000}, headers=H)
    assert big.status_code == 413
    chunked = client.post(
        "/v1/mask", content=iter([b'{"text": "', b"a" * 5000, b'"}']), headers={**H, "Content-Type": "application/json"}
    )
    assert chunked.status_code == 413
    bad = client.post("/v1/mask", json={"text": "ABCPE1234F", "extra": "ABCPE1234F"}, headers=H)
    assert bad.status_code == 422
    assert "ABCPE" not in bad.text
    assert client.get("/nope").status_code == 404


def test_probes_and_metrics(client: TestClient, caplog: pytest.LogCaptureFixture) -> None:
    assert client.get("/healthz").json() == {"status": "ok"}
    assert client.get("/readyz").json()["status"] == "ready"
    with caplog.at_level(logging.INFO, logger="indimask.access"):
        client.post("/v1/mask", json={"text": TEXT}, headers=H)
    assert "ABCPE" not in caplog.text
    assert '"PAN": 1' in caplog.text
    m = client.get("/metrics").text
    assert 'indimask_entities_total{type="PAN"}' in m
    assert "indimask_request_seconds_bucket" in m
    assert client.get("/docs").status_code == 404


def test_settings_from_env(tmp_path: object) -> None:
    key = base64.b64encode(VKEY).decode()
    s = Settings.from_env(
        {
            "INDIMASK_API_KEYS": "a, b",
            "INDIMASK_VAULT_KEY": key,
            "INDIMASK_CORS_ORIGINS": "https://x.test",
            "INDIMASK_DOCS": "1",
        }
    )
    assert s.api_keys == ("a", "b")
    assert s.vault_key == VKEY
    assert not s.ephemeral_vault_key
    assert s.docs
    c = TestClient(create_app(s))
    assert c.get("/docs").status_code == 200
    pre = c.options("/v1/mask", headers={"Origin": "https://x.test", "Access-Control-Request-Method": "POST"})
    assert pre.headers["access-control-allow-origin"] == "https://x.test"
    url = Settings.from_env(
        {"INDIMASK_ALLOW_ANONYMOUS": "true", "INDIMASK_VAULT_KEY": base64.urlsafe_b64encode(b"\xff" * 32).decode()}
    )
    assert url.vault_key == b"\xff" * 32
    eph = Settings.from_env({"INDIMASK_ALLOW_ANONYMOUS": "yes"})
    assert eph.ephemeral_vault_key
    assert eph.vault_key is not None
    for bad in ("short", "!!!"):
        with pytest.raises(SettingsError):
            Settings.from_env({"INDIMASK_ALLOW_ANONYMOUS": "1", "INDIMASK_VAULT_KEY": bad})
    with pytest.raises(SettingsError):
        Settings(allow_anonymous=True, max_body_bytes=10)
    with pytest.raises(SettingsError):
        Settings(allow_anonymous=True, vault_key=b"x")
