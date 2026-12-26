"""Tool call ids unique within one answer (audit AU4-2). They come from the provider;
the journal, a release and a question name a call by its step and id, so two calls of
one answer never share one: a repeated id gets a number of its own, and one longer than
is stored (some servers send such) a digest in its place, in the message the model is
shown again and in what the host records alike."""

import hashlib
from collections.abc import Sequence
from dataclasses import replace

from pydantic_ai.messages import ModelResponse, ModelResponsePart, ToolCallPart

MAX_CHARS = 200  # what a release and a question to an agent store
KEPT_CHARS = 180  # a numbered id stays within them


def distinct(message: ModelResponse) -> ModelResponse:
    """`message` with every tool call's id its own (itself when they are already)."""
    parts = [_short(part) for part in message.parts]
    given = [p.tool_call_id for p in parts if isinstance(p, ToolCallPart)]
    if len(set(given)) < len(given):
        return replace(message, parts=_numbered(parts, set(given)))
    unchanged = all(new is old for new, old in zip(parts, message.parts, strict=True))
    return message if unchanged else replace(message, parts=parts)


def _short(part: ModelResponsePart) -> ModelResponsePart:
    if not isinstance(part, ToolCallPart) or len(part.tool_call_id) <= MAX_CHARS:
        return part
    return replace(part, tool_call_id=hashlib.sha256(part.tool_call_id.encode()).hexdigest())


def _numbered(parts: Sequence[ModelResponsePart], taken: set[str]) -> list[ModelResponsePart]:
    seen: set[str] = set()
    made: list[ModelResponsePart] = []
    for part in parts:
        if isinstance(part, ToolCallPart):
            if part.tool_call_id in seen:
                number = 2
                while (fresh := f"{part.tool_call_id[:KEPT_CHARS]}-{number}") in taken:
                    number += 1
                taken.add(fresh)
                part = replace(part, tool_call_id=fresh)  # noqa: PLW2901
            seen.add(part.tool_call_id)
        made.append(part)
    return made
