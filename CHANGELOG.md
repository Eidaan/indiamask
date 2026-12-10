# Changelog

All notable changes are listed here. The project follows [Semantic Versioning](https://semver.org/);
Python, npm and Docker releases share one version number.

## [Unreleased]

## [1.0.0] - 2026-12-10

First release.

### Detection

- 20 entity types: Aadhaar, Aadhaar VID, PAN, TAN, GSTIN, IFSC, bank account, UPI ID, phone,
  email, credit card, voter ID, passport, driving licence, vehicle registration, PIN code, UAN,
  ABHA, person names (with label, honorific or relation) and labelled addresses.
- Checksums: Verhoeff (Aadhaar, VID), Luhn (cards), GSTIN mod-36; bank code, UPI handle and
  state code lists.
- Context words in English, Hinglish and Devanagari; Indic and full-width digits; zero-width
  characters inside numbers.
- Single shared spec (`spec/entities.json`) with JSON schemas for the spec and for policies.

### Python (`pip install indimask`)

- `mask`, `unmask`, `detect`, `mask_json`, `Masker`, `Policy`, `Vault`, `StreamUnmasker`.
- Actions `token`, `hash`, `partial`, `redact`, `allow`; presets `llm`, `logs`, `display`,
  `strict`; JSON and YAML policies with custom recognizers.
- AES-256-GCM sealed vaults (`indimask[crypto]`).
- `indimask` CLI: `scan`, `mask`, `unmask`, `entities`, `serve`.
- HTTP API (`indimask[server]`) with API keys, size limits, metrics and a hardened Docker image.
- OpenAI and Anthropic client wrappers, sync and async, with streaming and tool calls.

### TypeScript (`npm install indimask`)

- Same API and identical detections, zero dependencies, ESM and CommonJS.

### Chrome extension

- Masks on paste and checks on send for ChatGPT, Claude, Gemini and Copilot; restores values in
  replies on the device only; no network access.

### Quality

- Synthetic benchmark of 3,200 documents: micro F1 0.978 and masked character recall 1.000,
  against 0.414 and 0.616 for a naive regex baseline; Python and TypeScript agree on every
  document.

[Unreleased]: https://github.com/Eidaan/indiamask/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/Eidaan/indiamask/releases/tag/v1.0.0
