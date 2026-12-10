# indimask

Find and reversibly mask Indian personal data (Aadhaar, PAN, GSTIN, UPI, IFSC, bank accounts,
phone numbers and 13 more types) before text reaches an LLM, a log file or a dataset. Get the
real values back in the model's reply, on your side only.

The packages are called `indimask` on PyPI and npm; this repository is `indiamask`.

One detection spec, two first-class implementations (Python and TypeScript) that return
identical results, plus a CLI, an HTTP API, drop-in OpenAI and Anthropic wrappers and a Chrome
extension for ChatGPT, Claude, Gemini and Copilot.

```text
in   Mansi Sharma D/o Eidaan Ansari, Aadhaar 2345 6789 0124, PAN ABCPE1234F, UPI mansi@okaxis, call 98765 43210
out  [PERSON_1] D/o [PERSON_2], Aadhaar [AADHAAR_1], PAN [PAN_1], UPI [UPI_ID_1], call [PHONE_1]

LLM  Noted [PAN_1] for [PERSON_1].
you  Noted ABCPE1234F for Mansi Sharma.
```

## Why

Generic PII tools are tuned for US and EU data. They miss Aadhaar numbers written with spaces,
GSTINs, UPI handles, IFSC codes, Indian vehicle numbers and names introduced by S/o or D/o, and
plain regex flags every 12-digit order number as an Aadhaar. India's Digital Personal Data
Protection Act, 2023 makes sending that data to a third-party model a compliance question.

indimask validates what it can (Verhoeff for Aadhaar, Luhn for cards, the mod-36 check character
for GSTIN, bank codes for IFSC, PSP handles for UPI) and weighs nearby context words in English,
Hinglish and Devanagari, so it masks real identifiers and leaves look-alikes alone.

| | Micro F1 | Masked character recall |
|---|---|---|
| indimask | **0.978** | **1.000** |
| Naive regex | 0.414 | 0.616 |

Synthetic benchmark of 3,200 Indian documents with hard negatives; see [bench/](bench/README.md)
for what these numbers do and do not claim.

## Packages

| | Install | Docs |
|---|---|---|
| Python library + CLI | `pip install indimask` | [python/README.md](python/README.md) |
| HTTP API server | `pip install "indimask[server]"` or the Docker image | [docs/server.md](docs/server.md) |
| TypeScript / JavaScript | `npm install indimask` | [js/packages/core/README.md](js/packages/core/README.md) |
| Chrome extension | load `js/packages/extension/dist` | [js/packages/extension/README.md](js/packages/extension/README.md) |

The core libraries have **no runtime dependencies** and make **no network calls**.

## Quick start

Python:

```python
from indimask import mask, unmask

r = mask("Refund to mansi@okaxis, PAN ABCPE1234F")
r.text                      # 'Refund to [UPI_ID_1], PAN [PAN_1]'
unmask("Sent to [UPI_ID_1]", r.vault)   # 'Sent to mansi@okaxis'
```

TypeScript:

```ts
import { mask, unmask } from "indimask";

const r = mask("Refund to mansi@okaxis, PAN ABCPE1234F");
r.text; // "Refund to [UPI_ID_1], PAN [PAN_1]"
unmask("Sent to [UPI_ID_1]", r.vault); // "Sent to mansi@okaxis"
```

Wrap an LLM client so every prompt is masked and every reply restored, streaming included:

```python
from openai import OpenAI
from indimask.llm import wrap_openai

client = wrap_openai(OpenAI())
reply = client.chat.completions.create(model="gpt-4.1-mini", messages=[
    {"role": "user", "content": "Draft a KYC note for Mansi, PAN ABCPE1234F"},
])
# The provider saw [PAN_1]; reply.choices[0].message.content contains ABCPE1234F again.
```

Command line:

```console
$ indimask scan app.log --fail-on-find          # CI or pre-commit check, values not printed
$ indimask mask ticket.json --json --vault-out vault.json > safe.json
$ indimask unmask answer.txt --vault vault.json
```

## Actions and presets

Each entity type gets one action: `token` (reversible, the default), `hash` (keyed, one way,
stable across runs), `partial` (last digits visible), `redact` or `allow`.

| Preset | Use it for | Output for the PAN above |
|---|---|---|
| `llm` (default) | prompts you want answered with real values | `[PAN_1]` |
| `logs` | logs and analytics, joinable but irreversible | `[PAN:d9380a09161e]` |
| `display` | screens and support tools | `XXXXXX234F` |
| `strict` | exports and anything leaving the company | `[PAN]` |

Policies are JSON or YAML with a [schema](spec/policy.schema.json): per-type actions and
thresholds, allow lists and custom recognizers. See [docs/policy.md](docs/policy.md).

## Entity types

`AADHAAR` `AADHAAR_VID` `PAN` `TAN` `GSTIN` `IFSC` `BANK_ACCOUNT` `UPI_ID` `PHONE` `EMAIL`
`CREDIT_CARD` `VOTER_ID` `PASSPORT` `DRIVING_LICENCE` `VEHICLE_REG` `PIN_CODE` `UAN` `ABHA`
`PERSON` `ADDRESS`. Scores, validators and context words: [docs/entities.md](docs/entities.md).

## How it is built

- `spec/entities.json` is the single source of truth for patterns, scores and context words.
  Both packages load a copy, and CI fails when a copy drifts.
- 97 golden detection cases and the masking fixtures in `spec/fixtures` run against both
  packages, and the benchmark checks that Python and TypeScript agree on every one of 3,200
  documents.
- Vault files and sealed vaults use one format, so you can mask in a Python service and unmask
  in a Node one.

More in [docs/architecture.md](docs/architecture.md).

## Limits

Detection is pattern, checksum and context based. It does not use a language model, so a bare
first name with no label, honorific or relation ("met Mansi yesterday") is not detected, and a
10-digit number starting with 6 to 9 is treated as a phone number unless context says otherwise.
Treat indimask as one control in a data protection programme, not the whole programme.

## Security

Please report vulnerabilities privately; see [SECURITY.md](SECURITY.md).

## License

Apache-2.0. See [LICENSE](LICENSE).
