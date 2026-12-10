"""indimask: find and mask Indian PII before text reaches an LLM, a log or a dataset.

>>> from indimask import mask, unmask
>>> r = mask("Pay 9876543210@ybl, PAN ABCPE1234F")
>>> r.text
'Pay [UPI_ID_1], PAN [PAN_1]'
>>> unmask("Sent to [UPI_ID_1]", r.vault)
'Sent to 9876543210@ybl'
"""

from __future__ import annotations

from ._spec import load_spec
from ._version import __version__
from .analyzer import Analyzer, CustomRecognizer, Entity
from .masking import (
    JsonMaskResult,
    MaskedEntity,
    Masker,
    MaskingError,
    MaskResult,
    StreamUnmasker,
    canonical,
    mask,
    mask_json,
    unmask,
)
from .policy import ACTIONS, Action, EntityPolicy, Policy, PolicyError
from .vault import Vault, VaultError

ENTITY_TYPES: tuple[str, ...] = load_spec().types


def detect(text: str, *, entities: list[str] | None = None, min_score: float | None = None) -> list[Entity]:
    """Find PII without changing the text."""
    return Analyzer(entities=entities, min_score=min_score).analyze(text)


__all__ = [
    "ACTIONS",
    "ENTITY_TYPES",
    "Action",
    "Analyzer",
    "CustomRecognizer",
    "Entity",
    "EntityPolicy",
    "JsonMaskResult",
    "MaskResult",
    "MaskedEntity",
    "Masker",
    "MaskingError",
    "Policy",
    "PolicyError",
    "StreamUnmasker",
    "Vault",
    "VaultError",
    "__version__",
    "canonical",
    "detect",
    "mask",
    "mask_json",
    "unmask",
]
