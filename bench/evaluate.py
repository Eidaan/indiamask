"""Score indimask (and a naive regex baseline) on the synthetic corpus.

    python bench/evaluate.py                       # print the table
    python bench/evaluate.py --gate                # exit 1 if below bench/thresholds.json
    python bench/evaluate.py --json results.json   # machine-readable results
    python bench/evaluate.py --dump detections.jsonl  # for the TypeScript parity check

Metrics, per type and micro-averaged:
- exact: type and span must both match the ground truth.
- masked: share of ground-truth PII characters covered by any detection of any type. This is
  what matters for privacy: a value masked under the wrong label is still not leaked.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from generate import generate  # noqa: E402

Span = tuple[str, int, int]

NAIVE = {
    "AADHAAR": r"\b\d{4}\s?\d{4}\s?\d{4}\b",
    "PAN": r"\b[A-Z]{5}\d{4}[A-Z]\b",
    "GSTIN": r"\b\d{2}[A-Z]{5}\d{4}[A-Z][A-Z0-9]Z[A-Z0-9]\b",
    "IFSC": r"\b[A-Z]{4}0[A-Z0-9]{6}\b",
    "PHONE": r"(?:\+91[\s-]?)?\b[6-9]\d{9}\b",
    "EMAIL": r"\b[\w.+-]+@[\w-]+\.[\w.]+\b",
    "UPI_ID": r"\b[\w.-]+@[a-z]+\b",
    "CREDIT_CARD": r"\b(?:\d[ -]?){13,16}\b",
    "BANK_ACCOUNT": r"\b\d{9,18}\b",
}


def naive(text: str) -> list[Span]:
    out: list[Span] = []
    for t, rx in NAIVE.items():
        out += [(t, m.start(), m.end()) for m in re.finditer(rx, text)]
    return out


def indimask_detector() -> Any:
    from indimask import Analyzer

    a = Analyzer()
    return lambda text: [(e.type, e.start, e.end) for e in a.analyze(text)]


def score(docs: list[dict[str, Any]], detect: Any) -> dict[str, Any]:
    tp: dict[str, int] = defaultdict(int)
    fp: dict[str, int] = defaultdict(int)
    fn: dict[str, int] = defaultdict(int)
    covered = 0
    total_chars = 0
    t0 = time.perf_counter()
    found_all = [detect(d["text"]) for d in docs]
    elapsed = time.perf_counter() - t0
    for d, found in zip(docs, found_all, strict=True):
        gold = {(e["type"], e["start"], e["end"]) for e in d["entities"]}
        pred = set(found)
        for g in gold:
            (tp if g in pred else fn)[g[0]] += 1
        for p in pred - gold:
            fp[p[0]] += 1
        mask = bytearray(len(d["text"]))
        for _t, s, e in pred:
            mask[s:e] = b"\x01" * (e - s)
        for _t, s, e in gold:
            total_chars += e - s
            covered += sum(mask[s:e])
    types = sorted(set(tp) | set(fp) | set(fn))
    rows = {}
    for t in types:
        p = tp[t] / (tp[t] + fp[t]) if tp[t] + fp[t] else 0.0
        r = tp[t] / (tp[t] + fn[t]) if tp[t] + fn[t] else 0.0
        f = 2 * p * r / (p + r) if p + r else 0.0
        rows[t] = {"tp": tp[t], "fp": fp[t], "fn": fn[t], "precision": p, "recall": r, "f1": f}
    stp, sfp, sfn = sum(tp.values()), sum(fp.values()), sum(fn.values())
    p = stp / (stp + sfp) if stp + sfp else 0.0
    r = stp / (stp + sfn) if stp + sfn else 0.0
    chars = sum(len(d["text"]) for d in docs)
    return {
        "per_type": rows,
        "micro": {"precision": p, "recall": r, "f1": 2 * p * r / (p + r) if p + r else 0.0},
        "masked_char_recall": covered / total_chars if total_chars else 0.0,
        "docs": len(docs),
        "chars_per_second": chars / elapsed if elapsed else 0.0,
    }


def table(name: str, res: dict[str, Any]) -> str:
    lines = [f"### {name}", "", "| Type | Precision | Recall | F1 | TP | FP | FN |", "|---|---|---|---|---|---|---|"]
    for t, r in res["per_type"].items():
        lines.append(
            f"| {t} | {r['precision']:.3f} | {r['recall']:.3f} | {r['f1']:.3f} | {r['tp']} | {r['fp']} | {r['fn']} |"
        )
    m = res["micro"]
    lines.append(f"| **micro** | **{m['precision']:.3f}** | **{m['recall']:.3f}** | **{m['f1']:.3f}** | | | |")
    lines += [
        "",
        f"Masked character recall: **{res['masked_char_recall']:.4f}**. "
        f"Throughput: {res['chars_per_second'] / 1e6:.2f} M chars/s on {res['docs']} docs.",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--docs", type=int, default=3200)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--gate", action="store_true")
    ap.add_argument("--json", metavar="FILE")
    ap.add_argument("--dump", metavar="FILE", help="write the corpus with indimask detections, for parity checks")
    ap.add_argument("--no-baseline", action="store_true")
    a = ap.parse_args()
    docs = generate(a.docs, a.seed)
    det = indimask_detector()
    res = {"indimask": score(docs, det)}
    if not a.no_baseline:
        res["naive_regex"] = score(docs, naive)
    print(table("indimask", res["indimask"]))
    if "naive_regex" in res:
        print(table("Naive regex baseline", res["naive_regex"]))
    if a.json:
        Path(a.json).write_text(json.dumps(res, indent=2), encoding="utf-8")
    if a.dump:
        with open(a.dump, "w", encoding="utf-8") as fh:
            for d in docs:
                found = [{"type": t, "start": s, "end": e} for t, s, e in det(d["text"])]
                fh.write(json.dumps({"id": d["id"], "text": d["text"], "found": found}, ensure_ascii=False) + "\n")
    if a.gate:
        th = json.loads((HERE / "thresholds.json").read_text(encoding="utf-8"))
        ours = res["indimask"]
        bad = []
        if ours["micro"]["f1"] < th["micro_f1"]:
            bad.append(f"micro F1 {ours['micro']['f1']:.3f} < {th['micro_f1']}")
        if ours["masked_char_recall"] < th["masked_char_recall"]:
            bad.append(f"masked char recall {ours['masked_char_recall']:.4f} < {th['masked_char_recall']}")
        for t, min_f1 in th["per_type_f1"].items():
            got = ours["per_type"].get(t, {}).get("f1", 0.0)
            if got < min_f1:
                bad.append(f"{t} F1 {got:.3f} < {min_f1}")
        if bad:
            print("GATE FAILED:\n  " + "\n  ".join(bad), file=sys.stderr)
            return 1
        print("gate passed", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
