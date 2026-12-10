# Policies

A policy says which types to look for, how sure a match must be, and what to replace each one
with. The same document works in Python (`Policy.from_dict`, `Policy.from_file`), TypeScript
(`Policy.fromObject`, `Policy.fromJSON`), the CLI (`--policy`) and the server
(`INDIMASK_POLICY_FILE`, or a `policy` field per request). Editors can validate it against
[`spec/policy.schema.json`](../spec/policy.schema.json).

## Actions

| Action | Output for `ABCPE1234F` | Reversible | Notes |
|---|---|---|---|
| `token` | `[PAN_1]` | yes, with the vault | default; same value, same token within a vault |
| `hash` | `[PAN:d9380a09161e]` | no | HMAC-SHA-256 with your key; stable across runs, so logs stay joinable |
| `partial` | `XXXXXX234F` | no | per-type style: last 4, last 3, initials, `m***@domain` |
| `redact` | `[PAN]` | no | type only |
| `allow` | `ABCPE1234F` | n/a | detected and counted, left as is |

`hash` needs a key (`hash_key=` / `hashKey`, the CLI's `--hash-key-env`, or the server's
`INDIMASK_HASH_KEY`). Use at least 32 random bytes and keep it secret: with the key, anyone can
test guesses against a hash.

## Presets

| Preset | Default action |
|---|---|
| `llm` | `token` |
| `logs` | `hash` |
| `display` | `partial` |
| `strict` | `redact` |

A policy can start from a preset and override parts of it with `preset: logs`.

## Document

```yaml
# yaml-language-server: $schema=../spec/policy.schema.json
version: 1
name: support-tickets
preset: llm
min_score: 0.5           # 0..1, applied to every type unless overridden
entities:
  GSTIN: allow           # shorthand: just the action
  PIN_CODE:
    enabled: false       # do not look for it at all
  CREDIT_CARD: redact
  PERSON:
    min_score: 0.7       # names only with a strong label or relation
allow_values:            # never masked, compared after normalising (spaces, case)
  - support@example.com
custom:
  - type: TICKET_ID
    pattern: "\\bTKT-[0-9]{6}\\b"
    score: 0.95
  - type: EMPLOYEE_ID
    pattern: "\\bDX[0-9]{5}\\b"
    context: [employee, emp id, staff]
    requires_context: true
```

The full example is [examples/policy.yaml](examples/policy.yaml) and is tested in CI.

Rules:

- Unknown keys and unknown entity types are errors, so a typo cannot silently turn masking off.
- Custom `type` names are `UPPER_SNAKE_CASE`. `pattern` must behave the same in Python `re`
  and JavaScript `RegExp`: stick to classes, groups, alternation, quantifiers and lookarounds.
  `flags` may contain `i` and `m`. `group` picks a capture group as the value.
- A custom recognizer with `context` gains score when a context word is within the usual
  window; with `requires_context: true` it is reported only then.
- Overlaps are resolved the same way as built-in types: the longer match wins, then the higher
  score.

## Scores

Built-in types score in points out of 100 (see [entities.md](entities.md)); a policy's
`min_score` of 0.5 means 50 points. Raising `min_score` for a type trades recall for precision:
for example `PHONE: {min_score: 0.9}` keeps only numbers with a phone word nearby.
