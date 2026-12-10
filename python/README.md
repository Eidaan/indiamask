# indimask

Find and reversibly mask Indian personal data before text reaches an LLM, a log file or a
dataset: Aadhaar, Aadhaar VID, PAN, TAN, GSTIN, IFSC, bank accounts, UPI IDs, phone numbers,
email, cards, voter ID, passport, driving licence, vehicle numbers, PIN codes, UAN, ABHA,
names and addresses.

- Checksums where they exist (Verhoeff, Luhn, GSTIN mod-36), bank and UPI handle lists, and
  context words in English, Hinglish and Devanagari, so look-alikes are left alone.
- Reversible tokens with a vault you keep, or keyed hashes, partial masks and redaction.
- Zero runtime dependencies, no network calls, fully typed (`py.typed`), Python 3.10+.
- Same results as the TypeScript package (`npm install indimask`), checked in CI.

```bash
pip install indimask                # library and CLI
pip install "indimask[server]"      # plus the HTTP API
pip install "indimask[crypto,yaml]" # sealed vaults, YAML policies
```

## Mask and unmask

```python
from indimask import mask, unmask

r = mask("Mansi Sharma D/o Eidaan Ansari, Aadhaar 2345 6789 0124, PAN ABCPE1234F, call 98765 43210")
r.text
# '[PERSON_1] D/o [PERSON_2], Aadhaar [AADHAAR_1], PAN [PAN_1], call [PHONE_1]'
r.audit()  # counts only, safe to log
# {'policy': 'default', 'total': 5, 'entities': {'AADHAAR': 1, 'PAN': 1, 'PERSON': 2, 'PHONE': 1}, ...}

unmask("Noted [PAN_1] for [PERSON_1].", r.vault)
# 'Noted ABCPE1234F for Mansi Sharma.'
```

The same value always gets the same token within a vault, so a conversation stays coherent.
Pass the vault back in to keep numbering across messages:

```python
from indimask import Masker, Vault

masker, vault = Masker(), Vault()
masker.mask("PAN ABCPE1234F", vault).text  # 'PAN [PAN_1]'
masker.mask("again: ABCPE1234F", vault).text  # 'again: [PAN_1]'
```

`unmask` also accepts the forms models tend to write back (`[ pan_1 ]`, bare `PAN_1`). Use
`StreamUnmasker` for streamed replies; it holds back a partial token until it is complete.

## Detect only

```python
from indimask import detect

for e in detect("IFSC SBIN0001234, UPI mansi@okaxis"):
    print(e.type, e.text, e.start, e.end, e.score)
# IFSC SBIN0001234 5 16 1.0
# UPI_ID mansi@okaxis 22 34 1.0
```

Offsets are Python string indices into the original text, even when the input had Devanagari
digits or zero-width characters.

## JSON

```python
from indimask import Masker

r = Masker().mask_json({"user": {"pan": "ABCPE1234F", "id": "ord_88"}}, skip_keys=["id"])
r.value  # {'user': {'pan': '[PAN_1]', 'id': 'ord_88'}}
```

Keys are never changed; only string values are masked.

## Policies

```python
from indimask import Masker, Policy

Masker(Policy.preset("display")).mask("Aadhaar 2345 6789 0124").text  # 'Aadhaar XXXX XXXX 0124'
Masker(Policy.preset("logs"), hash_key=key).mask(...)  # keyed, irreversible
Masker(Policy.from_file("policy.yaml"))
```

Presets: `llm` (tokens, default), `logs` (keyed hash), `display` (partial), `strict` (redact).
A policy file can change the action, threshold or on/off state per type, allow known values
and add custom recognizers; see the [policy guide](https://github.com/Eidaan/indiamask/blob/main/docs/policy.md).

## Vaults

```python
vault.to_json()  # plain JSON: store it like the secret it is
blob = vault.seal(key)  # AES-256-GCM, needs indimask[crypto]
Vault.unseal(blob, key)
```

The vault format is shared with the TypeScript package.

## LLM clients

```python
from anthropic import Anthropic
from openai import OpenAI
from indimask.llm import wrap_anthropic, wrap_openai

openai = wrap_openai(OpenAI())  # chat.completions.create and responses.create
claude = wrap_anthropic(Anthropic())  # messages.create
```

Sync and async clients, `stream=True`, system prompts, tool-call arguments and tool results are
all covered. Each call gets a fresh vault, your input objects are never modified, and every
other client method passes through untouched.

## Command line

```console
$ indimask scan notes.txt                      # where PII is, values hidden
$ indimask scan *.log --fail-on-find           # exit 1 if anything is found
$ cat ticket.json | indimask mask --json --vault-out vault.json > safe.json
$ indimask unmask reply.txt --vault vault.json
$ indimask entities                            # supported types
$ indimask serve --host 0.0.0.0 --port 8080    # HTTP API (indimask[server])
```

Exit codes: 0 success, 1 PII found with `--fail-on-find`, 2 usage or input error.

## HTTP API

`indimask serve` runs a FastAPI service with API keys, request size limits, Prometheus metrics
and access logs that never contain the text. Configuration, endpoints and the Docker image are
described in the [server guide](https://github.com/Eidaan/indiamask/blob/main/docs/server.md).

## Limits

Detection uses patterns, checksums and context, not a language model. A bare first name with
no label, honorific or relation is not detected. See the
[benchmark notes](https://github.com/Eidaan/indiamask/blob/main/bench/README.md).

License: Apache-2.0.
