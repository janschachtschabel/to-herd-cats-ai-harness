"""A local https server standing in for the Gmail API v1 in tests (plan M11 tasks 10
and 11: never the real network), for `gmail.test` under `/gmail/v1` (fixtures in
`tests/factories_mailboxes_gmail.py` and `tests/factories_gmail.py`).

Every request is logged first (`Logged`: method, path, query, bearer token), then
judged: `fail` (every request) and a scripted answer (`GmailState.script`: status,
Google's reason, `Retry-After`, how often) come before anything else, then the token
(none or one in `refused` is 401). Routes: `users.getProfile` (the address, or the
token's own in `by_token`, and the history id), `labels.get` (INBOX only),
`messages.list` (`labelIds` all held, `q` read by `query_matches`: quoted phrases with
`\\` escapes and `after:<epoch seconds>`, anything else 400; newest first, pages of
`maxResults` with opaque tokens, an unknown token 400), `messages.get` (`format`
`minimal`, `metadata` with `metadataHeaders`, `raw`; waits `head_delay` and counts the
requests in flight), `history.list` (`messageAdded` records after `startHistoryId`,
404 below `history_floor`, `labelId`, pages) and `messages.send` (JSON `raw` and
`threadId`, kept in `sent`)."""

import asyncio
import base64
import binascii
import json
import re
import socket
import tempfile
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import uvicorn
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Route

from tests.support.gmail_stub_state import (
    ADDRESS,
    BASE,
    NAMES,
    GmailState,
    Logged,
    Message,
    described,
    key_of,
    ordered,
)
from tests.support.openai_stub import self_signed

__all__ = ["ADDRESS", "BASE", "NAMES", "GmailState", "GmailStub", "Logged"]

_TERM = re.compile(r'\s*(?:"((?:[^"\\]|\\.)*)"|after:([0-9]{1,12}))(?=\s|$)')


def _error(status: int, reason: str | None = None, retry_after: str | None = None) -> Response:
    body = {"error": {"code": status, "errors": [{"reason": reason}] if reason else []}}
    headers = {"Retry-After": retry_after} if retry_after else None
    return JSONResponse(body, status_code=status, headers=headers)


def parse_query(q: str) -> tuple[list[str], int | None] | None:
    """The phrases and the `after:` bound of `q`, or None when it holds anything else."""
    phrases: list[str] = []
    after: int | None = None
    at = 0
    while at < len(q.rstrip()):
        found = _TERM.match(q, at)
        if found is None:
            return None
        if found.group(1) is not None:
            phrases.append(re.sub(r"\\(.)", r"\1", found.group(1)))
        else:
            after = int(found.group(2))
        at = found.end()
    return phrases, after


def query_matches(message: Message, phrases: list[str], after: int | None) -> bool:
    if after is not None and message.internal.timestamp() <= after:
        return False
    text = message.raw.decode("utf-8", "replace").casefold()
    return all(phrase.casefold() in text for phrase in phrases)


def build_app(state: GmailState) -> Starlette:
    def admitted(request: Request) -> Response | None:
        token = request.headers.get("authorization", "").removeprefix("Bearer ")
        query = list(request.query_params.multi_items())
        state.log.append(Logged(request.method, request.url.path, query, token))
        if state.fail is not None:
            return _error(state.fail)
        scripted = state.scripted_for(request.url.path)
        if scripted is not None:
            return _error(scripted.status, scripted.reason, scripted.retry_after)
        if token in state.refused or not token:
            return _error(401)
        return None

    async def profile(request: Request) -> Response:
        if (refused := admitted(request)) is not None:
            return refused
        token = request.headers["authorization"].removeprefix("Bearer ")
        address = state.by_token.get(token, state.address)
        return JSONResponse(
            {"emailAddress": address, "messagesTotal": 3, "historyId": str(state.history_id)}
        )

    async def label(request: Request) -> Response:
        if (refused := admitted(request)) is not None:
            return refused
        if request.path_params["label"] != "INBOX":
            return _error(404)
        return JSONResponse({"id": "INBOX", "name": "INBOX", "type": "system"})

    async def listing(request: Request) -> Response:
        if (refused := admitted(request)) is not None:
            return refused
        params = request.query_params
        parsed = parse_query(params.get("q", ""))
        if parsed is None:
            return _error(400, "invalidArgument")
        labels = set(params.getlist("labelIds"))
        found = [
            m
            for m in ordered(list(state.messages.values()))
            if labels <= m.labels and query_matches(m, *parsed)
        ]
        token = params.get("pageToken")
        if token is not None:
            if token not in state.tokens:
                return _error(400, "invalidArgument")
            after = state.tokens[token]
            found = [m for m in found if key_of(m) < after]
        size = int(params.get("maxResults", "100"))
        page, rest = found[:size], found[size:]
        out: dict[str, Any] = {"resultSizeEstimate": len(found)}
        if page:
            out["messages"] = [{"id": m.id, "threadId": m.thread_id} for m in page]
        if rest:
            out["nextPageToken"] = state.page_token(key_of(page[-1]))
        return JSONResponse(out)

    async def message(request: Request) -> Response:
        if (refused := admitted(request)) is not None:
            return refused
        state.in_flight += 1
        state.most_in_flight = max(state.most_in_flight, state.in_flight)
        try:
            if state.head_delay:
                await asyncio.sleep(state.head_delay)
        finally:
            state.in_flight -= 1
        found = state.messages.get(request.path_params["id"])
        if found is None or found.id in state.gone:
            return _error(404, "notFound")
        form = request.query_params.get("format", "full")
        wanted = request.query_params.getlist("metadataHeaders")
        return JSONResponse(described(state, found, form, wanted))

    async def history(request: Request) -> Response:
        if (refused := admitted(request)) is not None:
            return refused
        params = request.query_params
        start = int(params["startHistoryId"])
        if start < state.history_floor:
            return _error(404, "notFound")
        wanted = params.get("labelId")
        records = [(record, message_id) for record, message_id in state.history if record > start]
        token = params.get("pageToken")
        if token is not None:
            records = [r for r in records if r[0] > int(token)]
        size = int(params.get("maxResults", "100"))
        # As Gmail is reported to: page first, then filter by label (review R10-3), so
        # a page may hold no record and still name a next one.
        paged, rest = records[:size], records[size:]
        page = [
            (record, message_id)
            for record, message_id in paged
            if message_id in state.messages
            and (wanted is None or wanted in state.messages[message_id].labels)
        ]
        out: dict[str, Any] = {"historyId": str(state.history_id)}
        if page:
            out["history"] = [
                {
                    "id": str(record),
                    "messages": [{"id": mid, "threadId": state.messages[mid].thread_id}],
                    "messagesAdded": [
                        {
                            "message": {
                                "id": mid,
                                "threadId": state.messages[mid].thread_id,
                                "labelIds": sorted(state.messages[mid].labels),
                            }
                        }
                    ],
                }
                for record, mid in page
            ]
        if rest:
            out["nextPageToken"] = str(paged[-1][0])
        return JSONResponse(out)

    async def send(request: Request) -> Response:
        if (refused := admitted(request)) is not None:
            return refused
        try:
            body = json.loads(await request.body())
            raw = base64.urlsafe_b64decode(body["raw"])
        except (ValueError, KeyError, TypeError, binascii.Error):
            return _error(400, "invalidArgument")
        thread = body.get("threadId")
        state.sent.append({"raw": raw, "threadId": thread})
        made = state.put(raw, arrived=datetime.now(UTC), seen=True, labels=("SENT",), thread=thread)
        return JSONResponse({"id": made, "threadId": thread or made, "labelIds": ["SENT"]})

    return Starlette(
        routes=[
            Route(f"{BASE}/users/me/profile", profile),
            Route(f"{BASE}/users/me/labels/{{label}}", label),
            Route(f"{BASE}/users/me/messages", listing),
            Route(f"{BASE}/users/me/messages/send", send, methods=["POST"]),
            Route(f"{BASE}/users/me/messages/{{id}}", message),
            Route(f"{BASE}/users/me/history", history),
        ]
    )


class GmailStub:
    """The stub on 127.0.0.1 in a thread of its own, serving https for `NAMES`."""

    def __init__(self) -> None:
        self.state = GmailState()
        self._dir = tempfile.TemporaryDirectory()
        self.cert_path, key_path = self_signed(Path(self._dir.name), NAMES)
        self._socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._socket.bind(("127.0.0.1", 0))
        self.port: int = self._socket.getsockname()[1]
        config = uvicorn.Config(
            build_app(self.state),
            log_config=None,
            log_level=None,
            access_log=False,
            ssl_certfile=str(self.cert_path),
            ssl_keyfile=str(key_path),
            timeout_graceful_shutdown=1,
        )
        self._server = uvicorn.Server(config)
        self._thread = threading.Thread(
            target=self._server.run, kwargs={"sockets": [self._socket]}, daemon=True
        )

    @property
    def origin(self) -> str:
        return f"https://gmail.test:{self.port}"

    @property
    def base(self) -> str:
        return f"{self.origin}{BASE}"

    def start(self) -> "GmailStub":
        self._thread.start()
        for _ in range(500):
            if self._server.started:
                return self
            threading.Event().wait(0.01)
        raise RuntimeError("stub did not start")

    def stop(self) -> None:
        self._server.should_exit = True
        self._thread.join(timeout=5)
        self._socket.close()
        self._dir.cleanup()
