"""Drop-in wrappers that mask prompts before they reach an LLM and unmask the reply.

Works with the official OpenAI and Anthropic Python SDKs (sync and async, streaming or not)
without importing them: the wrappers only touch the request arguments and response fields.

>>> from types import SimpleNamespace as NS
>>> def create(**kw):  # a stand-in for client.chat.completions.create
...     seen = kw["messages"][0]["content"]
...     return NS(choices=[NS(index=0, message=NS(content=f"I saw: {seen}", tool_calls=None))])
>>> client = NS(chat=NS(completions=NS(create=create)))
>>> safe = wrap_openai(client)
>>> r = safe.chat.completions.create(model="m", messages=[{"role": "user", "content": "PAN ABCPE1234F"}])
>>> r.choices[0].message.content
'I saw: PAN ABCPE1234F'

The model itself only saw ``PAN [PAN_1]``. Each call masks the full message list with a fresh
vault, so tokens are stable across turns and one user's values never leak into another's reply.
"""

from __future__ import annotations

import inspect
import json
from collections import deque
from collections.abc import AsyncIterator, Callable, Iterator, Mapping
from typing import Any

from .masking import Masker, StreamUnmasker, unmask
from .policy import Policy
from .vault import Vault

__all__ = ["LLMGuard", "wrap_anthropic", "wrap_openai"]


def _get(obj: Any, name: str, default: Any = None) -> Any:
    if isinstance(obj, Mapping):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _set(obj: Any, name: str, value: Any) -> None:
    if isinstance(obj, dict):
        obj[name] = value
    else:
        setattr(obj, name, value)


class LLMGuard:
    """Masks request payloads and unmasks responses. One guard per wrapped client."""

    def __init__(self, masker: Masker | None = None, *, policy: Policy | None = None) -> None:
        self.masker = masker or Masker(policy)

    # ----- masking inputs (always on copies, never the caller's objects)

    def text(self, s: Any, vault: Vault) -> Any:
        return self.masker.mask(s, vault).text if isinstance(s, str) and s else s

    def value(self, v: Any, vault: Vault) -> Any:
        """Mask every string in a JSON-like value."""
        return self.masker.mask_json(v, vault).value

    def json_text(self, s: Any, vault: Vault) -> Any:
        """Mask a JSON string (tool-call arguments) and keep it valid JSON."""
        if not isinstance(s, str) or not s:
            return s
        try:
            return json.dumps(self.value(json.loads(s), vault), ensure_ascii=False)
        except ValueError:
            return self.text(s, vault)

    def _parts(self, content: Any, vault: Vault, text_types: tuple[str, ...]) -> Any:
        if isinstance(content, str):
            return self.text(content, vault)
        if not isinstance(content, list):
            return content
        out = []
        for part in content:
            if isinstance(part, Mapping):
                p = dict(part)
                t = p.get("type")
                if t in text_types and "text" in p:
                    p["text"] = self.text(p["text"], vault)
                elif t == "tool_result" and "content" in p:
                    p["content"] = self._parts(p["content"], vault, text_types)
                elif t == "tool_use" and "input" in p:
                    p["input"] = self.value(p["input"], vault)
                out.append(p)
            else:
                out.append(self.text(part, vault))
        return out

    def openai_messages(self, messages: Any, vault: Vault) -> Any:
        if not isinstance(messages, list):
            return messages
        out = []
        for msg in messages:
            if not isinstance(msg, Mapping):
                out.append(msg)
                continue
            m = dict(msg)
            if "content" in m:
                m["content"] = self._parts(m["content"], vault, ("text", "input_text", "output_text"))
            if isinstance(m.get("tool_calls"), list):
                calls = []
                for tc in m["tool_calls"]:
                    tc2 = dict(tc)
                    fn = tc2.get("function")
                    if isinstance(fn, Mapping):
                        fn2 = dict(fn)
                        fn2["arguments"] = self.json_text(fn2.get("arguments"), vault)
                        tc2["function"] = fn2
                    calls.append(tc2)
                m["tool_calls"] = calls
            if m.get("type") == "function_call" and "arguments" in m:
                m["arguments"] = self.json_text(m["arguments"], vault)
            if m.get("type") == "function_call_output" and "output" in m:
                m["output"] = self._parts(m["output"], vault, ("input_text", "text"))
            out.append(m)
        return out

    def anthropic_messages(self, messages: Any, vault: Vault) -> Any:
        if not isinstance(messages, list):
            return messages
        out = []
        for msg in messages:
            if isinstance(msg, Mapping):
                m = dict(msg)
                if "content" in m:
                    m["content"] = self._parts(m["content"], vault, ("text",))
                out.append(m)
            else:
                out.append(msg)
        return out

    # ----- unmasking outputs (in place on the SDK's response objects)

    @staticmethod
    def restore(s: Any, vault: Vault) -> Any:
        return unmask(s, vault) if isinstance(s, str) else s

    @staticmethod
    def restore_json_text(s: Any, vault: Vault) -> Any:
        return unmask(s, vault, json_escape=True) if isinstance(s, str) else s

    @classmethod
    def restore_value(cls, v: Any, vault: Vault) -> Any:
        if isinstance(v, str):
            return unmask(v, vault)
        if isinstance(v, Mapping):
            return {k: cls.restore_value(x, vault) for k, x in v.items()}
        if isinstance(v, list):
            return [cls.restore_value(x, vault) for x in v]
        return v

    def openai_chat_response(self, resp: Any, vault: Vault) -> Any:
        for choice in _get(resp, "choices") or []:
            msg = _get(choice, "message")
            if msg is None:
                continue
            _set(msg, "content", self.restore(_get(msg, "content"), vault))
            for tc in _get(msg, "tool_calls") or []:
                fn = _get(tc, "function")
                if fn is not None:
                    _set(fn, "arguments", self.restore_json_text(_get(fn, "arguments"), vault))
        return resp

    def openai_responses_response(self, resp: Any, vault: Vault) -> Any:
        for item in _get(resp, "output") or []:
            kind = _get(item, "type")
            if kind == "message":
                for part in _get(item, "content") or []:
                    if _get(part, "type") == "output_text":
                        _set(part, "text", self.restore(_get(part, "text"), vault))
            elif kind == "function_call":
                _set(item, "arguments", self.restore_json_text(_get(item, "arguments"), vault))
        return resp

    def anthropic_response(self, resp: Any, vault: Vault) -> Any:
        for block in _get(resp, "content") or []:
            kind = _get(block, "type")
            if kind == "text":
                _set(block, "text", self.restore(_get(block, "text"), vault))
            elif kind == "tool_use":
                _set(block, "input", self.restore_value(_get(block, "input"), vault))
        return resp


# ---------------------------------------------------------------- streaming


class _Entry:
    __slots__ = ("event", "keys")

    def __init__(self, event: Any) -> None:
        self.event = event
        self.keys: set[Any] = set()


class _Deferred:
    """Unmask streamed deltas without losing text held back at a token boundary.

    An event is released once every token-in-progress it carries has moved on, so held-back
    text can always be appended to the event it came from, and event order is preserved.
    """

    def __init__(self, vault: Vault) -> None:
        self.vault = vault
        self.units: dict[Any, StreamUnmasker] = {}
        self.holder: dict[Any, tuple[_Entry, Any, str, str]] = {}
        self.queue: deque[_Entry] = deque()
        self.current: _Entry | None = None

    def begin(self, event: Any) -> None:
        self.current = _Entry(event)
        self.queue.append(self.current)

    def delta(self, key: Any, obj: Any, field: str, *, json_escape: bool = False) -> None:
        raw = _get(obj, field)
        if not isinstance(raw, str) or self.current is None:
            return
        unit = self.units.get(key)
        if unit is None:
            unit = self.units[key] = StreamUnmasker(self.vault, json_escape=json_escape)
        out = unit.feed(raw)
        _set(obj, field, out)
        prev = self.holder.get(key)
        if prev is not None:
            prev[0].keys.discard(key)
        self.current.keys.add(key)
        self.holder[key] = (self.current, obj, field, out)

    def finish(self, match: Callable[[Any], bool]) -> None:
        for key in [k for k in self.units if match(k)]:
            rest = self.units.pop(key).flush()
            held = self.holder.pop(key, None)
            if held is None:
                continue
            entry, obj, field, out = held
            if rest:
                _set(obj, field, out + rest)
            entry.keys.discard(key)

    def ready(self) -> Iterator[Any]:
        while self.queue and not self.queue[0].keys:
            yield self.queue.popleft().event

    def drain(self) -> Iterator[Any]:
        self.finish(lambda _k: True)
        while self.queue:
            yield self.queue.popleft().event


def _same_choice(idx: Any) -> Callable[[Any], bool]:
    return lambda k: k[1] == idx


def _openai_chat_event(d: _Deferred, chunk: Any) -> None:
    for choice in _get(chunk, "choices") or []:
        idx = _get(choice, "index", 0)
        delta = _get(choice, "delta")
        if delta is not None:
            d.delta(("c", idx), delta, "content")
            for tc in _get(delta, "tool_calls") or []:
                fn = _get(tc, "function")
                if fn is not None:
                    d.delta(("t", idx, _get(tc, "index", 0)), fn, "arguments", json_escape=True)
        if _get(choice, "finish_reason"):
            d.finish(_same_choice(idx))


def _openai_responses_event(guard: LLMGuard, d: _Deferred, ev: Any) -> None:
    kind = _get(ev, "type", "")
    key = (_get(ev, "output_index"), _get(ev, "content_index"))
    if kind == "response.output_text.delta":
        d.delta(("o", *key), ev, "delta")
    elif kind == "response.output_text.done":
        d.finish(lambda k: k == ("o", *key))
        _set(ev, "text", guard.restore(_get(ev, "text"), d.vault))
    elif kind == "response.function_call_arguments.delta":
        d.delta(("f", key[0]), ev, "delta", json_escape=True)
    elif kind == "response.function_call_arguments.done":
        d.finish(lambda k: k == ("f", key[0]))
        _set(ev, "arguments", guard.restore_json_text(_get(ev, "arguments"), d.vault))
    elif kind in ("response.completed", "response.incomplete", "response.output_item.done"):
        inner = _get(ev, "response")
        if inner is not None:
            guard.openai_responses_response(inner, d.vault)
        item = _get(ev, "item")
        if item is not None:
            guard.openai_responses_response({"output": [item]}, d.vault)


def _anthropic_event(guard: LLMGuard, d: _Deferred, ev: Any) -> None:
    kind = _get(ev, "type", "")
    if kind == "content_block_delta":
        idx = _get(ev, "index", 0)
        delta = _get(ev, "delta")
        dtype = _get(delta, "type")
        if dtype == "text_delta":
            d.delta(idx, delta, "text")
        elif dtype == "input_json_delta":
            d.delta(idx, delta, "partial_json", json_escape=True)
    elif kind == "content_block_stop":
        idx = _get(ev, "index", 0)
        d.finish(lambda k: k == idx)
    elif kind == "content_block_start":
        guard.anthropic_response({"content": [_get(ev, "content_block")]}, d.vault)
    elif kind == "message_stop":
        d.finish(lambda _k: True)


class _SyncStream:
    def __init__(self, inner: Any, vault: Vault, on_event: Callable[[_Deferred, Any], None]) -> None:
        self._inner = inner
        self._d = _Deferred(vault)
        self._on = on_event
        self._it = self._gen()

    def _gen(self) -> Iterator[Any]:
        for ev in self._inner:
            self._d.begin(ev)
            self._on(self._d, ev)
            yield from self._d.ready()
        yield from self._d.drain()

    def __iter__(self) -> Iterator[Any]:
        return self._it

    def __next__(self) -> Any:
        return next(self._it)

    def __enter__(self) -> _SyncStream:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def close(self) -> None:
        close = getattr(self._inner, "close", None)
        if callable(close):
            close()

    def __getattr__(self, name: str) -> Any:
        return getattr(self._inner, name)


class _AsyncStream:
    def __init__(self, inner: Any, vault: Vault, on_event: Callable[[_Deferred, Any], None]) -> None:
        self._inner = inner
        self._d = _Deferred(vault)
        self._on = on_event
        self._it = self._gen()

    async def _gen(self) -> AsyncIterator[Any]:
        async for ev in self._inner:
            self._d.begin(ev)
            self._on(self._d, ev)
            for out in self._d.ready():
                yield out
        for out in self._d.drain():
            yield out

    def __aiter__(self) -> AsyncIterator[Any]:
        return self._it

    async def __anext__(self) -> Any:
        return await self._it.__anext__()

    async def __aenter__(self) -> _AsyncStream:
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.close()

    async def close(self) -> None:
        close = getattr(self._inner, "close", None)
        if callable(close):
            res = close()
            if inspect.isawaitable(res):
                await res

    def __getattr__(self, name: str) -> Any:
        return getattr(self._inner, name)


# ---------------------------------------------------------------- proxies


class _Proxy:
    """Attribute pass-through with a few overrides."""

    def __init__(self, target: Any, overrides: Mapping[str, Any]) -> None:
        object.__setattr__(self, "_target", target)
        object.__setattr__(self, "_overrides", dict(overrides))

    def __getattr__(self, name: str) -> Any:
        ov = object.__getattribute__(self, "_overrides")
        if name in ov:
            return ov[name]
        return getattr(object.__getattribute__(self, "_target"), name)

    def __repr__(self) -> str:
        return f"<indimask guarded {object.__getattribute__(self, '_target')!r}>"


def _wrap_create(
    orig: Callable[..., Any],
    prepare: Callable[[dict[str, Any], Vault], dict[str, Any]],
    finish: Callable[[Any, Vault], Any],
    on_event: Callable[[_Deferred, Any], None],
) -> Callable[..., Any]:
    if inspect.iscoroutinefunction(orig):

        async def acreate(*args: Any, **kwargs: Any) -> Any:
            vault = Vault()
            resp = await orig(*args, **prepare(kwargs, vault))
            if kwargs.get("stream"):
                return _AsyncStream(resp, vault, on_event)
            return finish(resp, vault)

        return acreate

    def create(*args: Any, **kwargs: Any) -> Any:
        vault = Vault()
        resp = orig(*args, **prepare(kwargs, vault))
        if kwargs.get("stream"):
            return _SyncStream(resp, vault, on_event)
        return finish(resp, vault)

    return create


def wrap_openai(client: Any, *, masker: Masker | None = None, policy: Policy | None = None) -> Any:
    """Guard ``chat.completions.create`` and ``responses.create`` of an OpenAI (or compatible) client.

    Everything else on the client passes through unchanged.
    """
    guard = LLMGuard(masker, policy=policy)
    overrides: dict[str, Any] = {}

    chat = getattr(client, "chat", None)
    completions = getattr(chat, "completions", None)
    if completions is not None and hasattr(completions, "create"):

        def prep_chat(kw: dict[str, Any], vault: Vault) -> dict[str, Any]:
            kw = dict(kw)
            if "messages" in kw:
                kw["messages"] = guard.openai_messages(kw["messages"], vault)
            return kw

        create = _wrap_create(completions.create, prep_chat, guard.openai_chat_response, _openai_chat_event)
        overrides["chat"] = _Proxy(chat, {"completions": _Proxy(completions, {"create": create})})

    responses = getattr(client, "responses", None)
    if responses is not None and hasattr(responses, "create"):

        def prep_resp(kw: dict[str, Any], vault: Vault) -> dict[str, Any]:
            kw = dict(kw)
            if "instructions" in kw:
                kw["instructions"] = guard.text(kw["instructions"], vault)
            if "input" in kw:
                inp = kw["input"]
                kw["input"] = guard.text(inp, vault) if isinstance(inp, str) else guard.openai_messages(inp, vault)
            return kw

        def on_resp(d: _Deferred, ev: Any) -> None:
            _openai_responses_event(guard, d, ev)

        create = _wrap_create(responses.create, prep_resp, guard.openai_responses_response, on_resp)
        overrides["responses"] = _Proxy(responses, {"create": create})
    return _Proxy(client, overrides)


def wrap_anthropic(client: Any, *, masker: Masker | None = None, policy: Policy | None = None) -> Any:
    """Guard ``messages.create`` of an Anthropic client (sync or async, ``stream=True`` included)."""
    guard = LLMGuard(masker, policy=policy)
    messages = getattr(client, "messages", None)
    if messages is None or not hasattr(messages, "create"):
        raise TypeError("client has no messages.create")

    def prep(kw: dict[str, Any], vault: Vault) -> dict[str, Any]:
        kw = dict(kw)
        if "system" in kw:
            kw["system"] = guard._parts(kw["system"], vault, ("text",))
        if "messages" in kw:
            kw["messages"] = guard.anthropic_messages(kw["messages"], vault)
        return kw

    def on_ev(d: _Deferred, ev: Any) -> None:
        _anthropic_event(guard, d, ev)

    create = _wrap_create(messages.create, prep, guard.anthropic_response, on_ev)
    return _Proxy(client, {"messages": _Proxy(messages, {"create": create})})
