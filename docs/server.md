# HTTP API

`indimask serve` exposes the library over HTTP for services that are not written in Python or
TypeScript, or that should not hold vault keys themselves.

## Run it

```bash
pip install "indimask[server]"
export INDIMASK_API_KEYS="$(openssl rand -hex 32)"
export INDIMASK_VAULT_KEY="$(openssl rand -base64 32)"
indimask serve --host 0.0.0.0 --port 8080
```

Docker (the image runs as a non-root user and has a health check):

```bash
docker build -f python/Dockerfile -t indimask .
docker run --rm -p 127.0.0.1:8080:8080 --env-file .env indimask
```

[`docker-compose.yml`](../docker-compose.yml) adds a read-only root filesystem and drops all
Linux capabilities. Release builds are also published to `ghcr.io/eidaan/indiamask`.

## Configuration

| Variable | Default | Meaning |
|---|---|---|
| `INDIMASK_API_KEYS` | none | Comma separated keys. An entry `sha256:<hex>` matches a key by its SHA-256 digest, so the plain key need not sit in config. Required unless anonymous access is allowed. |
| `INDIMASK_ALLOW_ANONYMOUS` | `false` | Serve without keys. Only behind another auth layer. |
| `INDIMASK_VAULT_KEY` | random per process | Base64 of 32 bytes; seals vaults with AES-256-GCM. Without it, sealed vaults stop working on restart and across replicas, and `/readyz` reports `ephemeral_vault_key: true`. |
| `INDIMASK_HASH_KEY` | none | Key for the `hash` action. |
| `INDIMASK_POLICY_FILE` | built-in `llm` | Server default policy, JSON or YAML. |
| `INDIMASK_ALLOW_REQUEST_POLICY` | `true` | Let callers send a preset name or policy object per request. Set `false` to enforce the server policy. |
| `INDIMASK_MAX_BODY_BYTES` | `1048576` | Larger bodies get 413. |
| `INDIMASK_MAX_BATCH` | `100` | Items per `/v1/mask/batch` call. |
| `INDIMASK_CORS_ORIGINS` | none | Comma separated origins for browser callers. |
| `INDIMASK_DOCS` | `false` | Serve `/docs` and `/openapi.json`. |
| `INDIMASK_HOST`, `INDIMASK_PORT` | `127.0.0.1`, `8080` | Bind address for `indimask serve`. |

The server refuses to start with no API keys unless anonymous access is allowed explicitly.

## Authentication

Send the key as `Authorization: Bearer <key>` or `X-API-Key: <key>`. Keys are compared in
constant time. `/healthz`, `/readyz` and `/metrics` need no key; keep them on an internal
network.

## Endpoints

All bodies are JSON. Unknown fields are rejected.

### `POST /v1/mask`

```json
{ "text": "Refund to mansi@okaxis, PAN ABCPE1234F", "policy": "llm", "vault": null }
```

```json
{
  "text": "Refund to [UPI_ID_1], PAN [PAN_1]",
  "entities": [{ "type": "UPI_ID", "start": 10, "end": 22, "score": 0.85, "action": "token", "replacement": "[UPI_ID_1]" }],
  "vault": "v1.…",
  "audit": { "policy": "llm", "total": 2, "entities": { "PAN": 1, "UPI_ID": 1 }, "actions": { "token": 2 } }
}
```

`vault` is sealed with the server key: the caller can store it but not read it. Send it back on
the next call to keep tokens stable across a conversation. `policy` is a preset name or a
[policy object](policy.md).

### `POST /v1/unmask`

```json
{ "text": "Sent to [UPI_ID_1]", "vault": "v1.…", "strict": false }
```

returns `{ "text": "Sent to mansi@okaxis" }`. `strict: true` restores only exact `[TYPE_n]`
tokens.

### `POST /v1/mask/json`

`{ "data": <any JSON>, "skip_keys": ["id"], "policy": …, "vault": … }` returns
`{ "data": …, "vault": …, "audit": … }`. Keys are never changed.

### `POST /v1/mask/batch`

`{ "items": ["…", "…"], "policy": …, "vault": … }` masks every item with one shared vault and
returns `{ "results": [{ "text", "entities" }], "vault", "audit" }`.

### `POST /v1/detect`

`{ "text": "…", "entities": ["PAN"], "min_score": 0.5, "include_text": false }` returns
positions and scores. Matched values are included only with `include_text: true`.

### `GET /v1/entities`

Supported types with descriptions.

## Errors

```json
{ "error": { "code": "invalid_policy", "message": "…" } }
```

| Status | Codes |
|---|---|
| 400 | `invalid_policy`, `invalid_vault`, `invalid_entities`, `invalid_json`, `batch_too_large` |
| 401 | `unauthorized` |
| 403 | `policy_not_allowed` |
| 413 | `too_large` |
| 422 | `invalid_request` (validation messages never echo the submitted text) |

## Operations

- **Logs:** one JSON access line per request with method, path, status, duration, request id
  and entity counts. Text, values and vaults are never logged.
- **Metrics** (`/metrics`, Prometheus text): `indimask_requests_total`,
  `indimask_entities_total`, `indimask_chars_total`, `indimask_request_seconds`.
- **Headers:** every response carries `X-Request-ID` (yours is echoed if sent),
  `Cache-Control: no-store` and `X-Content-Type-Options: nosniff`.
- **Scaling:** the service is stateless. Give every replica the same `INDIMASK_VAULT_KEY` and
  `INDIMASK_HASH_KEY`, and run one worker per CPU core.
- **TLS:** terminate TLS at your ingress or load balancer.
