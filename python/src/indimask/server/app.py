"""FastAPI application factory."""

from __future__ import annotations

import json
import logging
import time
import uuid
from collections import OrderedDict
from collections.abc import Awaitable, Callable, MutableMapping
from typing import Any

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse
from pydantic import BaseModel, ConfigDict, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

from .. import ENTITY_TYPES, __version__
from .._spec import load_spec
from ..analyzer import Analyzer
from ..masking import MaskedEntity, Masker, MaskingError, unmask
from ..policy import Policy, PolicyError
from ..vault import Vault, VaultError
from .metrics import Metrics
from .settings import Settings

access_log = logging.getLogger("indimask.access")

Scope = MutableMapping[str, Any]
Message = MutableMapping[str, Any]
Receive = Callable[[], Awaitable[Message]]
Send = Callable[[Message], Awaitable[None]]
ASGIApp = Callable[[Scope, Receive, Send], Awaitable[None]]


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


def _error(status: int, code: str, message: str, headers: dict[str, str] | None = None) -> JSONResponse:
    return JSONResponse({"error": {"code": code, "message": message}}, status_code=status, headers=headers)


# ---------------------------------------------------------------- body limit


class BodyLimit:
    """Reject bodies over ``limit`` bytes, by header and while streaming."""

    def __init__(self, app: ASGIApp, limit: int) -> None:
        self.app, self.limit = app, limit

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        for k, v in scope.get("headers", []):
            if k == b"content-length":
                try:
                    too_big = int(v) > self.limit
                except ValueError:
                    too_big = True
                if too_big:
                    await _error(413, "too_large", f"body over {self.limit} bytes")(scope, receive, send)
                    return
        # Read the whole body first (it is capped anyway), so an oversized chunked upload
        # gets a clean 413 instead of a parse error deep inside the framework.
        chunks: list[bytes] = []
        seen = 0
        while True:
            msg = await receive()
            if msg["type"] != "http.request":
                break
            body = msg.get("body", b"")
            seen += len(body)
            if seen > self.limit:
                await _error(413, "too_large", f"body over {self.limit} bytes")(scope, receive, send)
                return
            chunks.append(body)
            if not msg.get("more_body", False):
                break
        whole = b"".join(chunks)
        sent = False

        async def replay() -> Message:
            nonlocal sent
            if not sent:
                sent = True
                return {"type": "http.request", "body": whole, "more_body": False}
            return await receive()

        await self.app(scope, replay, send)


# ---------------------------------------------------------------- models

PolicyIn = str | dict[str, Any] | None


class _Base(BaseModel):
    model_config = ConfigDict(extra="forbid")


class MaskIn(_Base):
    text: str
    policy: PolicyIn = Field(None, description="preset name or policy object; default is the server policy")
    vault: str | None = Field(None, description="sealed vault from an earlier call, to keep tokens stable")


class MaskJsonIn(_Base):
    data: Any
    skip_keys: list[str] = Field(default_factory=list, max_length=256)
    policy: PolicyIn = None
    vault: str | None = None


class BatchIn(_Base):
    items: list[str] = Field(min_length=1)
    policy: PolicyIn = None
    vault: str | None = None


class UnmaskIn(_Base):
    text: str
    vault: str
    strict: bool = False


class DetectIn(_Base):
    text: str
    entities: list[str] | None = None
    min_score: float | None = Field(None, ge=0, le=1)
    include_text: bool = False


def _entity_out(e: MaskedEntity) -> dict[str, Any]:
    return {
        "type": e.type,
        "start": e.start,
        "end": e.end,
        "score": e.score,
        "action": e.action,
        "replacement": e.replacement,
    }


# ---------------------------------------------------------------- app


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the app. With no argument, settings come from ``INDIMASK_*`` environment variables."""
    s = settings or Settings.from_env()
    metrics = Metrics()
    default_masker = Masker(s.policy, hash_key=s.hash_key)
    cache: OrderedDict[str, Masker] = OrderedDict()

    app = FastAPI(
        title="indimask",
        version=__version__,
        description="Find and reversibly mask Indian PII.",
        docs_url="/docs" if s.docs else None,
        redoc_url=None,
        openapi_url="/openapi.json" if s.docs else None,
    )
    if s.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=list(s.cors_origins),
            allow_methods=["GET", "POST"],
            allow_headers=["Authorization", "Content-Type", "X-API-Key", "X-Request-ID"],
        )

    def masker_for(policy: PolicyIn) -> Masker:
        if policy is None:
            return default_masker
        if not s.allow_request_policy:
            raise ApiError(403, "policy_not_allowed", "this server does not accept per-request policies")
        key = policy if isinstance(policy, str) else json.dumps(policy, sort_keys=True)
        m = cache.get(key)
        if m is None:
            try:
                pol = Policy.preset(policy) if isinstance(policy, str) else Policy.from_dict(policy)
                m = Masker(pol, hash_key=s.hash_key)
            except (PolicyError, MaskingError, ValueError) as exc:
                raise ApiError(400, "invalid_policy", str(exc)) from exc
            cache[key] = m
            if len(cache) > 128:
                cache.popitem(last=False)
        else:
            cache.move_to_end(key)
        return m

    def open_vault(blob: str | None) -> Vault:
        if blob is None:
            return Vault()
        assert s.vault_key is not None
        try:
            return Vault.unseal(blob, s.vault_key)
        except VaultError as exc:
            raise ApiError(400, "invalid_vault", str(exc)) from exc

    def seal(v: Vault) -> str:
        assert s.vault_key is not None
        return v.seal(s.vault_key)

    async def auth(request: Request) -> None:
        h = request.headers.get("authorization", "")
        key = h[7:].strip() if h.lower().startswith("bearer ") else request.headers.get("x-api-key")
        if not s.key_ok(key):
            raise ApiError(401, "unauthorized", "missing or invalid API key")

    guarded = [Depends(auth)]

    # ----- middleware: request id, timing, access log (never bodies)

    @app.middleware("http")
    async def observe(request: Request, call_next: Callable[[Request], Awaitable[Any]]) -> Any:
        rid = request.headers.get("x-request-id") or uuid.uuid4().hex
        rid = rid[:64]
        t0 = time.perf_counter()
        response = await call_next(request)
        dt = time.perf_counter() - t0
        route = getattr(request.scope.get("route"), "path", "unmatched")
        metrics.observe(request.method, route, response.status_code, dt)
        response.headers["X-Request-ID"] = rid
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        access_log.info(
            json.dumps(
                {
                    "request_id": rid,
                    "method": request.method,
                    "route": route,
                    "status": response.status_code,
                    "ms": round(dt * 1000, 2),
                    "entities": getattr(request.state, "counts", None),
                }
            )
        )
        return response

    @app.exception_handler(ApiError)
    async def api_error(_: Request, exc: ApiError) -> JSONResponse:
        return _error(exc.status, exc.code, exc.message)

    @app.exception_handler(RequestValidationError)
    async def bad_request(_: Request, exc: RequestValidationError) -> JSONResponse:
        # Never echo the input back: it may be the very PII we are protecting.
        where = "; ".join(".".join(str(p) for p in e.get("loc", ())) + ": " + e.get("msg", "") for e in exc.errors())
        return _error(422, "invalid_request", where[:500])

    @app.exception_handler(StarletteHTTPException)
    async def http_error(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        return _error(exc.status_code, "http_error", str(exc.detail))

    def record(request: Request, counts: dict[str, int], chars: int) -> None:
        request.state.counts = counts
        metrics.found(counts, chars)

    # ----- probes

    @app.get("/healthz", include_in_schema=False)
    async def healthz() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/readyz", include_in_schema=False)
    async def readyz() -> dict[str, Any]:
        default_masker.mask("ready 2345 6789 0124")
        return {"status": "ready", "version": __version__, "ephemeral_vault_key": s.ephemeral_vault_key}

    @app.get("/metrics", include_in_schema=False)
    async def prom() -> PlainTextResponse:
        return PlainTextResponse(metrics.render(), media_type="text/plain; version=0.0.4")

    # ----- API

    @app.get("/v1/entities", dependencies=guarded)
    async def entities() -> dict[str, Any]:
        return {"entities": [{"type": e.type, "description": e.description} for e in load_spec().entities]}

    @app.post("/v1/detect", dependencies=guarded)
    def detect(body: DetectIn, request: Request) -> dict[str, Any]:
        if body.entities:
            unknown = set(body.entities) - set(ENTITY_TYPES)
            if unknown:
                raise ApiError(400, "invalid_entities", f"unknown entity type(s): {', '.join(sorted(unknown))}")
        found = Analyzer(entities=body.entities, min_score=body.min_score).analyze(body.text)
        counts: dict[str, int] = {}
        out = []
        for e in found:
            counts[e.type] = counts.get(e.type, 0) + 1
            row: dict[str, Any] = {"type": e.type, "start": e.start, "end": e.end, "score": e.score}
            if body.include_text:
                row["text"] = e.text
            out.append(row)
        record(request, counts, len(body.text))
        return {"entities": out}

    @app.post("/v1/mask", dependencies=guarded)
    def mask_text(body: MaskIn, request: Request) -> dict[str, Any]:
        m = masker_for(body.policy)
        v = open_vault(body.vault)
        r = m.mask(body.text, v)
        record(request, r.counts(), len(body.text))
        return {"text": r.text, "entities": [_entity_out(e) for e in r.entities], "vault": seal(v), "audit": r.audit()}

    @app.post("/v1/mask/json", dependencies=guarded)
    def mask_json(body: MaskJsonIn, request: Request) -> dict[str, Any]:
        m = masker_for(body.policy)
        v = open_vault(body.vault)
        try:
            r = m.mask_json(body.data, v, skip_keys=body.skip_keys)
        except MaskingError as exc:
            raise ApiError(400, "invalid_json", str(exc)) from exc
        record(request, r.counts(), 0)
        return {"data": r.value, "vault": seal(v), "audit": r.audit()}

    @app.post("/v1/mask/batch", dependencies=guarded)
    def mask_batch(body: BatchIn, request: Request) -> dict[str, Any]:
        if len(body.items) > s.max_batch:
            raise ApiError(400, "batch_too_large", f"at most {s.max_batch} items per batch")
        m = masker_for(body.policy)
        v = open_vault(body.vault)
        results = []
        totals: dict[str, int] = {}
        for item in body.items:
            r = m.mask(item, v)
            for k, n in r.counts().items():
                totals[k] = totals.get(k, 0) + n
            results.append({"text": r.text, "entities": [_entity_out(e) for e in r.entities]})
        record(request, totals, sum(len(i) for i in body.items))
        audit = {"policy": m.policy.name, "total": sum(totals.values()), "entities": dict(sorted(totals.items()))}
        return {"results": results, "vault": seal(v), "audit": audit}

    @app.post("/v1/unmask", dependencies=guarded)
    def unmask_text(body: UnmaskIn) -> dict[str, Any]:
        v = open_vault(body.vault)
        return {"text": unmask(body.text, v, lenient=not body.strict)}

    app.add_middleware(BodyLimit, limit=s.max_body_bytes)
    return app
