"""The reasoning effort a call with tools needs (pure).

Over Chat Completions some OpenAI models take tools only with `reasoning_effort: none`,
while their default is `medium`: a connection that says nothing about it, as our
standard one, had every agent refused (Jan, 25 Dec 2026;
https://developers.openai.com/api/docs/models/gpt-6-luna). So a call with tools names
it for them. What the connection sets itself is never overridden, and nothing is
stored: the rule holds for connections made before it too.
"""

import re
from typing import Any

# The model's name after a router's prefix ("openai/gpt-6-luna").
_ONLY_WITHOUT_REASONING = re.compile(r"(gpt-6-luna|gpt-6-sol|gpt-5\.[56])(-|$)", re.IGNORECASE)


def for_tools(model: str, extra_body: dict[str, Any]) -> dict[str, Any]:
    """`extra_body` for a call to `model` that carries tools."""
    if "reasoning_effort" in extra_body or "reasoning" in extra_body:
        return extra_body
    if _ONLY_WITHOUT_REASONING.match(model.rsplit("/", 1)[-1]) is None:
        return extra_body
    return {**extra_body, "reasoning_effort": "none"}
