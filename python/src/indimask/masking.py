"""Masking and unmasking.

Actions per entity type:

* ``token``: reversible placeholder like ``[AADHAAR_1]``, kept in a :class:`Vault`.
* ``redact``: ``[AADHAAR]``, nothing kept.
* ``partial``: ``XXXX XXXX 0124``, ``r***@okaxis``, ``R*** K***``.
* ``hash``: ``[AADHAAR:9f2c41d07a3b]``, a keyed HMAC-SHA256, stable across runs and languages.
* ``allow``: left as is.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import re
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

from ._spec import load_spec
from .analyzer import Analyzer, Entity
from .policy import Action, Policy
from .vault import Vault

__all__ = [
    "JsonMaskResult",
    "MaskResult",
    "MaskedEntity",
    "Masker",
    "MaskingError",
    "StreamUnmasker",
    "canonical",
    "mask",
    "mask_json",
    "unmask",
]


class MaskingError(ValueError):
    """Raised when a policy cannot be applied (for example ``hash`` with no key)."""


# ---------------------------------------------------------------- canonical forms


def _collapse(s: str) -> str:
    return " ".join(s.split())


_CANON: dict[str, Callable[[str], str]] = {
    "digits": lambda s: "".join(ch for ch in s if "0" <= ch <= "9"),
    "upper": lambda s: "".join(s.split()).upper(),
    "upper_alnum": lambda s: "".join(ch for ch in s.upper() if ch.isascii() and ch.isalnum()),
    "lower": lambda s: s.strip().lower(),
    "phone": lambda s: "".join(ch for ch in s if "0" <= ch <= "9")[-10:],
    "name": lambda s: _collapse(s).lower(),
    "trim": _collapse,
}


def _canonical_kind(type_: str) -> str:
    try:
        return load_spec().entity(type_).canonical
    except KeyError:
        return "trim"


def canonical(type_: str, value: str) -> str:
    """The form used to decide that two matches are the same value (``2345 6789 0124`` and
    ``234567890124`` share one token)."""
    from ._normalize import normalize

    return _CANON[_canonical_kind(type_)](normalize(value)[0])


# ---------------------------------------------------------------- replacements


def _partial(type_: str, value: str) -> str:
    try:
        ent = load_spec().entity(type_)
        style, keep = ent.partial_style, ent.partial_keep
    except KeyError:
        style, keep = "last_n", 4
    if style == "email" and "@" in value:
        local, _, domain = value.rpartition("@")
        return (local[:1] or "*") + "***@" + domain
    if style == "name":
        return " ".join((w[:1] + "***") for w in value.split())
    if style == "last_n":
        total = sum(1 for ch in value if ch.isalnum())
        hide = total - keep
        out = []
        for ch in value:
            if ch.isalnum():
                out.append("X" if hide > 0 else ch)
                hide -= 1
            else:
                out.append(ch)
        return "".join(out)
    return f"[{type_}]"


def _hash(type_: str, canon: str, key: bytes) -> str:
    digest = hmac.new(key, f"{type_}:{canon}".encode(), hashlib.sha256).hexdigest()
    return f"[{type_}:{digest[:12]}]"


# ---------------------------------------------------------------- results


@dataclass(frozen=True)
class MaskedEntity:
    type: str
    start: int
    end: int
    text: str
    score: float
    recognizer: str
    action: Action
    replacement: str


@dataclass
class MaskResult:
    """``text`` is safe to send; ``vault`` restores it. ``audit()`` holds counts only."""

    text: str
    entities: list[MaskedEntity]
    vault: Vault
    policy: str = "default"

    @property
    def found(self) -> bool:
        return bool(self.entities)

    def counts(self) -> dict[str, int]:
        out: dict[str, int] = {}
        for e in self.entities:
            out[e.type] = out.get(e.type, 0) + 1
        return dict(sorted(out.items()))

    def audit(self) -> dict[str, Any]:
        """A log-safe summary: counts by type and action, never values."""
        actions: dict[str, int] = {}
        for e in self.entities:
            actions[e.action] = actions.get(e.action, 0) + 1
        return {"policy": self.policy, "total": len(self.entities), "entities": self.counts(), "actions": actions}


@dataclass
class JsonMaskResult:
    value: Any
    entities: list[MaskedEntity] = field(default_factory=list)
    vault: Vault = field(default_factory=Vault)
    policy: str = "default"

    def counts(self) -> dict[str, int]:
        return MaskResult("", self.entities, self.vault, self.policy).counts()

    def audit(self) -> dict[str, Any]:
        return MaskResult("", self.entities, self.vault, self.policy).audit()


# ---------------------------------------------------------------- masker


class Masker:
    """Analyzer plus policy. Build once, reuse across threads (state lives in the vault).

    >>> m = Masker()
    >>> r = m.mask("Aadhaar 2345 6789 0124")
    >>> r.text
    'Aadhaar [AADHAAR_1]'
    >>> unmask("Got [AADHAAR_1].", r.vault)
    'Got 2345 6789 0124.'
    """

    def __init__(
        self, policy: Policy | None = None, *, hash_key: bytes | str | None = None, analyzer: Analyzer | None = None
    ) -> None:
        self.policy = policy or Policy()
        self.analyzer = analyzer or Analyzer(
            entities=self.policy.enabled_types(),
            min_score=self.policy.min_score,
            custom=self.policy.custom,
            entity_min_scores=self.policy.entity_min_scores(),
        )
        self._key = hash_key.encode() if isinstance(hash_key, str) else hash_key
        uses_hash = self.policy.default_action == "hash" or any(
            ep.action == "hash" for ep in self.policy.entities.values()
        )
        if uses_hash and not self._key:
            raise MaskingError("this policy uses 'hash' but no hash_key was given")
        self._allow: dict[str, set[str]] = {}

    def _allowed(self, e: Entity) -> bool:
        if not self.policy.allow_values:
            return False
        allowed = self._allow.get(e.type)
        if allowed is None:
            allowed = {canonical(e.type, v) for v in self.policy.allow_values}
            self._allow[e.type] = allowed
        return canonical(e.type, e.text) in allowed

    def mask(self, text: str, vault: Vault | None = None) -> MaskResult:
        vault = vault if vault is not None else Vault()
        found = self.analyzer.analyze(text)
        parts: list[str] = []
        out: list[MaskedEntity] = []
        pos = 0
        for e in found:
            action: Action = "allow" if self._allowed(e) else self.policy.action_for(e.type)
            if action == "allow":
                continue
            if action == "token":
                rep = vault.token_for(e.type, canonical(e.type, e.text), e.text, avoid=text)
            elif action == "redact":
                rep = f"[{e.type}]"
            elif action == "partial":
                rep = _partial(e.type, e.text)
            else:
                assert self._key is not None
                rep = _hash(e.type, canonical(e.type, e.text), self._key)
            parts.append(text[pos : e.start])
            parts.append(rep)
            pos = e.end
            out.append(MaskedEntity(e.type, e.start, e.end, e.text, e.score, e.recognizer, action, rep))
        parts.append(text[pos:])
        return MaskResult("".join(parts), out, vault, self.policy.name)

    def mask_json(self, value: Any, vault: Vault | None = None, *, skip_keys: Iterable[str] = ()) -> JsonMaskResult:
        """Mask every string inside a JSON-like structure with one shared vault."""
        vault = vault if vault is not None else Vault()
        skip = set(skip_keys)
        result = JsonMaskResult(None, [], vault, self.policy.name)

        def walk(v: Any, depth: int) -> Any:
            if depth > 64:
                raise MaskingError("structure is nested more than 64 levels")
            if isinstance(v, str):
                r = self.mask(v, vault)
                result.entities.extend(r.entities)
                return r.text
            if isinstance(v, Mapping):
                return {k: (val if k in skip else walk(val, depth + 1)) for k, val in v.items()}
            if isinstance(v, (list, tuple)):
                return [walk(x, depth + 1) for x in v]
            return v

        result.value = walk(value, 0)
        return result


_DEFAULT: Masker | None = None


def _default_masker() -> Masker:
    global _DEFAULT
    if _DEFAULT is None:
        _DEFAULT = Masker()
    return _DEFAULT


def mask(
    text: str,
    *,
    policy: Policy | None = None,
    vault: Vault | None = None,
    hash_key: bytes | str | None = None,
) -> MaskResult:
    """One-call masking. For repeated calls build a :class:`Masker` once."""
    m = _default_masker() if policy is None and hash_key is None else Masker(policy, hash_key=hash_key)
    return m.mask(text, vault)


def mask_json(
    value: Any,
    *,
    policy: Policy | None = None,
    vault: Vault | None = None,
    hash_key: bytes | str | None = None,
    skip_keys: Iterable[str] = (),
) -> JsonMaskResult:
    m = _default_masker() if policy is None and hash_key is None else Masker(policy, hash_key=hash_key)
    return m.mask_json(value, vault, skip_keys=skip_keys)


# ---------------------------------------------------------------- unmasking

_BRACKET = r"\[[ \t]*([A-Za-z][A-Za-z0-9_]*?)_([0-9]+)[ \t]*\]"


def _unmask_regex(vault: Vault, lenient: bool) -> re.Pattern[str]:
    if not lenient:
        return re.compile(r"\[([A-Z][A-Z0-9_]*?)_([0-9]+)\]()()", re.ASCII)
    types = sorted(vault.types(), key=len, reverse=True)
    bare = "|".join(re.escape(t) for t in types) or "(?!)"
    return re.compile(
        _BRACKET + r"|(?<![A-Za-z0-9_])(" + bare + r")_([0-9]+)(?![A-Za-z0-9_])", re.ASCII | re.IGNORECASE
    )


def unmask(text: str, vault: Vault, *, lenient: bool = True, json_escape: bool = False) -> str:
    """Put real values back. ``lenient`` also accepts ``[ aadhaar_1 ]`` and bare ``AADHAAR_1``,
    which LLMs sometimes produce. Unknown tokens are left untouched.

    ``json_escape`` escapes each restored value for use inside a JSON string, for tool-call
    arguments that are JSON text (``"`` and ``\\`` in a value would otherwise break them)."""
    if not len(vault) or not text:
        return text
    rx = _unmask_regex(vault, lenient)

    def sub(m: re.Match[str]) -> str:
        t = m.group(1) or m.group(3)
        n = m.group(2) or m.group(4)
        value = vault.get(f"[{t.upper()}_{n}]")
        if value is None:
            return m.group(0)
        return json.dumps(value, ensure_ascii=False)[1:-1] if json_escape else value

    return rx.sub(sub, text)


class StreamUnmasker:
    """Unmask a streamed LLM reply chunk by chunk without splitting a token.

    >>> v = Vault(); _ = v.token_for("PAN", "ABCPE1234F", "ABCPE1234F")
    >>> s = StreamUnmasker(v)
    >>> s.feed("PAN is [PA") + s.feed("N_1].") + s.flush()
    'PAN is ABCPE1234F.'
    """

    MAX_HOLD = 64

    def __init__(self, vault: Vault, *, lenient: bool = True, json_escape: bool = False) -> None:
        self.vault = vault
        self.lenient = lenient
        self.json_escape = json_escape
        self._buf = ""

    def _cut(self) -> int:
        b = self._buf
        n = len(b)
        lo = max(0, n - self.MAX_HOLD)
        i = b.rfind("[", lo)
        if i >= 0 and "]" not in b[i:]:
            return i
        j = n
        while j > lo and (b[j - 1].isascii() and (b[j - 1].isalnum() or b[j - 1] == "_")):
            j -= 1
        return j

    def feed(self, chunk: str) -> str:
        self._buf += chunk
        cut = self._cut()
        ready, self._buf = self._buf[:cut], self._buf[cut:]
        return unmask(ready, self.vault, lenient=self.lenient, json_escape=self.json_escape)

    def flush(self) -> str:
        out, self._buf = unmask(self._buf, self.vault, lenient=self.lenient, json_escape=self.json_escape), ""
        return out
