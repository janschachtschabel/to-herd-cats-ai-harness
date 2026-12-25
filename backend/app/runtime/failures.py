"""A failed model call as a run's stop: the reason and, where we know it, the fault as
a fixed word (`faults.py`), else the error's class. The exception's text and its body
hold the provider's words (maybe the key, maybe the prompt): the log line names the
status, the class and the fault only."""

import logging
from collections.abc import Iterator
from typing import Literal

import httpx2
from openai import APIStatusError
from pydantic_ai.exceptions import (
    ModelAPIError,
    ModelConnectionError,
    ModelHTTPError,
    ModelTimeoutError,
    UnexpectedModelBehavior,
)

from app.core.egress import EgressBlocked
from app.core.egress_x2 import ResponseTooLarge
from app.runtime.faults import Fault, fault_of

logger = logging.getLogger(__name__)

REFUSED_STATUSES = frozenset({401, 402, 403, 429})


def stop_of(failure: Exception) -> tuple[Literal["provider_refused", "error"], str]:
    """(stop reason, detail) of a model call that raised `failure`; logged."""
    status = _status(failure)
    fault = _fault(failure, status)
    logger.warning(
        "run.model_call_failed",
        extra={
            "status": status,
            "error": type(failure).__name__,
            "fault": fault.value if fault else None,
        },
    )
    detail = fault.value if fault is not None else type(failure).__name__
    return ("provider_refused" if status in REFUSED_STATUSES else "error"), detail


def _status(failure: Exception) -> int | None:
    if isinstance(failure, ModelHTTPError):
        return failure.status_code
    causes = (e.status_code for e in _chain(failure) if isinstance(e, APIStatusError))
    return next(causes, None)


def _fault(failure: Exception, status: int | None) -> Fault | None:
    if status is not None:
        return fault_of(status, failure.body if isinstance(failure, ModelHTTPError) else None)
    chain = list(_chain(failure))
    if any(isinstance(e, EgressBlocked) for e in chain):
        return Fault.BLOCKED
    if any(isinstance(e, ResponseTooLarge) for e in chain):
        return Fault.INVALID_RESPONSE
    if isinstance(failure, ModelTimeoutError):
        return Fault.TIMEOUT
    if isinstance(failure, ModelConnectionError | httpx2.TransportError):
        return Fault.UNREACHABLE
    if isinstance(failure, UnexpectedModelBehavior | ModelAPIError):  # maybe no JSON
        return Fault.INVALID_RESPONSE
    return None


def _chain(failure: BaseException) -> Iterator[BaseException]:
    seen: BaseException | None = failure
    for _ in range(20):  # a chain is short; never a circle
        if seen is None:
            return
        yield seen
        seen = seen.__cause__ or seen.__context__
