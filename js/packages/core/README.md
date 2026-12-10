# indimask

Find and reversibly mask Indian personal data before text reaches an LLM, a log file or a
dataset: Aadhaar, Aadhaar VID, PAN, TAN, GSTIN, IFSC, bank accounts, UPI IDs, phone numbers,
email, cards, voter ID, passport, driving licence, vehicle numbers, PIN codes, UAN, ABHA,
names and addresses.

- Zero dependencies and no network calls. Runs in Node 18+, browsers, Web Workers, Deno, Bun,
  Cloudflare Workers and other edge runtimes. ESM and CommonJS builds with type definitions.
- Checksums (Verhoeff, Luhn, GSTIN mod-36), bank and UPI handle lists, and context words in
  English, Hinglish and Devanagari, so look-alikes are left alone.
- Returns exactly the same detections as the Python package (`pip install indimask`); vaults
  are interchangeable.

```bash
npm install indimask
```

## Mask and unmask

```ts
import { mask, unmask } from "indimask";

const r = mask("Mansi Sharma D/o Eidaan Ansari, Aadhaar 2345 6789 0124, PAN ABCPE1234F, call 98765 43210");
r.text;
// "[PERSON_1] D/o [PERSON_2], Aadhaar [AADHAAR_1], PAN [PAN_1], call [PHONE_1]"
r.audit(); // counts only, safe to log

unmask("Noted [PAN_1] for [PERSON_1].", r.vault);
// "Noted ABCPE1234F for Mansi Sharma."
```

Reuse a `Masker` and pass the same `Vault` to keep tokens stable across a conversation:

```ts
import { Masker, Vault } from "indimask";

const masker = new Masker();
const vault = new Vault();
masker.mask("PAN ABCPE1234F", vault).text; // "PAN [PAN_1]"
masker.mask("again: ABCPE1234F", vault).text; // "again: [PAN_1]"
```

## Streaming replies

```ts
import { StreamUnmasker } from "indimask";

const s = new StreamUnmasker(r.vault);
for await (const chunk of stream) process.stdout.write(s.feed(chunk));
process.stdout.write(s.flush());
```

A token split across chunks (`[PA` + `N_1]`) is held back until it is complete. Pass
`{ jsonEscape: true }` when the text is JSON, such as tool-call arguments.

## Detect only

```ts
import { detect } from "indimask";

detect("IFSC SBIN0001234, UPI mansi@okaxis");
// [{ type: "IFSC", text: "SBIN0001234", start: 5, end: 16, score: 1, ... }, { type: "UPI_ID", ... }]
```

Offsets are UTF-16 indices into the original string (what `String.prototype.slice` uses).

## JSON

```ts
import { maskJson } from "indimask";

maskJson({ user: { pan: "ABCPE1234F", id: "ord_88" } }, { skipKeys: ["id"] }).value;
// { user: { pan: "[PAN_1]", id: "ord_88" } }
```

## Policies

```ts
import { Masker, Policy } from "indimask";

new Masker(Policy.preset("display")).mask("Aadhaar 2345 6789 0124").text; // "Aadhaar XXXX XXXX 0124"
new Masker(Policy.preset("logs"), { hashKey: process.env.INDIMASK_HASH_KEY });
new Masker(Policy.fromJSON(await readFile("policy.json", "utf8")));
```

Presets: `llm` (tokens, default), `logs` (keyed HMAC-SHA-256, irreversible), `display`
(partial), `strict` (redact). Policy files follow
[policy.schema.json](https://github.com/Eidaan/indiamask/blob/main/spec/policy.schema.json); see the
[policy guide](https://github.com/Eidaan/indiamask/blob/main/docs/policy.md).

## Vaults

`vault.toJSON()` and `Vault.fromObject()` use the same format as the Python package, so a
Python service can mask and a Node service can unmask. A vault holds the original values:
store and transmit it like any other secret. Sealed (encrypted) vaults are produced by the
Python package and the HTTP API.

## Limits

Detection uses patterns, checksums and context, not a language model. A bare first name with
no label, honorific or relation is not detected. See the
[benchmark notes](https://github.com/Eidaan/indiamask/blob/main/bench/README.md).

License: Apache-2.0.
