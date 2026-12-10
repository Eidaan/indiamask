"""Masking policy: which entities to look for and what to do with each.

A policy is plain JSON (or YAML with the ``yaml`` extra) and is shared with the TypeScript
package, the HTTP server and the browser extension. Schema: ``spec/policy.schema.json``.
"""

from __future__ import annotations

import json
import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal, get_args

from ._spec import load_spec
from .analyzer import CustomRecognizer

__all__ = ["ACTIONS", "PRESETS", "Action", "EntityPolicy", "Policy", "PolicyError"]

Action = Literal["token", "redact", "partial", "hash", "allow"]
ACTIONS: tuple[str, ...] = get_args(Action)
PRESETS: Mapping[str, Action] = {"llm": "token", "logs": "hash", "display": "partial", "strict": "redact"}


class PolicyError(ValueError):
    """Raised for an invalid policy document."""


@dataclass(frozen=True)
class EntityPolicy:
    action: Action | None = None
    enabled: bool = True
    min_score: float | None = None


@dataclass(frozen=True)
class Policy:
    """What to detect and how to replace it.

    Presets: ``Policy.preset("llm")`` (reversible tokens, the default),
    ``"logs"`` (one-way hashes), ``"display"`` (last 4 visible), ``"strict"`` (redact all).
    """

    min_score: float = 0.5
    default_action: Action = "token"
    entities: Mapping[str, EntityPolicy] = field(default_factory=dict)
    allow_values: tuple[str, ...] = ()
    custom: tuple[CustomRecognizer, ...] = ()
    name: str = "default"

    def action_for(self, type_: str) -> Action:
        ep = self.entities.get(type_)
        return ep.action if ep and ep.action else self.default_action

    def enabled_types(self) -> list[str]:
        types = list(load_spec().types) + [c.type for c in self.custom]
        return [t for t in types if self.entities.get(t, EntityPolicy()).enabled]

    def entity_min_scores(self) -> dict[str, float]:
        return {t: ep.min_score for t, ep in self.entities.items() if ep.min_score is not None}

    # ----- construction -----

    @classmethod
    def preset(cls, name: str) -> Policy:
        if name not in PRESETS:
            raise PolicyError(f"unknown preset {name!r}; choose from {sorted(PRESETS)}")
        return cls(default_action=PRESETS[name], name=name)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Policy:
        if not isinstance(data, Mapping):
            raise PolicyError("policy must be an object")
        allowed = {"version", "name", "min_score", "default_action", "entities", "allow_values", "custom", "preset"}
        extra = set(data) - allowed
        if extra:
            raise PolicyError(f"unknown policy keys: {sorted(extra)}")
        version = data.get("version", 1)
        if version != 1:
            raise PolicyError(f"unsupported policy version {version!r}")
        base = cls.preset(str(data["preset"])) if "preset" in data else cls()
        min_score = _score(data.get("min_score", base.min_score), "min_score")
        default_action = _action(data.get("default_action", base.default_action), "default_action")
        custom = tuple(_custom(c, i) for i, c in enumerate(data.get("custom", []) or []))
        known = set(load_spec().types) | {c.type for c in custom}
        entities: dict[str, EntityPolicy] = {}
        for type_, raw in (data.get("entities") or {}).items():
            if type_ not in known:
                raise PolicyError(f"entities.{type_}: unknown entity type")
            if isinstance(raw, str):
                entities[type_] = EntityPolicy(action=_action(raw, f"entities.{type_}"))
                continue
            if not isinstance(raw, Mapping):
                raise PolicyError(f"entities.{type_}: must be an action string or an object")
            bad = set(raw) - {"action", "enabled", "min_score"}
            if bad:
                raise PolicyError(f"entities.{type_}: unknown keys {sorted(bad)}")
            entities[type_] = EntityPolicy(
                action=_action(raw["action"], f"entities.{type_}.action") if "action" in raw else None,
                enabled=bool(raw.get("enabled", True)),
                min_score=_score(raw["min_score"], f"entities.{type_}.min_score") if "min_score" in raw else None,
            )
        allow = data.get("allow_values", []) or []
        if not isinstance(allow, list) or not all(isinstance(v, str) for v in allow):
            raise PolicyError("allow_values must be a list of strings")
        return cls(
            min_score=min_score,
            default_action=default_action,
            entities=entities,
            allow_values=tuple(allow),
            custom=custom,
            name=str(data.get("name", base.name)),
        )

    @classmethod
    def from_file(cls, path: str | os.PathLike[str]) -> Policy:
        p = Path(path)
        text = p.read_text(encoding="utf-8")
        if p.suffix.lower() in (".yaml", ".yml"):
            try:
                import yaml
            except ImportError as exc:  # pragma: no cover - depends on extra
                raise PolicyError("YAML policies need the 'yaml' extra: pip install 'indimask[yaml]'") from exc
            data = yaml.safe_load(text)
        else:
            data = json.loads(text)
        return cls.from_dict(data)

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "version": 1,
            "name": self.name,
            "min_score": self.min_score,
            "default_action": self.default_action,
        }
        if self.entities:
            out["entities"] = {
                t: {
                    k: v
                    for k, v in (("action", ep.action), ("enabled", ep.enabled), ("min_score", ep.min_score))
                    if v is not None
                }
                for t, ep in self.entities.items()
            }
        if self.allow_values:
            out["allow_values"] = list(self.allow_values)
        if self.custom:
            out["custom"] = [
                {
                    "type": c.type,
                    "pattern": c.pattern,
                    "flags": c.flags,
                    "score": c.score,
                    "context": list(c.context),
                    "requires_context": c.requires_context,
                    "group": c.group,
                }
                for c in self.custom
            ]
        return out


def _score(v: Any, where: str) -> float:
    if not isinstance(v, (int, float)) or isinstance(v, bool) or not 0 <= v <= 1:
        raise PolicyError(f"{where}: must be a number between 0 and 1")
    return float(v)


def _action(v: Any, where: str) -> Action:
    if v not in ACTIONS:
        raise PolicyError(f"{where}: action must be one of {list(ACTIONS)}, got {v!r}")
    return v  # type: ignore[no-any-return]


def _custom(raw: Any, i: int) -> CustomRecognizer:
    if not isinstance(raw, Mapping):
        raise PolicyError(f"custom[{i}]: must be an object")
    bad = set(raw) - {"type", "pattern", "flags", "score", "context", "requires_context", "group"}
    if bad:
        raise PolicyError(f"custom[{i}]: unknown keys {sorted(bad)}")
    try:
        return CustomRecognizer(
            type=str(raw["type"]),
            pattern=str(raw["pattern"]),
            flags=str(raw.get("flags", "")),
            score=float(raw.get("score", 0.9)),
            context=tuple(str(w) for w in raw.get("context", [])),
            requires_context=bool(raw.get("requires_context", False)),
            group=int(raw.get("group", 0)),
        )
    except KeyError as exc:
        raise PolicyError(f"custom[{i}]: missing {exc.args[0]!r}") from exc
    except Exception as exc:
        raise PolicyError(f"custom[{i}]: {exc}") from exc
