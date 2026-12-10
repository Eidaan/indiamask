# LLM client wrappers (Python)

`indimask.llm` wraps an OpenAI or Anthropic client so personal data never leaves your process
and the reply comes back with the real values.

```python
from anthropic import AsyncAnthropic
from openai import OpenAI
from indimask import Policy
from indimask.llm import wrap_anthropic, wrap_openai

client = wrap_openai(OpenAI())                         # also any OpenAI-compatible client
claude = wrap_anthropic(AsyncAnthropic(), policy=Policy.from_file("policy.yaml"))
```

## What is covered

| Client method | Masked on the way out | Restored on the way back |
|---|---|---|
| OpenAI `chat.completions.create` | message text and content parts, assistant tool-call arguments, tool results | message text, tool-call arguments, streamed deltas |
| OpenAI `responses.create` | `instructions`, string or item `input` | `output_text`, output items, streamed `response.output_text.delta` events |
| Anthropic `messages.create` | `system`, text blocks, `tool_use` input, `tool_result` content | text blocks, `tool_use` input, streamed `text_delta` and `input_json_delta` events |

Sync and async clients both work, with and without `stream=True`. Every other attribute of the
client is passed through unchanged.

## How it behaves

- Each call gets its own vault. The same value gets the same token everywhere in that call,
  including earlier turns you resend, so the model sees a consistent conversation.
- Your `messages` and other inputs are copied, never modified in place.
- Tool-call arguments are JSON: values are masked inside the parsed JSON and restored with JSON
  escaping, so arguments stay valid JSON when a value contains a quote or backslash.
- Streaming: a token split across chunks is held back until complete, then released with the
  real value. Only the text of a pending partial token is held back.
- The model may write a token in a slightly different form (`[ pan_1 ]`, `PAN_1`); those are
  restored too. Tokens that are not in the vault are left as they are.

## What it does not do

- It does not mask files, images or audio you attach.
- It does not change what the provider logs about request metadata.
- It is a guard for your prompts, not a content filter for the model's output.

For TypeScript, combine `Masker` and `StreamUnmasker` from the `indimask` npm package in the
same way; see [the package README](../js/packages/core/README.md).
