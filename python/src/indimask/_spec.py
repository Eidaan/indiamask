"""Loads the shared entity spec (``spec/entities.json``), the single source of truth for both
the Python and TypeScript packages. Patterns, scores, context words and lists live there."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from functools import lru_cache
from importlib import resources
from typing import Any

__all__ = ["EntitySpec", "PatternSpec", "Spec", "load_spec"]


@dataclass(frozen=True)
class PatternSpec:
    id: str
    regex: re.Pattern[str]
    group: int
    base_score: int
    requires_context: bool


@dataclass(frozen=True)
class EntitySpec:
    type: str
    label: str
    description: str
    patterns: tuple[PatternSpec, ...]
    validator: str | None
    base_score: int
    context_boost: int
    requires_context: bool
    canonical: str
    partial_style: str
    partial_keep: int
    context: tuple[str, ...]
    window_before: int
    window_after: int
    priority: int


@dataclass(frozen=True)
class Spec:
    version: int
    min_score: int
    default_action: str
    entities: tuple[EntitySpec, ...]
    lists: dict[str, frozenset[str]] = field(default_factory=dict)

    def entity(self, type_: str) -> EntitySpec:
        for e in self.entities:
            if e.type == type_:
                return e
        raise KeyError(type_)

    @property
    def types(self) -> tuple[str, ...]:
        return tuple(e.type for e in self.entities)


def compile_regex(source: str, flags: str = "") -> re.Pattern[str]:
    """Compile a spec regex the same way on every platform: ASCII classes, so ``\\d`` and
    ``[A-Z]`` mean the same thing as in JavaScript."""
    f = re.ASCII
    if "i" in flags:
        f |= re.IGNORECASE
    if "m" in flags:
        f |= re.MULTILINE
    return re.compile(source, f)


def _parse(raw: dict[str, Any]) -> Spec:
    d = raw["defaults"]
    entities = []
    for e in raw["entities"]:
        pats = tuple(
            PatternSpec(
                id=p["id"],
                regex=compile_regex(p["regex"], p.get("flags", "")),
                group=int(p.get("group", 0)),
                base_score=int(p.get("base_score", e["base_score"])),
                requires_context=bool(p.get("requires_context", e["requires_context"])),
            )
            for p in e["patterns"]
        )
        partial = e.get("partial") or {"style": "none"}
        entities.append(
            EntitySpec(
                type=e["type"],
                label=e["label"],
                description=e["description"],
                patterns=pats,
                validator=e.get("validator"),
                base_score=int(e["base_score"]),
                context_boost=int(e["context_boost"]),
                requires_context=bool(e["requires_context"]),
                canonical=e["canonical"],
                partial_style=partial.get("style", "none"),
                partial_keep=int(partial.get("keep", 4)),
                context=tuple(w.lower() for w in e.get("context", [])),
                window_before=int(e.get("window_before") or d["window_before"]),
                window_after=int(e.get("window_after") or d["window_after"]),
                priority=int(e["priority"]),
            )
        )
    lists = {k: frozenset(v) for k, v in raw.get("lists", {}).items()}
    return Spec(
        version=int(raw["spec_version"]),
        min_score=int(d["min_score"]),
        default_action=str(d["action"]),
        entities=tuple(entities),
        lists=lists,
    )


@lru_cache(maxsize=1)
def load_spec() -> Spec:
    """Return the bundled spec (cached)."""
    text = resources.files("indimask").joinpath("data/entities.json").read_text(encoding="utf-8")
    return _parse(json.loads(text))
