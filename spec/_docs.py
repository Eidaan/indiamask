"""Write docs/entities.md from spec/entities.json. CI fails if the page is stale.

Usage: python spec/_docs.py > docs/entities.md
"""

import json
from pathlib import Path

spec = json.loads((Path(__file__).parent / "entities.json").read_text(encoding="utf-8"))


def partial(p: dict) -> str:
    style = p["style"]
    return {"last_n": f"last {p.get('keep')} visible", "name": "initials", "email": "first letter + domain", "none": "fully hidden"}[style]


print("# Entity types\n")
print("Generated from `spec/entities.json` by `spec/_docs.py`. Do not edit by hand.\n")
print("Scores are points out of 100: a match starts at the base score, gains the context boost when one of")
print("the context words appears nearby, and is kept when it reaches `min_score`")
print(f"(default {spec['defaults']['min_score']}). Types marked *needs context* are only reported when a context word is present.\n")
print("| Type | What it is | Checked by | Base | Context boost | `display` preset |")
print("|---|---|---|---|---|---|")
for e in spec["entities"]:
    need = " *(needs context)*" if e["requires_context"] else ""
    check = e["validator"] or "pattern only"
    print(f"| `{e['type']}` | {e['label']}: {e['description']}{need} | {check} | {e['base_score']} | +{e['context_boost']} | {partial(e['partial'])} |")
print("\n## Context words\n")
for e in spec["entities"]:
    if e["context"]:
        words = ", ".join(f"`{w}`" for w in e["context"][:12])
        more = f" and {len(e['context']) - 12} more" if len(e["context"]) > 12 else ""
        print(f"- **{e['type']}**: {words}{more}")
