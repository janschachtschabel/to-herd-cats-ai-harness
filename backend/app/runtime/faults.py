"""What went wrong with a model call, as a fixed word (pure; no library, no I/O).

A provider's error body is read only to choose the word: it may echo the key or the
prompt, so none of its text leaves `fault_of`, neither in an answer nor in a log. The
words are shared by a run's stop (`failures.py`, the notice's `stop_detail`) and the
connection check (`modules/ai/provider.py`), so both name the same cause alike.
"""

from enum import StrEnum
from typing import Any


class Fault(StrEnum):
    UNAUTHORIZED = "unauthorized"  # the key
    PAYMENT_REQUIRED = "payment_required"  # credit or quota used up
    FORBIDDEN = "forbidden"
    NOT_FOUND = "not_found"  # the model, or the address
    RATE_LIMITED = "rate_limited"
    TOOLS_REFUSED = "tools_refused"  # the model takes no tools
    EFFORT_REFUSED = "effort_refused"  # not with this reasoning effort
    CONTEXT_TOO_LONG = "context_too_long"
    REQUEST_REFUSED = "request_refused"  # any other 4xx
    PROVIDER_ERROR = "provider_error"  # 5xx
    REDIRECT = "redirect"
    TIMEOUT = "timeout"
    UNREACHABLE = "unreachable"
    BLOCKED = "blocked"  # our egress guard refused the address
    INVALID_RESPONSE = "invalid_response"
    SECRET_UNAVAILABLE = "secret_unavailable"  # noqa: S105 (a state, not a secret)
    EMPTY_ANSWER = "empty_answer"
    BAD_TOOL_CALLS = "bad_tool_calls"


_BY_STATUS = {
    401: Fault.UNAUTHORIZED,
    402: Fault.PAYMENT_REQUIRED,
    403: Fault.FORBIDDEN,
    404: Fault.NOT_FOUND,
    408: Fault.TIMEOUT,
    413: Fault.CONTEXT_TOO_LONG,
    429: Fault.RATE_LIMITED,
}
_JUDGED_BY_WORDS = frozenset({400, 404, 422})
_TOO_LONG = (
    "context_length_exceeded",
    "context length",
    "context window",
    "context size",
    "maximum context",
    "prompt is too long",
)
_BAD_SCHEMA = "invalid_function_parameters"  # one tool's schema, not tools as such
_NO = ("support", "requires", "not enabled", "not available")


def fault_of(status: int, body: object) -> Fault:
    """The fault of an answer with an error status; `body` as decoded, or the inner
    error object alone (what the OpenAI SDK hands on), or None."""
    if status < 400:
        return Fault.REDIRECT
    if status >= 500:
        return Fault.PROVIDER_ERROR
    words = _words(body)
    if status == 429 and "insufficient_quota" in words:
        return Fault.PAYMENT_REQUIRED
    if status in _JUDGED_BY_WORDS:
        if "reasoning_effort" in words or "reasoning effort" in words:
            return Fault.EFFORT_REFUSED
        if any(w in words for w in _TOO_LONG):
            return Fault.CONTEXT_TOO_LONG
        if "tool" in words and _BAD_SCHEMA not in words and any(w in words for w in _NO):
            return Fault.TOOLS_REFUSED
        if "model_not_found" in words:
            return Fault.NOT_FOUND
    return _BY_STATUS.get(status, Fault.REQUEST_REFUSED)


def _words(body: object) -> str:
    error: Any = body
    if isinstance(error, dict):
        error = error.get("error", error.get("detail", error))
    if isinstance(error, dict):
        named = [error.get(name) for name in ("code", "type", "param", "message")]
        return "\n".join(v for v in named if isinstance(v, str)).lower()
    return error.lower() if isinstance(error, str) else ""
