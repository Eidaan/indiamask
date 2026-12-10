from __future__ import annotations

import io
import json
import os
import stat
import sys
from pathlib import Path

import pytest

from indimask import cli

TEXT = "Name: Eidaan Ansari\nPAN ABCPE1234F, mobile +91 98765 43210\n"


def run(argv: list[str], stdin: str = "", monkeypatch: pytest.MonkeyPatch | None = None) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    old = sys.stdin, sys.stdout, sys.stderr
    sys.stdin, sys.stdout, sys.stderr = io.StringIO(stdin), out, err
    try:
        rc = cli.main(argv)
    finally:
        sys.stdin, sys.stdout, sys.stderr = old
    return rc, out.getvalue(), err.getvalue()


def test_scan_hides_values_by_default(tmp_path: Path) -> None:
    f = tmp_path / "a.txt"
    f.write_text(TEXT, encoding="utf-8")
    rc, out, err = run(["scan", str(f)])
    assert rc == 0
    assert f"{f}:2:5: PAN score=1.00 [PAN]" in out
    assert "ABCPE" not in out + err
    assert "3 finding(s)" in err
    rc, out, _ = run(["scan", str(f), "--json", "--show-values", "--fail-on-find", "--summary"])
    assert rc == 1
    rows = [json.loads(line) for line in out.splitlines()]
    assert rows[1] == {
        "file": str(f),
        "line": 2,
        "column": 5,
        "type": "PAN",
        "score": 1.0,
        "recognizer": "pan",
        "text": "ABCPE1234F",
    }
    rc, out, _ = run(["scan", "--entities", "pan"], stdin=TEXT)
    assert rc == 0
    assert out.count("\n") == 1


def test_scan_line_numbers_across_blocks(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cli, "BLOCK_CHARS", 20)
    _rc, out, _ = run(["scan", "-"], stdin="hello\n" * 10 + "PAN ABCPE1234F\n")
    assert "<stdin>:11:5: PAN" in out


def test_mask_unmask_roundtrip(tmp_path: Path) -> None:
    vault = tmp_path / "v.json"
    rc, masked, err = run(["mask", "--vault-out", str(vault), "--audit"], stdin=TEXT)
    assert rc == 0
    assert masked == "Name: [PERSON_1]\nPAN [PAN_1], mobile [PHONE_1]\n"
    assert json.loads(err)["total"] == 3
    if os.name == "posix":
        assert stat.S_IMODE(vault.stat().st_mode) == 0o600
    src = tmp_path / "m.txt"
    src.write_text(masked + "and PAN_1\n", encoding="utf-8")
    rc, out, _ = run(["unmask", str(src), "--vault", str(vault)])
    assert out == TEXT + "and ABCPE1234F\n"
    rc, out, _ = run(["unmask", str(src), "--vault", str(vault), "--strict"])
    assert out.endswith("and PAN_1\n")
    rc, out, _ = run(["mask", "--vault-in", str(vault)], stdin="UPI eidaan@ybl and ABCPE1234F")
    assert out == "UPI [UPI_ID_1] and [PAN_1]"


def test_mask_json_and_presets(monkeypatch: pytest.MonkeyPatch) -> None:
    doc = {"id": "ABCPE1234F", "user": {"pan": "ABCPE1234F"}}
    rc, out, _ = run(["mask", "--json", "--skip-key", "id"], stdin=json.dumps(doc))
    assert json.loads(out) == {"id": "ABCPE1234F", "user": {"pan": "[PAN_1]"}}
    rc, _, err = run(["mask", "--json"], stdin="{nope")
    assert rc == 2
    assert "not valid JSON" in err
    rc, out, _ = run(["mask", "--preset", "strict"], stdin="PAN ABCPE1234F")
    assert out == "PAN [PAN]"
    rc, _, err = run(["mask", "--preset", "logs"], stdin="PAN ABCPE1234F")
    assert rc == 2
    assert "hash_key" in err
    monkeypatch.setenv("MY_KEY", "k")
    rc, out, _ = run(["mask", "--preset", "logs", "--hash-key-env", "MY_KEY"], stdin="PAN ABCPE1234F")
    assert rc == 0
    assert out.startswith("PAN [PAN:")
    rc, out, _ = run(["mask", "--min-score", "0.99"], stdin="call 98765 43210")
    assert out == "call 98765 43210"


def test_policy_file_and_errors(tmp_path: Path) -> None:
    pol = tmp_path / "p.json"
    pol.write_text(
        json.dumps({"entities": {"PAN": "partial"}, "custom": [{"type": "EMP_ID", "pattern": "EMP-[0-9]{6}"}]})
    )
    rc, out, _ = run(
        ["mask", "--policy", str(pol), "--entities", "PAN,EMP_ID"], stdin="PAN ABCPE1234F EMP-123456 98765 43210"
    )
    assert out == "PAN XXXXXX234F [EMP_ID_1] 98765 43210"
    rc, _, err = run(["scan", "--entities", "NOPE"], stdin="x")
    assert rc == 2
    assert "unknown entity" in err
    rc, _, err = run(["scan", str(tmp_path / "missing.txt")])
    assert rc == 2
    rc, _, err = run(["unmask", "--vault", str(pol)], stdin="x")
    assert rc == 2


def test_entities_listing() -> None:
    _, out, _ = run(["entities"])
    assert out.startswith("AADHAAR")
    _rc, out, _ = run(["entities", "--json"])
    assert len(json.loads(out)) == 20


def test_version() -> None:
    with pytest.raises(SystemExit):
        run(["--version"])
