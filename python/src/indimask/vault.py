"""The reversible mapping between tokens like ``[AADHAAR_1]`` and the real values.

A vault lives in the caller's memory. It can be serialised (``to_dict``) and, with the
``crypto`` extra, sealed with AES-256-GCM so a stateless server can hand it to the client and
take it back later without ever storing it.
"""

from __future__ import annotations

import base64
import json
import os
import re
import threading
from collections.abc import Iterator
from typing import Any

__all__ = ["TOKEN_RE", "Vault", "VaultError", "format_token"]

TOKEN_RE = re.compile(r"\[([A-Z][A-Z0-9_]*?)_([0-9]+)\]")


class VaultError(ValueError):
    """Raised for a corrupt, tampered or wrongly keyed vault."""


def format_token(type_: str, n: int) -> str:
    return f"[{type_}_{n}]"


class Vault:
    """Thread-safe token store. The same value always gets the same token within a vault."""

    VERSION = 1

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._by_key: dict[tuple[str, str], str] = {}
        self._values: dict[str, str] = {}
        self._types: dict[str, str] = {}
        self._counters: dict[str, int] = {}

    def __len__(self) -> int:
        return len(self._values)

    def __contains__(self, token: object) -> bool:
        return token in self._values

    def __iter__(self) -> Iterator[str]:
        return iter(list(self._values))

    def __repr__(self) -> str:  # never print values
        return f"<Vault tokens={len(self)}>"

    def token_for(self, type_: str, canonical: str, original: str, avoid: str = "") -> str:
        """Get or allocate the token for a value. ``avoid`` is text the token must not already
        appear in (so a token never collides with literal text in the input)."""
        key = (type_, canonical)
        with self._lock:
            tok = self._by_key.get(key)
            if tok is not None:
                return tok
            n = self._counters.get(type_, 0)
            while True:
                n += 1
                tok = format_token(type_, n)
                if tok not in self._values and tok not in avoid:
                    break
            self._counters[type_] = n
            self._by_key[key] = tok
            self._values[tok] = original
            self._types[tok] = type_
            return tok

    def get(self, token: str) -> str | None:
        return self._values.get(token)

    def type_of(self, token: str) -> str | None:
        return self._types.get(token)

    def types(self) -> set[str]:
        return set(self._types.values())

    def clear(self) -> None:
        with self._lock:
            self._by_key.clear()
            self._values.clear()
            self._types.clear()
            self._counters.clear()

    # ----- serialisation -----

    def to_dict(self) -> dict[str, Any]:
        """Plain dict including the real values. Treat it as sensitive data."""
        with self._lock:
            inv = {tok: key for key, tok in self._by_key.items()}
            return {
                "version": self.VERSION,
                "entries": [
                    {"token": t, "type": self._types[t], "key": inv[t][1], "value": v} for t, v in self._values.items()
                ],
                "counters": dict(self._counters),
            }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Vault:
        if not isinstance(data, dict) or data.get("version") != cls.VERSION:
            raise VaultError("unsupported vault format")
        v = cls()
        try:
            for e in data["entries"]:
                tok, type_, key, value = e["token"], e["type"], e["key"], e["value"]
                if not TOKEN_RE.fullmatch(tok):
                    raise VaultError(f"bad token {tok!r}")
                v._by_key[(type_, key)] = tok
                v._values[tok] = value
                v._types[tok] = type_
            v._counters = {str(k): int(n) for k, n in data.get("counters", {}).items()}
        except (KeyError, TypeError) as exc:
            raise VaultError("corrupt vault") from exc
        return v

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, separators=(",", ":"))

    @classmethod
    def from_json(cls, text: str) -> Vault:
        try:
            return cls.from_dict(json.loads(text))
        except json.JSONDecodeError as exc:
            raise VaultError("vault is not valid JSON") from exc

    def seal(self, key: bytes, *, aad: bytes = b"indimask.vault.v1") -> str:
        """Encrypt with AES-256-GCM. Returns a URL-safe string. Needs ``indimask[crypto]``."""
        aesgcm = _aesgcm(key)
        nonce = os.urandom(12)
        ct = aesgcm.encrypt(nonce, self.to_json().encode("utf-8"), aad)
        return "v1." + base64.urlsafe_b64encode(nonce + ct).decode("ascii").rstrip("=")

    @classmethod
    def unseal(cls, blob: str, key: bytes, *, aad: bytes = b"indimask.vault.v1") -> Vault:
        if not isinstance(blob, str) or not blob.startswith("v1."):
            raise VaultError("unsupported sealed vault")
        body = blob[3:]
        try:
            raw = base64.urlsafe_b64decode(body + "=" * (-len(body) % 4))
        except (ValueError, TypeError) as exc:
            raise VaultError("sealed vault is not valid base64") from exc
        if len(raw) < 29:
            raise VaultError("sealed vault is too short")
        try:
            pt = _aesgcm(key).decrypt(raw[:12], raw[12:], aad)
        except Exception as exc:  # cryptography raises InvalidTag
            raise VaultError("sealed vault failed authentication (wrong key or tampered)") from exc
        return cls.from_json(pt.decode("utf-8"))


def _aesgcm(key: bytes) -> Any:
    if len(key) != 32:
        raise VaultError("vault key must be 32 bytes")
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    except ImportError as exc:  # pragma: no cover - depends on extra
        raise VaultError("sealing needs the 'crypto' extra: pip install 'indimask[crypto]'") from exc
    return AESGCM(key)
