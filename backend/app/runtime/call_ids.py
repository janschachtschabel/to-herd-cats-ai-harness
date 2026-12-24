"""Tool call ids unique within one answer (audit AU4-2). They come from the provider;
the journal, a release and a question name a call by its step and id, so two calls of
one answer never share one: a repeated id gets a number of its own, in the message the
model is shown again and in what the host records alike."""

from collections.abc import Sequence
from dataclasses import replace

from pydantic_ai.messages import ModelResponse, ModelResponsePart, ToolCallPart

KEPT_CHARS = 180  # a numbered id stays within a stored id's 200 characters


def distinct(message: ModelResponse) -> ModelResponse:
    """`message` with every tool call's id its own (itself when they are already)."""
    given = [p.tool_call_id for p in message.parts if isinstance(p, ToolCallPart)]
    if len(set(given)) == len(given):
        return message
    return replace(message, parts=_numbered(message.parts, set(given)))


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
