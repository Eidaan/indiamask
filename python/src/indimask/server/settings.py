"""Server settings, read from ``INDIMASK_*`` environment variables."""

from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import logging
import os
from collections.abc import Mapping
from dataclasses import dataclass, field

from ..policy import Policy

log = logging.getLogger("indimask.server")

__all__ = ["Settings", "SettingsError"]


class SettingsError(ValueError):
    """Raised at startup for unsafe or invalid configuration."""


def _bool(v: str | None, default: bool = False) -> bool:
    if v is None or v == "":
        return default
    return v.strip().lower() in {"1", "true", "yes", "on"}


def _key32(raw: str) -> bytes:
    raw = raw.strip()
    try:
        key = base64.b64decode(raw + "=" * (-len(raw) % 4), altchars=b"-_" if ("-" in raw or "_" in raw) else None)
    except (binascii.Error, ValueError) as exc:
        raise SettingsError("INDIMASK_VAULT_KEY must be base64 for 32 random bytes") from exc
    if len(key) != 32:
        raise SettingsError("INDIMASK_VAULT_KEY must decode to exactly 32 bytes (openssl rand -base64 32)")
    return key


@dataclass(frozen=True)
class Settings:
    """Everything the server needs. Build with :meth:`from_env` or directly in tests."""

    api_keys: tuple[str, ...] = ()
    """Accepted API keys. An entry ``sha256:<hex>`` matches a key by its SHA-256 digest."""
    allow_anonymous: bool = False
    vault_key: bytes | None = None
    hash_key: str | None = None
    policy: Policy = field(default_factory=Policy)
    allow_request_policy: bool = True
    max_body_bytes: int = 1_048_576
    max_batch: int = 100
    cors_origins: tuple[str, ...] = ()
    docs: bool = False
    ephemeral_vault_key: bool = False

    def __post_init__(self) -> None:
        if not self.api_keys and not self.allow_anonymous:
            raise SettingsError(
                "no API keys configured: set INDIMASK_API_KEYS, or INDIMASK_ALLOW_ANONYMOUS=true for local use"
            )
        if self.vault_key is not None and len(self.vault_key) != 32:
            raise SettingsError("vault key must be 32 bytes")
        if self.max_body_bytes < 1024 or self.max_batch < 1:
            raise SettingsError("limits are too small")

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> Settings:
        e = os.environ if env is None else env
        keys = tuple(k.strip() for k in e.get("INDIMASK_API_KEYS", "").split(",") if k.strip())
        vault_key: bytes | None = None
        ephemeral = False
        if e.get("INDIMASK_VAULT_KEY"):
            vault_key = _key32(e["INDIMASK_VAULT_KEY"])
        else:
            vault_key = os.urandom(32)
            ephemeral = True
            log.warning(
                "INDIMASK_VAULT_KEY is not set: using a random key, so sealed vaults stop working after a "
                "restart and cannot be shared between replicas"
            )
        policy = Policy.from_file(e["INDIMASK_POLICY_FILE"]) if e.get("INDIMASK_POLICY_FILE") else Policy()
        origins = tuple(o.strip() for o in e.get("INDIMASK_CORS_ORIGINS", "").split(",") if o.strip())
        return cls(
            api_keys=keys,
            allow_anonymous=_bool(e.get("INDIMASK_ALLOW_ANONYMOUS")),
            vault_key=vault_key,
            hash_key=e.get("INDIMASK_HASH_KEY") or None,
            policy=policy,
            allow_request_policy=_bool(e.get("INDIMASK_ALLOW_REQUEST_POLICY"), True),
            max_body_bytes=int(e.get("INDIMASK_MAX_BODY_BYTES", "1048576")),
            max_batch=int(e.get("INDIMASK_MAX_BATCH", "100")),
            cors_origins=origins,
            docs=_bool(e.get("INDIMASK_DOCS")),
            ephemeral_vault_key=ephemeral,
        )

    def key_ok(self, presented: str | None) -> bool:
        """Constant-time check of a presented key against every configured key."""
        if not self.api_keys:
            return self.allow_anonymous
        if not presented:
            return False
        digest = hashlib.sha256(presented.encode("utf-8")).hexdigest()
        ok = False
        for k in self.api_keys:
            if k.startswith("sha256:"):
                ok |= hmac.compare_digest(k[7:].lower(), digest)
            else:
                ok |= hmac.compare_digest(k.encode("utf-8"), presented.encode("utf-8"))
        return ok
