"""Talking to a provider in the OpenAI protocol, for the connection check and the
model listing (the agent loop of M5 task 6 has its own client under `app/runtime`).

Every call goes through the egress guard with the rules of the connection's kind. The
key is resolved only here, right before the call, and travels only in the
`Authorization` header. What goes wrong becomes a `CheckStatus`: never the provider's
words (an error body may echo the key), never an exception text, and the HTTP
client's exceptions are dropped (`from None`), since they hold the request and its
headers.
"""

import json
import logging
import time
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

import httpx

from app.core import egress, secrets
from app.core.config import get_settings
from app.core.egress import EgressBlocked, EgressRules
from app.modules.ai.models import ConnectionKind, ParamFamily, Purpose
from app.modules.ai.tool_effort import for_tools
from app.runtime.faults import Fault, fault_of

logger = logging.getLogger(__name__)

MAX_RESPONSE_BYTES = 2 * 1024 * 1024
MAX_ERROR_BYTES = 64 * 1024
CHECK_PROMPT = "ping"
CHECK_MAX_TOKENS = 16


# How agents ask: with a tool, and the model decides (`runtime/loop.py`).
CHECK_TOOL = "connection_check"
CHECK_TOOL_PROMPT = f"Call the tool {CHECK_TOOL} once. Do not answer in words."
CHECK_TOOL_MAX_TOKENS = 512  # a model that thinks first needs room to get to the call


class CheckStatus(StrEnum):
    """`ok`, or why not: the faults of a model call by the same words (`runtime/
    faults.py`), and what only a check can say."""

    OK = "ok"
    UNAUTHORIZED = Fault.UNAUTHORIZED.value
    PAYMENT_REQUIRED = Fault.PAYMENT_REQUIRED.value
    FORBIDDEN = Fault.FORBIDDEN.value
    NOT_FOUND = Fault.NOT_FOUND.value
    RATE_LIMITED = Fault.RATE_LIMITED.value
    TOOLS_REFUSED = Fault.TOOLS_REFUSED.value
    EFFORT_REFUSED = Fault.EFFORT_REFUSED.value
    CONTEXT_TOO_LONG = Fault.CONTEXT_TOO_LONG.value
    REQUEST_REFUSED = Fault.REQUEST_REFUSED.value
    PROVIDER_ERROR = Fault.PROVIDER_ERROR.value
    REDIRECT = Fault.REDIRECT.value  # 3xx: not followed
    TIMEOUT = Fault.TIMEOUT.value
    UNREACHABLE = Fault.UNREACHABLE.value
    BLOCKED = Fault.BLOCKED.value  # the egress guard refused the address
    INVALID_RESPONSE = Fault.INVALID_RESPONSE.value
    SECRET_UNAVAILABLE = Fault.SECRET_UNAVAILABLE.value
    NO_TOOL_CALL = "no_tool_call"  # it answered, without the tool it was asked to call
    NO_MODEL = "no_model"


class ProviderFailure(Exception):  # noqa: N818
    def __init__(self, status: CheckStatus) -> None:
        self.status = status
        super().__init__(f"provider call failed: {status}")


@dataclass(frozen=True, slots=True)
class Target:
    """What a call needs of a connection, copied out of the row (no session held)."""

    kind: ConnectionKind
    base_url: str
    secret_ref: str | None
    param_family: ParamFamily
    extra_body: dict[str, Any]
    purpose: Purpose
    supports_tools: bool = True


def rules_for(kind: ConnectionKind) -> EgressRules:
    local = kind == ConnectionKind.LOCAL
    return EgressRules(allow_private=local, allow_http=local)


def egress_proxy() -> str | None:
    """The operator's proxy for provider calls, if one is set (`HERD_AI_EGRESS_PROXY`)."""
    proxy = get_settings().ai_egress_proxy
    return proxy.get_secret_value() if proxy is not None else None


def streams(kind: ConnectionKind) -> bool:
    """Whether calls may stream; the b-api cuts streams anyway (spec 6.3, 7.1)."""
    return kind != ConnectionKind.B_API


@dataclass(frozen=True, slots=True)
class Checked:
    status: CheckStatus
    tools: bool = False  # the model called the tool it was given


async def check(target: Target, model: str, seconds: float) -> Checked:
    """A small call as the connection is used: an embedding for embedding-only ones, a
    chat completion with a tool to call for agents' models, one in words alone where the
    connection says its models know no tools. A request refused for a reason we cannot
    read is sent once more without the tool: if that works, it was the tool."""
    try:
        if target.purpose == Purpose.EMBEDDING:
            body = {**target.extra_body, "model": model, "input": CHECK_PROMPT}
            answer = await _call(target, "POST", "/embeddings", body, seconds)
            ok = isinstance(answer, dict) and isinstance(answer.get("data"), list)
            return Checked(CheckStatus.OK if ok else CheckStatus.INVALID_RESPONSE)
        if not target.supports_tools:
            return Checked(await _chat(target, chat_body(target, model), seconds))
        try:
            status = await _chat(target, tool_body(target, model), seconds, tool=True)
        except ProviderFailure as failure:
            if failure.status != CheckStatus.REQUEST_REFUSED:
                raise
            status = await _chat(target, chat_body(target, model), seconds)
            return Checked(CheckStatus.TOOLS_REFUSED if status == CheckStatus.OK else status)
        return Checked(status, tools=status == CheckStatus.OK)
    except ProviderFailure as failure:
        return Checked(failure.status)


async def _chat(
    target: Target, body: dict[str, Any], seconds: float, *, tool: bool = False
) -> CheckStatus:
    answer = await _call(target, "POST", "/chat/completions", body, seconds)
    choices = answer.get("choices") if isinstance(answer, dict) else None
    if not isinstance(choices, list):
        return CheckStatus.INVALID_RESPONSE
    if tool and not any(_called(choice) for choice in choices):
        return CheckStatus.NO_TOOL_CALL
    return CheckStatus.OK


def _called(choice: object) -> bool:
    message = choice.get("message") if isinstance(choice, dict) else None
    return isinstance(message, dict) and bool(message.get("tool_calls"))


def chat_body(target: Target, model: str) -> dict[str, Any]:
    """The check's request: `extra_body`, then what the call itself must set. The
    model field carries a route name for the b-api; nothing streams."""
    return {
        **target.extra_body,
        "model": model,
        "messages": [{"role": "user", "content": CHECK_PROMPT}],
        target.param_family.value: CHECK_MAX_TOKENS,
        "stream": False,
    }


def tool_body(target: Target, model: str) -> dict[str, Any]:
    """The same with one tool, shaped as an agent's request is."""
    return {
        **for_tools(model, chat_body(target, model)),
        "messages": [{"role": "user", "content": CHECK_TOOL_PROMPT}],
        target.param_family.value: CHECK_TOOL_MAX_TOKENS,
        "tool_choice": "auto",
        "tools": [
            {
                "type": "function",
                "function": {
                    "name": CHECK_TOOL,
                    "description": "Confirms that tools can be called.",
                    "parameters": {"type": "object", "properties": {}},
                },
            }
        ],
    }


async def list_models(target: Target, seconds: float) -> list[str]:
    """The ids `GET /models` names, as given; `ProviderFailure` otherwise."""
    answer = await _call(target, "GET", "/models", None, seconds)
    data = answer.get("data") if isinstance(answer, dict) else None
    if not isinstance(data, list):
        raise ProviderFailure(CheckStatus.INVALID_RESPONSE)
    ids = [item.get("id") for item in data if isinstance(item, dict)]
    return [i for i in ids if isinstance(i, str) and i.strip()]


async def _call(
    target: Target, method: str, path: str, body: dict[str, Any] | None, seconds: float
) -> Any:
    headers = {"Accept": "application/json"}
    if target.secret_ref is not None:
        try:
            key = secrets.resolve(target.secret_ref)
        except secrets.SecretUnavailable:
            raise ProviderFailure(CheckStatus.SECRET_UNAVAILABLE) from None
        headers["Authorization"] = f"Bearer {key.get_secret_value()}"
    started = time.monotonic()
    status = CheckStatus.OK
    try:
        return await _send(target, method, path, body, headers, seconds)
    except ProviderFailure as failure:
        status = failure.status
        raise
    finally:
        logger.info(
            "ai.provider_call",
            extra={
                "path": path,
                "status": status.value,
                "duration_ms": round((time.monotonic() - started) * 1000),
            },
        )


async def _send(
    target: Target,
    method: str,
    path: str,
    body: dict[str, Any] | None,
    headers: dict[str, str],
    seconds: float,
) -> Any:
    failure: CheckStatus
    try:
        async with egress.client(
            rules_for(target.kind), timeout=seconds, proxy=egress_proxy()
        ) as http:
            request = http.build_request(method, target.base_url + path, json=body, headers=headers)
            response = await http.send(request, stream=True)
            try:
                if not response.is_success:
                    fault = fault_of(response.status_code, await _error_body(response))
                    raise ProviderFailure(CheckStatus(fault.value))
                raw = await _read_limited(response)
            finally:
                await response.aclose()
        return json.loads(raw)
    except ProviderFailure:
        raise
    except EgressBlocked:
        failure = CheckStatus.BLOCKED
    except httpx.TimeoutException:
        failure = CheckStatus.TIMEOUT
    except (httpx.HTTPError, OSError):
        failure = CheckStatus.UNREACHABLE
    except ValueError:  # not JSON, not UTF-8, too large
        failure = CheckStatus.INVALID_RESPONSE
    raise ProviderFailure(failure) from None


async def _error_body(response: httpx.Response) -> object:
    """An error's body, only for `fault_of` to choose a word by; None if unreadable."""
    try:
        text = (await _read_limited(response, MAX_ERROR_BYTES)).decode("utf-8", "replace")
    except (ValueError, httpx.HTTPError):
        return None
    try:
        return json.loads(text)
    except (ValueError, RecursionError):
        return text


async def _read_limited(response: httpx.Response, limit: int = MAX_RESPONSE_BYTES) -> bytes:
    chunks: list[bytes] = []
    size = 0
    async for chunk in response.aiter_bytes():
        size += len(chunk)
        if size > limit:
            raise ValueError("response too large")
        chunks.append(chunk)
    return b"".join(chunks)
