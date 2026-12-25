"""What went wrong at the provider, read from its status and error body into a fixed
word (`app/runtime/faults.py`): the provider's words never leave it."""

from typing import Any

import pytest

from app.modules.ai.provider import CheckStatus
from app.modules.ai.tool_effort import for_tools
from app.runtime.faults import Fault, fault_of
from tests.support.openai_stub import EFFORT_WITH_TOOLS


@pytest.mark.parametrize(
    ("status", "error", "fault"),
    [
        (302, None, Fault.REDIRECT),
        (401, None, Fault.UNAUTHORIZED),
        (402, None, Fault.PAYMENT_REQUIRED),
        (403, None, Fault.FORBIDDEN),
        (404, None, Fault.NOT_FOUND),
        (404, {"message": "No endpoints found that support tool use."}, Fault.TOOLS_REFUSED),
        (400, {"message": "x", "code": "model_not_found"}, Fault.NOT_FOUND),
        (408, None, Fault.TIMEOUT),
        (429, {"message": "slow down"}, Fault.RATE_LIMITED),
        (429, {"message": "x", "code": "insufficient_quota"}, Fault.PAYMENT_REQUIRED),
        (429, {"message": "x", "type": "insufficient_quota"}, Fault.PAYMENT_REQUIRED),
        (400, {"message": EFFORT_WITH_TOOLS}, Fault.EFFORT_REFUSED),
        (400, {"message": "Unsupported value", "param": "reasoning_effort"}, Fault.EFFORT_REFUSED),
        (400, {"message": "llama3 does not support tools"}, Fault.TOOLS_REFUSED),
        (400, "m does not support tools", Fault.TOOLS_REFUSED),
        (
            400,
            {"message": '"auto" tool choice requires --enable-auto-tool-choice'},
            Fault.TOOLS_REFUSED,
        ),
        (400, {"message": "x", "code": "context_length_exceeded"}, Fault.CONTEXT_TOO_LONG),
        (
            400,
            {"message": "This model's maximum context length is 8192 tokens"},
            Fault.CONTEXT_TOO_LONG,
        ),
        (413, None, Fault.CONTEXT_TOO_LONG),
        (
            400,
            {"message": "the request exceeds the available context size", "code": 400},
            Fault.CONTEXT_TOO_LONG,
        ),
        (400, {"message": "prompt is too long: 9000 tokens"}, Fault.CONTEXT_TOO_LONG),
        (
            400,
            {
                "message": "Invalid schema for function 'support__search'",
                "param": "tools[3].function.parameters",
                "code": "invalid_function_parameters",
            },
            Fault.REQUEST_REFUSED,
        ),
        (400, {"message": "messages[2].tool_calls is invalid"}, Fault.REQUEST_REFUSED),
        (422, {"message": 7, "code": 400}, Fault.REQUEST_REFUSED),
        (500, {"message": "tools are not supported"}, Fault.PROVIDER_ERROR),
        (529, None, Fault.PROVIDER_ERROR),
    ],
)
def test_faults(status: int, error: Any, fault: Fault) -> None:
    assert fault_of(status, {"error": error}) == fault
    assert fault_of(status, error) == fault  # the SDK hands on the inner object
    assert CheckStatus(fault.value)  # the connection check knows every one


def test_a_detail_without_an_error_object_is_read_too() -> None:
    assert fault_of(400, {"detail": "tools are not supported"}) == Fault.TOOLS_REFUSED
    assert fault_of(422, {"detail": [{"msg": "tools"}]}) == Fault.REQUEST_REFUSED


def test_odd_bodies_are_judged_by_the_status() -> None:
    for body in (None, "", [], 3, {"error": []}, {"error": {"message": None}}):
        assert fault_of(400, body) == Fault.REQUEST_REFUSED


@pytest.mark.parametrize(
    "model",
    ["gpt-6-luna", "GPT-6-Luna-2026-10-01", "openai/gpt-6-luna", "gpt-6-sol", "gpt-5.6", "gpt-5.5"],
)
def test_models_that_take_tools_only_without_reasoning(model: str) -> None:
    assert for_tools(model, {"user": "x"}) == {"user": "x", "reasoning_effort": "none"}


def test_what_was_chosen_and_other_models_stay_as_they_are() -> None:
    for body in ({"reasoning_effort": "low"}, {"reasoning": {"effort": "low"}}):
        assert for_tools("gpt-6-luna", body) == body
    for model in (
        "gpt-6-astra",
        "gpt-6.1-sol",
        "gpt-5",
        "gpt-5.4",
        "qwen3:8b",
        "route-chat-de",
        "",
    ):
        assert for_tools(model, {}) == {}
