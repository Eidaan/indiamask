from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

SPEC_DIR = Path(__file__).resolve().parents[2] / "spec"


def load_jsonl(name: str) -> list[dict[str, Any]]:
    path = SPEC_DIR / "fixtures" / name
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


@pytest.fixture(scope="session")
def spec_dir() -> Path:
    return SPEC_DIR
