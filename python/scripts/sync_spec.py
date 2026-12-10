"""Copy spec/entities.json into the Python package and regenerate the TypeScript copy.

Run from the repository root or anywhere: ``python python/scripts/sync_spec.py``.
``--check`` exits 1 when a copy is stale (used in CI).
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "spec" / "entities.json"
PY = ROOT / "python" / "src" / "indimask" / "data" / "entities.json"
TS_GEN = ROOT / "js" / "packages" / "core" / "scripts" / "gen-spec.mjs"
TS_OUT = ROOT / "js" / "packages" / "core" / "src" / "spec.generated.ts"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="fail if any copy differs from spec/entities.json")
    args = ap.parse_args()
    spec = json.loads(SRC.read_text(encoding="utf-8"))
    if args.check:
        ok = json.loads(PY.read_text(encoding="utf-8")) == spec
        if TS_OUT.exists():
            before = TS_OUT.read_text(encoding="utf-8")
            subprocess.run(["node", str(TS_GEN)], check=True, cwd=TS_GEN.parent.parent)  # noqa: S603, S607
            ok = ok and TS_OUT.read_text(encoding="utf-8") == before
        if not ok:
            print("spec copies are stale: run python python/scripts/sync_spec.py", file=sys.stderr)
            return 1
        print("spec copies are in sync")
        return 0
    shutil.copyfile(SRC, PY)
    subprocess.run(["node", str(TS_GEN)], check=True, cwd=TS_GEN.parent.parent)  # noqa: S603, S607
    print(f"synced {SRC.relative_to(ROOT)} -> python and js")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
