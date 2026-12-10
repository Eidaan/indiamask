# Security policy

## Reporting a vulnerability

Please report security issues privately through GitHub: **Security → Report a vulnerability**
on this repository. Do not open a public issue, and do not include real personal data in a
report; synthetic values that pass the checksums are fine (see `bench/generate.py`).

You can expect an acknowledgement within 3 working days and a fix or mitigation plan within
30 days for confirmed issues. Credit is given in the release notes unless you prefer otherwise.

## Supported versions

Security fixes go into the latest minor release of the 1.x line for Python, npm and the Docker
image.

## What counts as a vulnerability

- Personal data reaching the output of `mask` with a policy that should have masked it, in a
  way that is not a documented limit (see the README's Limits section).
- Values, vaults or keys appearing in server logs, metrics, error messages or the extension's
  persistent storage.
- Bypassing API key checks, the body size limit or the per-request policy switch.
- Breaking vault sealing (confidentiality or integrity).
- The extension sending data anywhere, or exposing restored values to the page's scripts
  beyond the visible text.
- ReDoS: input under the default size limit that makes detection take more than a second.

A false negative on a format we do not claim to support, or a single missed value that context
would not reasonably reveal, is a bug: please open a normal issue with synthetic data.

## Design notes for reviewers

- The libraries make no network calls and have no runtime dependencies.
- A vault holds original values; whoever holds it can unmask. Sealed vaults (AES-256-GCM)
  are only as safe as `INDIMASK_VAULT_KEY`.
- Hash tokens are keyed HMAC-SHA-256 truncated to 48 bits: enough to join records, not a
  substitute for encryption. Low-entropy values (PIN codes, phone numbers) can be brute-forced
  by anyone who has the key.
- The server compares API keys in constant time and can store them as SHA-256 digests.
