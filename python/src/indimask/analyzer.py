"""Detection engine: pattern, then validation, then context scoring, then overlap resolution.

The algorithm is specified in ``docs/spec.md`` and implemented identically in TypeScript; the
shared golden fixtures in ``spec/fixtures`` keep both in step.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from ._normalize import normalize
from ._spec import EntitySpec, PatternSpec, Spec, compile_regex, load_spec
from .validators import VALIDATORS

__all__ = ["DEFAULT_MAX_CHARS", "Analyzer", "CustomRecognizer", "Entity", "has_context"]

DEFAULT_MAX_CHARS = 2_000_000


@dataclass(frozen=True)
class Entity:
    """One detected item. ``start``/``end`` index the caller's original string."""

    type: str
    start: int
    end: int
    text: str
    score: float
    recognizer: str

    def __len__(self) -> int:
        return self.end - self.start


@dataclass(frozen=True)
class CustomRecognizer:
    """A user-defined pattern, e.g. an employee ID. ``type`` must be UPPER_SNAKE_CASE."""

    type: str
    pattern: str
    flags: str = ""
    score: float = 0.9
    context: tuple[str, ...] = ()
    requires_context: bool = False
    group: int = 0

    def __post_init__(self) -> None:
        if not re.fullmatch(r"[A-Z][A-Z0-9_]{1,40}", self.type):
            raise ValueError(f"custom recognizer type must be UPPER_SNAKE_CASE, got {self.type!r}")
        if not 0.0 <= self.score <= 1.0:
            raise ValueError("custom recognizer score must be between 0 and 1")
        compile_regex(self.pattern, self.flags)

    def to_entity_spec(self, priority: int, spec: Spec) -> EntitySpec:
        regex = compile_regex(self.pattern, self.flags)
        points = round(self.score * 100)
        return EntitySpec(
            type=self.type,
            label=self.type.replace("_", " ").title(),
            description="Custom recognizer",
            patterns=(PatternSpec(f"custom:{self.type}", regex, self.group, points, self.requires_context),),
            validator=None,
            base_score=points,
            context_boost=0 if not self.context else max(0, 100 - points),
            requires_context=self.requires_context,
            canonical="trim",
            partial_style="last_n",
            partial_keep=4,
            context=tuple(w.lower() for w in self.context),
            window_before=40,
            window_after=20,
            priority=priority,
        )


def _is_word_char(ch: str) -> bool:
    return ("a" <= ch <= "z") or ("0" <= ch <= "9") or ("A" <= ch <= "Z")


def _find_word(hay: str, word: str) -> bool:
    start = 0
    n = len(word)
    while True:
        i = hay.find(word, start)
        if i < 0:
            return False
        j = i + n
        if (i == 0 or not _is_word_char(hay[i - 1])) and (j >= len(hay) or not _is_word_char(hay[j])):
            return True
        start = i + 1


def has_context(text: str, start: int, end: int, words: Sequence[str], before: int, after: int) -> bool:
    """True if any context word appears within ``before`` chars before or ``after`` chars after."""
    if not words:
        return False
    left = text[max(0, start - before) : start].lower()
    right = text[end : end + after].lower()
    return any(_find_word(left, w) or _find_word(right, w) for w in words)


@dataclass(frozen=True)
class _Candidate:
    type: str
    start: int
    end: int
    points: int
    priority: int
    recognizer: str


class Analyzer:
    """Finds Indian PII in text.

    >>> [e.type for e in Analyzer().analyze("PAN: ABCPE1234F, call 98765 43210")]
    ['PAN', 'PHONE']
    """

    def __init__(
        self,
        *,
        entities: Iterable[str] | None = None,
        min_score: float | None = None,
        custom: Sequence[CustomRecognizer] = (),
        entity_min_scores: dict[str, float] | None = None,
        max_chars: int = DEFAULT_MAX_CHARS,
        spec: Spec | None = None,
    ) -> None:
        self.spec = spec or load_spec()
        known = set(self.spec.types)
        wanted = set(entities) if entities is not None else known | {c.type for c in custom}
        unknown = wanted - known - {c.type for c in custom}
        if unknown:
            raise ValueError(f"unknown entity types: {sorted(unknown)}")
        specs = [e for e in self.spec.entities if e.type in wanted]
        base = len(self.spec.entities)
        specs += [c.to_entity_spec(base + i, self.spec) for i, c in enumerate(custom) if c.type in wanted]
        self._entities: tuple[EntitySpec, ...] = tuple(specs)
        self.min_points = round((min_score if min_score is not None else self.spec.min_score / 100) * 100)
        self._entity_min = {k: round(v * 100) for k, v in (entity_min_scores or {}).items()}
        self.max_chars = max_chars

    @property
    def entity_types(self) -> tuple[str, ...]:
        return tuple(e.type for e in self._entities)

    def analyze(self, text: str) -> list[Entity]:
        """Return non-overlapping entities in order of position."""
        if not isinstance(text, str):
            raise TypeError(f"text must be str, not {type(text).__name__}")
        if len(text) > self.max_chars:
            raise ValueError(f"text is {len(text)} chars, over the {self.max_chars} limit; split it first")
        if not text:
            return []
        norm, index = normalize(text)
        cands = self._candidates(norm)
        chosen = _resolve(cands)
        out: list[Entity] = []
        for c in chosen:
            s, e = (c.start, c.end) if index is None else (index[c.start], index[c.end - 1] + 1)
            out.append(Entity(c.type, s, e, text[s:e], c.points / 100, c.recognizer))
        return out

    def _candidates(self, norm: str) -> list[_Candidate]:
        lists = self.spec.lists
        out: list[_Candidate] = []
        for ent in self._entities:
            validator = VALIDATORS[ent.validator] if ent.validator else None
            floor = self._entity_min.get(ent.type, self.min_points)
            for pat in ent.patterns:
                for m in pat.regex.finditer(norm):
                    s, e = m.span(pat.group)
                    if s < 0 or e <= s:
                        continue
                    value = norm[s:e]
                    delta = 0
                    if validator is not None:
                        res = validator(value, lists)
                        if res is None:
                            continue
                        delta = res
                    ctx = has_context(norm, s, e, ent.context, ent.window_before, ent.window_after)
                    if pat.requires_context and not ctx:
                        continue
                    points = max(0, min(100, pat.base_score + delta + (ent.context_boost if ctx else 0)))
                    if points < floor:
                        continue
                    out.append(_Candidate(ent.type, s, e, points, ent.priority, pat.id))
        return out


def _resolve(cands: list[_Candidate]) -> list[_Candidate]:
    """Longest span wins, then higher score, then spec priority, then earlier start."""
    cands.sort(key=lambda c: (-(c.end - c.start), -c.points, c.priority, c.start))
    taken: list[tuple[int, int]] = []
    chosen: list[_Candidate] = []
    for c in cands:
        if any(c.start < e and s < c.end for s, e in taken):
            continue
        taken.append((c.start, c.end))
        chosen.append(c)
    chosen.sort(key=lambda c: (c.start, c.end))
    return chosen
