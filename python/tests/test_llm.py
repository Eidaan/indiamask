from __future__ import annotations

import asyncio
import json
from types import SimpleNamespace as NS
from typing import Any

import pytest

from indimask import Policy
from indimask.llm import wrap_anthropic, wrap_openai

PROMPT = 'Name: Eidaan Ansari, PAN ABCPE1234F, address: 12 "Lake" Road, Mumbai'


def split(s: str, n: int = 3) -> list[str]:
    return [s[i : i + n] for i in range(0, len(s), n)]


class Recorder:
    def __init__(self, reply: Any) -> None:
        self.reply = reply
        self.kwargs: dict[str, Any] = {}

    def __call__(self, **kw: Any) -> Any:
        self.kwargs = kw
        return self.reply(kw) if callable(self.reply) else self.reply


def test_openai_chat_roundtrip_and_inputs_untouched() -> None:
    def reply(kw: dict[str, Any]) -> Any:
        args = json.dumps({"pan": "[PAN_1]", "addr": "[ADDRESS_1]"})
        tc = NS(function=NS(name="f", arguments=args))
        return NS(choices=[NS(index=0, message=NS(content="Hi [PERSON_1], PAN_1 noted", tool_calls=[tc]))])

    rec = Recorder(reply)
    client = NS(chat=NS(completions=NS(create=rec)), models="passthrough")
    safe = wrap_openai(client)
    assert safe.models == "passthrough"
    assert "guarded" in repr(safe)
    msgs = [
        {"role": "system", "content": "You help."},
        {
            "role": "user",
            "content": [{"type": "text", "text": PROMPT}, {"type": "image_url", "image_url": {"url": "x"}}],
        },
        {
            "role": "assistant",
            "tool_calls": [{"id": "1", "function": {"name": "f", "arguments": '{"pan": "ABCPE1234F"}'}}],
        },
        {"role": "tool", "content": "PAN ABCPE1234F ok"},
        "not-a-dict",
    ]
    r = safe.chat.completions.create(model="m", messages=msgs)
    sent = rec.kwargs["messages"]
    assert "ABCPE1234F" not in json.dumps(sent)
    assert sent[1]["content"][0]["text"].startswith("Name: [PERSON_1], PAN [PAN_1]")
    assert json.loads(sent[2]["tool_calls"][0]["function"]["arguments"]) == {"pan": "[PAN_1]"}
    assert msgs[1]["content"][0]["text"] == PROMPT  # caller's objects untouched
    assert r.choices[0].message.content == "Hi Eidaan Ansari, ABCPE1234F noted"
    args = json.loads(r.choices[0].message.tool_calls[0].function.arguments)
    assert args == {"pan": "ABCPE1234F", "addr": '12 "Lake" Road, Mumbai'}


def chat_chunks(text: str, args: str) -> list[Any]:
    out: list[Any] = []
    for piece in split(text):
        out.append(NS(choices=[NS(index=0, delta=NS(content=piece, tool_calls=None), finish_reason=None)]))
    for piece in split(args, 4):
        tc = NS(index=0, function=NS(name=None, arguments=piece))
        out.append(NS(choices=[NS(index=0, delta=NS(content=None, tool_calls=[tc]), finish_reason=None)]))
    out.append(NS(choices=[NS(index=0, delta=NS(content=None, tool_calls=None), finish_reason="stop")]))
    out.append(NS(choices=[], usage=NS(total_tokens=5)))
    return out


class FakeStream:
    def __init__(self, items: list[Any]) -> None:
        self.items = items
        self.closed = False
        self.response = "raw"

    def __iter__(self) -> Any:
        return iter(self.items)

    def close(self) -> None:
        self.closed = True


def test_openai_chat_stream_splits_tokens() -> None:
    text = "Sure [PERSON_1], your PAN is [PAN_1] and UPI_ID_9 is unknown [PA"
    args = '{"a": "[ADDRESS_1]"}'
    inner = FakeStream(chat_chunks(text, args))
    safe = wrap_openai(NS(chat=NS(completions=NS(create=lambda **kw: inner))))
    with safe.chat.completions.create(model="m", messages=[{"role": "user", "content": PROMPT}], stream=True) as s:
        assert s.response == "raw"
        chunks = list(s)
    assert inner.closed
    content = "".join(c.choices[0].delta.content or "" for c in chunks if c.choices)
    assert content == "Sure Eidaan Ansari, your PAN is ABCPE1234F and UPI_ID_9 is unknown [PA"
    arg_text = "".join(
        c.choices[0].delta.tool_calls[0].function.arguments
        for c in chunks
        if c.choices and c.choices[0].delta.tool_calls
    )
    assert json.loads(arg_text) == {"a": '12 "Lake" Road, Mumbai'}
    assert len(chunks) == len(chat_chunks(text, args))


def test_openai_chat_stream_without_finish_reason_still_flushes() -> None:
    items = [
        NS(choices=[NS(index=0, delta=NS(content=p, tool_calls=None), finish_reason=None)]) for p in ["x [PAN", "_1]"]
    ]
    safe = wrap_openai(NS(chat=NS(completions=NS(create=lambda **kw: FakeStream(items)))))
    s = safe.chat.completions.create(messages=[{"role": "user", "content": "PAN ABCPE1234F"}], stream=True)
    assert "".join(c.choices[0].delta.content for c in s) == "x ABCPE1234F"


def test_openai_responses() -> None:
    def reply(kw: dict[str, Any]) -> Any:
        return NS(
            output=[
                NS(
                    type="message", content=[NS(type="output_text", text="Hi [PERSON_1]"), NS(type="refusal", text="x")]
                ),
                NS(type="function_call", arguments='{"p": "[PAN_1]"}'),
                NS(type="reasoning"),
            ]
        )

    rec = Recorder(reply)
    safe = wrap_openai(NS(responses=NS(create=rec)))
    r = safe.responses.create(model="m", instructions="PAN ABCPE1234F", input=PROMPT)
    assert rec.kwargs["instructions"] == "PAN [PAN_1]"
    assert r.output[0].content[0].text == "Hi Eidaan Ansari"
    assert json.loads(r.output[1].arguments) == {"p": "ABCPE1234F"}
    r = safe.responses.create(
        model="m",
        input=[
            {"role": "user", "content": [{"type": "input_text", "text": PROMPT}]},
            {"type": "function_call", "arguments": '{"p": "ABCPE1234F"}'},
            {"type": "function_call_output", "output": "PAN ABCPE1234F"},
        ],
    )
    sent = json.dumps(rec.kwargs["input"])
    assert "ABCPE1234F" not in sent
    assert "Eidaan" not in sent


def test_openai_responses_stream() -> None:
    evs: list[Any] = [NS(type="response.created")]
    evs += [
        NS(type="response.output_text.delta", output_index=0, content_index=0, delta=p) for p in split("PAN: [PAN_1].")
    ]
    evs.append(NS(type="response.output_text.done", output_index=0, content_index=0, text="PAN: [PAN_1]."))
    evs += [
        NS(type="response.function_call_arguments.delta", output_index=1, delta=p) for p in split('{"a":"[ADDRESS_1]"}')
    ]
    evs.append(NS(type="response.function_call_arguments.done", output_index=1, arguments='{"a":"[ADDRESS_1]"}'))
    item = NS(type="message", content=[NS(type="output_text", text="[PAN_1]")])
    evs.append(NS(type="response.output_item.done", item=item))
    evs.append(
        NS(
            type="response.completed",
            response=NS(output=[NS(type="message", content=[NS(type="output_text", text="[PAN_1]")])]),
        )
    )
    safe = wrap_openai(NS(responses=NS(create=lambda **kw: FakeStream(evs))))
    out = list(safe.responses.create(input=PROMPT, stream=True))
    text = "".join(e.delta for e in out if e.type == "response.output_text.delta")
    assert text == "PAN: ABCPE1234F."
    assert out[-1].response.output[0].content[0].text == "ABCPE1234F"
    args = "".join(e.delta for e in out if e.type == "response.function_call_arguments.delta")
    assert json.loads(args) == {"a": '12 "Lake" Road, Mumbai'}
    assert next(e for e in out if e.type.endswith(".done")).text == "PAN: ABCPE1234F."
    assert item.content[0].text == "ABCPE1234F"


def test_anthropic_roundtrip_and_stream() -> None:
    def reply(kw: dict[str, Any]) -> Any:
        if kw.get("stream"):
            evs: list[Any] = [
                NS(type="message_start"),
                NS(type="content_block_start", index=0, content_block=NS(type="text", text="")),
            ]
            evs += [
                NS(type="content_block_delta", index=0, delta=NS(type="text_delta", text=p))
                for p in split("Hello [PERSON_1] / [PAN_1")
            ]
            evs.append(NS(type="content_block_delta", index=0, delta=NS(type="text_delta", text="]")))
            evs.append(NS(type="content_block_stop", index=0))
            evs.append(NS(type="content_block_start", index=1, content_block=NS(type="tool_use", input={})))
            evs += [
                NS(type="content_block_delta", index=1, delta=NS(type="input_json_delta", partial_json=p))
                for p in split('{"a": "[ADDRESS_1]"}')
            ]
            evs.append(NS(type="content_block_delta", index=1, delta=NS(type="other")))
            evs.append(NS(type="content_block_stop", index=1))
            evs.append(NS(type="message_stop"))
            return FakeStream(evs)
        return NS(content=[NS(type="text", text="Hi [PERSON_1]"), NS(type="tool_use", input={"x": ["[PAN_1]", 3]})])

    rec = Recorder(reply)
    safe = wrap_anthropic(NS(messages=NS(create=rec)))
    msgs = [
        {"role": "user", "content": PROMPT},
        {"role": "assistant", "content": [{"type": "tool_use", "input": {"pan": "ABCPE1234F"}}]},
        {
            "role": "user",
            "content": [
                {"type": "tool_result", "content": [{"type": "text", "text": "PAN ABCPE1234F"}]},
                "PAN ABCPE1234F",
            ],
        },
        "raw",
    ]
    r = safe.messages.create(
        model="m", system=[{"type": "text", "text": "PAN ABCPE1234F"}], messages=msgs, max_tokens=5
    )
    assert "ABCPE1234F" not in json.dumps(rec.kwargs["messages"]) + json.dumps(rec.kwargs["system"])
    assert r.content[0].text == "Hi Eidaan Ansari"
    assert r.content[1].input == {"x": ["ABCPE1234F", 3]}
    out = list(safe.messages.create(model="m", system="hi", messages=msgs, max_tokens=5, stream=True))
    text = "".join(e.delta.text for e in out if e.type == "content_block_delta" and e.delta.type == "text_delta")
    assert text == "Hello Eidaan Ansari / ABCPE1234F"
    pj = "".join(
        e.delta.partial_json for e in out if e.type == "content_block_delta" and e.delta.type == "input_json_delta"
    )
    assert json.loads(pj) == {"a": '12 "Lake" Road, Mumbai'}
    assert [e.type for e in out][-1] == "message_stop"
    with pytest.raises(TypeError):
        wrap_anthropic(NS())


def test_async_clients() -> None:
    class AStream:
        def __init__(self, items: list[Any]) -> None:
            self.items = items
            self.closed = False

        def __aiter__(self) -> Any:
            async def gen() -> Any:
                for i in self.items:
                    yield i

            return gen()

        async def close(self) -> None:
            self.closed = True

    seen: dict[str, Any] = {}

    async def create(**kw: Any) -> Any:
        seen.update(kw)
        if kw.get("stream"):
            return AStream(chat_chunks("ok [PAN_1]", "{}"))
        return NS(choices=[NS(index=0, message=NS(content="[PAN_1]", tool_calls=None))])

    async def run() -> None:
        safe = wrap_openai(NS(chat=NS(completions=NS(create=create))), policy=Policy())
        r = await safe.chat.completions.create(messages=[{"role": "user", "content": "PAN ABCPE1234F"}])
        assert r.choices[0].message.content == "ABCPE1234F"
        assert seen["messages"][0]["content"] == "PAN [PAN_1]"
        s = await safe.chat.completions.create(messages=[{"role": "user", "content": "PAN ABCPE1234F"}], stream=True)
        got = ""
        async with s as stream:
            async for c in stream:
                if c.choices and c.choices[0].delta.content:
                    got += c.choices[0].delta.content
        assert got == "ok ABCPE1234F"
        assert s.items is not None
        s2 = await safe.chat.completions.create(messages=[], stream=True)
        first = await s2.__anext__()
        assert first is not None

    asyncio.run(run())


def test_dict_responses_and_non_list_inputs() -> None:
    rec = Recorder(
        {
            "choices": [
                {"index": 0, "message": {"content": "[PAN_1]", "tool_calls": [{"function": {"arguments": None}}]}}
            ]
        }
    )
    safe = wrap_openai(NS(chat=NS(completions=NS(create=rec))))
    r = safe.chat.completions.create(messages="PAN ABCPE1234F")
    assert rec.kwargs["messages"] == "PAN ABCPE1234F"  # not a list, passed through
    assert r["choices"][0]["message"]["content"] == "[PAN_1]"
    r = safe.chat.completions.create(
        messages=[
            {
                "role": "user",
                "content": "PAN ABCPE1234F",
                "tool_calls": [{"function": {"arguments": "not json PAN ABCPE1234F"}}],
            }
        ]
    )
    assert rec.kwargs["messages"][0]["tool_calls"][0]["function"]["arguments"] == "not json PAN [PAN_1]"
    assert r["choices"][0]["message"]["content"] == "ABCPE1234F"
