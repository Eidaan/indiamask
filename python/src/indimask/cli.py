"""Command line: ``indimask scan | mask | unmask | entities | serve``.

Reads files or stdin, writes stdout. Values never go to stderr; ``--audit`` prints counts only.
Exit codes: 0 ok, 1 PII found with ``scan --fail-on-find``, 2 usage or input error.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import Any, TextIO

from . import ENTITY_TYPES, __version__
from ._spec import load_spec
from .masking import Masker, MaskingError, unmask
from .policy import PRESETS, Policy, PolicyError
from .vault import Vault, VaultError

BLOCK_CHARS = 256 * 1024


def _blocks(stream: TextIO) -> Iterator[str]:
    """Yield whole lines grouped into blocks of about BLOCK_CHARS, so huge logs stream."""
    buf: list[str] = []
    size = 0
    for line in stream:
        buf.append(line)
        size += len(line)
        if size >= BLOCK_CHARS:
            yield "".join(buf)
            buf, size = [], 0
    if buf:
        yield "".join(buf)


def _open_inputs(paths: Sequence[str]) -> Iterator[tuple[str, TextIO]]:
    if not paths or paths == ["-"]:
        yield "<stdin>", sys.stdin
        return
    for p in paths:
        if p == "-":
            yield "<stdin>", sys.stdin
            continue
        with open(p, encoding="utf-8", errors="replace") as fh:
            yield p, fh


def _policy(args: argparse.Namespace) -> Policy:
    if getattr(args, "policy", None):
        pol = Policy.from_file(args.policy)
    elif getattr(args, "preset", None):
        pol = Policy.preset(args.preset)
    else:
        pol = Policy()
    if getattr(args, "entities", None):
        wanted = {t.strip().upper() for t in args.entities.split(",") if t.strip()}
        unknown = wanted - set(ENTITY_TYPES) - {c.type for c in pol.custom}
        if unknown:
            raise PolicyError(f"unknown entity type(s): {', '.join(sorted(unknown))}")
        data = pol.to_dict()
        ents: dict[str, Any] = dict(data.get("entities", {}))
        for t in [*ENTITY_TYPES, *(c.type for c in pol.custom)]:
            if t not in wanted:
                ents[t] = {"enabled": False}
        data["entities"] = ents
        pol = Policy.from_dict(data)
    if getattr(args, "min_score", None) is not None:
        data = pol.to_dict()
        data["min_score"] = args.min_score
        pol = Policy.from_dict(data)
    return pol


def _hash_key(args: argparse.Namespace) -> str | None:
    name = getattr(args, "hash_key_env", None) or "INDIMASK_HASH_KEY"
    return os.environ.get(name) or None


def _masker(args: argparse.Namespace) -> Masker:
    return Masker(_policy(args), hash_key=_hash_key(args))


def _line_col(text: str, offset: int) -> tuple[int, int]:
    line = text.count("\n", 0, offset) + 1
    col = offset - (text.rfind("\n", 0, offset) + 1) + 1
    return line, col


def cmd_scan(args: argparse.Namespace) -> int:
    masker = _masker(args)
    total = 0
    for name, fh in _open_inputs(args.files):
        line_base = 0
        for block in _blocks(fh):
            for e in masker.analyzer.analyze(block):
                total += 1
                line, col = _line_col(block, e.start)
                line += line_base
                if args.json:
                    rec: dict[str, Any] = {
                        "file": name,
                        "line": line,
                        "column": col,
                        "type": e.type,
                        "score": e.score,
                        "recognizer": e.recognizer,
                    }
                    if args.show_values:
                        rec["text"] = e.text
                    sys.stdout.write(json.dumps(rec, ensure_ascii=False) + "\n")
                else:
                    shown = e.text if args.show_values else f"[{e.type}]"
                    sys.stdout.write(f"{name}:{line}:{col}: {e.type} score={e.score:.2f} {shown}\n")
            line_base += block.count("\n")
    if args.summary or not args.json:
        sys.stderr.write(f"{total} finding(s)\n")
    return 1 if (args.fail_on_find and total) else 0


def _write_vault(vault: Vault, path: str) -> None:
    data = vault.to_json()
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(data)


def cmd_mask(args: argparse.Namespace) -> int:
    masker = _masker(args)
    vault = Vault.from_json(Path(args.vault_in).read_text(encoding="utf-8")) if args.vault_in else Vault()
    entities: dict[str, int] = {}
    total = 0
    for _name, fh in _open_inputs(args.files):
        if args.json:
            try:
                doc = json.load(fh)
            except json.JSONDecodeError as exc:
                raise MaskingError(f"input is not valid JSON: {exc.msg} at line {exc.lineno}") from exc
            jr = masker.mask_json(doc, vault, skip_keys=args.skip_key or ())
            sys.stdout.write(json.dumps(jr.value, ensure_ascii=False, indent=2) + "\n")
            counts = jr.counts()
        else:
            counts = {}
            for block in _blocks(fh):
                r = masker.mask(block, vault)
                sys.stdout.write(r.text)
                for k, v in r.counts().items():
                    counts[k] = counts.get(k, 0) + v
        for k, v in counts.items():
            entities[k] = entities.get(k, 0) + v
            total += v
    sys.stdout.flush()
    if args.vault_out:
        _write_vault(vault, args.vault_out)
    if args.audit:
        audit = {"policy": masker.policy.name, "total": total, "entities": dict(sorted(entities.items()))}
        sys.stderr.write(json.dumps(audit) + "\n")
    return 0


def cmd_unmask(args: argparse.Namespace) -> int:
    vault = Vault.from_json(Path(args.vault).read_text(encoding="utf-8"))
    for _name, fh in _open_inputs(args.files):
        sys.stdout.write(unmask(fh.read(), vault, lenient=not args.strict))
    return 0


def cmd_entities(args: argparse.Namespace) -> int:
    spec = load_spec()
    rows = [{"type": e.type, "description": e.description} for e in spec.entities]
    if args.json:
        sys.stdout.write(json.dumps(rows, indent=2) + "\n")
    else:
        width = max(len(r["type"]) for r in rows)
        for r in rows:
            sys.stdout.write(f"{r['type'].ljust(width)}  {r['description']}\n")
    return 0


def cmd_serve(args: argparse.Namespace) -> int:  # pragma: no cover - needs a real server
    try:
        import uvicorn
    except ImportError:
        sys.stderr.write("the server needs the 'server' extra: pip install 'indimask[server]'\n")
        return 2
    from .server import create_app

    log = logging.getLogger("indimask")
    if not log.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(asctime)s %(name)s %(levelname)s %(message)s"))
        log.addHandler(handler)
    log.setLevel(args.log_level.upper())
    uvicorn.run(
        create_app(),
        host=args.host,
        port=args.port,
        workers=None,
        log_level=args.log_level,
        access_log=False,
        proxy_headers=True,
        server_header=False,
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="indimask", description="Find and mask Indian PII.")
    ap.add_argument("--version", action="version", version=f"indimask {__version__}")
    sub = ap.add_subparsers(dest="command", required=True)

    def policy_args(p: argparse.ArgumentParser) -> None:
        g = p.add_mutually_exclusive_group()
        g.add_argument("--policy", metavar="FILE", help="policy file (JSON or YAML)")
        g.add_argument("--preset", choices=sorted(PRESETS), help="built-in policy")
        p.add_argument("--entities", metavar="LIST", help="comma separated types to look for, e.g. AADHAAR,PAN")
        p.add_argument("--min-score", type=float, metavar="0..1")
        p.add_argument(
            "--hash-key-env", metavar="NAME", help="env var holding the hash key (default INDIMASK_HASH_KEY)"
        )

    p = sub.add_parser("scan", help="report PII without changing anything")
    p.add_argument("files", nargs="*")
    policy_args(p)
    p.add_argument("--json", action="store_true", help="JSON lines output")
    p.add_argument("--show-values", action="store_true", help="print the matched values (off by default)")
    p.add_argument("--fail-on-find", action="store_true", help="exit 1 when anything is found (CI, pre-commit)")
    p.add_argument("--summary", action="store_true", help="print the count to stderr in JSON mode too")
    p.set_defaults(func=cmd_scan)

    p = sub.add_parser("mask", help="mask text or JSON from files or stdin")
    p.add_argument("files", nargs="*")
    policy_args(p)
    p.add_argument("--json", action="store_true", help="input is a JSON document; mask every string in it")
    p.add_argument("--skip-key", action="append", metavar="KEY", help="JSON key to leave alone (repeatable)")
    p.add_argument("--vault-in", metavar="FILE", help="continue numbering from an existing vault")
    p.add_argument("--vault-out", metavar="FILE", help="write the vault here (mode 600) to unmask later")
    p.add_argument("--audit", action="store_true", help="print counts by type to stderr")
    p.set_defaults(func=cmd_mask)

    p = sub.add_parser("unmask", help="put original values back using a vault")
    p.add_argument("files", nargs="*")
    p.add_argument("--vault", required=True, metavar="FILE")
    p.add_argument("--strict", action="store_true", help="only exact [TYPE_n] tokens")
    p.set_defaults(func=cmd_unmask)

    p = sub.add_parser("entities", help="list supported entity types")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_entities)

    p = sub.add_parser("serve", help="run the HTTP API (needs indimask[server])")
    p.add_argument("--host", default=os.environ.get("INDIMASK_HOST", "127.0.0.1"))
    p.add_argument("--port", type=int, default=int(os.environ.get("INDIMASK_PORT", "8080")))
    p.add_argument("--log-level", default="info", choices=["critical", "error", "warning", "info", "debug"])
    p.set_defaults(func=cmd_serve)
    return ap


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        rc: int = args.func(args)
    except (PolicyError, MaskingError, VaultError, OSError, ValueError) as exc:
        sys.stderr.write(f"indimask: error: {exc}\n")
        return 2
    except KeyboardInterrupt:  # pragma: no cover
        return 130
    return rc


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
