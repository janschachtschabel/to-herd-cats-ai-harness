"""The Google Calendar stub (`google_calendar_stub.py`) as a process of its own for the
browser tests (plan M10 task 22): served over https for one name (`--name`, e.g.
`localhost`) under `/calendar/v3`, with one Google account per person.

The app's tokens come from the OAuth stub, another process, so this one cannot know
whose a token is. A test says whose consent comes next (`POST /_stub/expect`): the
next bearer token this process has not seen belongs to that account, and every later
request with it is answered from that account's calendars (its own
`GoogleStubState`, `subject` its primary calendar's id, which the app keeps as the
account's identity). A token nobody expected is 401. Tokens never change here as long
as the OAuth stub issues them without expiry (the spec scripts `expires_in: null`).

Control (no authentication, never part of the API's answers):
- `GET /_stub/log`: how many API requests came (also the readiness check);
- `POST /_stub/expect` `{"subject", "summary"}`: the account `subject` (made with one
  calendar, its primary, id `subject`, named `summary`, if new) takes the next unseen
  token;
- `GET /_stub/subjects`: each account and how many tokens it holds;
- `GET /_stub/events?subject=…`: every event of the account's calendars, as Google's
  JSON;
- `POST /_stub/edit` `{"subject", "summary", "set": {…}}`: the live master event (or
  single event) titled `summary` changed as another Google client would (a new ETag,
  in the next sync token's changes); 404 if there is none;
- `POST /_stub/reset`: no accounts, no tokens.
"""

import argparse
import json
import threading
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import parse_qsl

import uvicorn
from starlette.applications import Starlette
from starlette.types import ASGIApp, Receive, Scope, Send

from tests.support.google_calendar_state import GoogleStubState, Json
from tests.support.google_calendar_stub import BASE, build_app


class AccountState(GoogleStubState):
    """One person's Google account: events inserted without an organiser are hers."""

    def add(self, cal_id: str, data: Json) -> str:
        organiser = {"organizer": {"email": self.subject, "self": True}}
        return super().add(cal_id, organiser | data)


@dataclass
class Account:
    state: AccountState
    app: Starlette


@dataclass
class Accounts:
    by_subject: dict[str, Account] = field(default_factory=dict)
    tokens: dict[str, str] = field(default_factory=dict)  # bearer token -> subject
    pending: str | None = None
    requests: int = 0
    lock: threading.Lock = field(default_factory=threading.Lock)

    def expect(self, subject: str, summary: str) -> None:
        with self.lock:
            if subject not in self.by_subject:
                state = AccountState(subject=subject)
                state.calendar(subject, summary)
                self.by_subject[subject] = Account(state, build_app(state))
            self.pending = subject

    def account_for(self, token: str) -> Account | None:
        """The account the token belongs to; an unseen one is the expected account's."""
        with self.lock:
            self.requests += 1
            subject = self.tokens.get(token)
            if subject is None and token and self.pending is not None:
                subject = self.tokens[token] = self.pending
                self.pending = None
            return self.by_subject.get(subject) if subject else None

    def subjects(self) -> dict[str, int]:
        with self.lock:
            held = {s: 0 for s in self.by_subject}
            for subject in self.tokens.values():
                held[subject] += 1
            return held

    def events(self, subject: str) -> list[Json]:
        account = self.by_subject.get(subject)
        if account is None:
            return []
        with account.state.lock:
            return [dict(e) for c in account.state.calendars.values() for e in c.events.values()]

    def edit(self, subject: str, summary: str, fields: Json) -> str | None:
        account = self.by_subject.get(subject)
        if account is None:
            return None
        state = account.state
        with state.lock:
            for cal_id, calendar in state.calendars.items():
                for event_id, event in calendar.events.items():
                    live = event.get("status") != "cancelled"
                    master = "recurringEventId" not in event
                    if live and master and event.get("summary") == summary:
                        state.edit(cal_id, event_id, **fields)
                        return event_id
        return None

    def reset(self) -> None:
        with self.lock:
            self.by_subject.clear()
            self.tokens.clear()
            self.pending = None
            self.requests = 0


def _bearer(scope: Scope) -> str:
    for name, value in scope["headers"]:
        if name == b"authorization":
            return str(value.decode("latin-1")).removeprefix("Bearer ").strip()
    return ""


class Served:
    """The control routes, and every API request answered by its token's account."""

    def __init__(self, accounts: Accounts) -> None:
        self.accounts = accounts

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            return
        path: str = scope["path"]
        if path.startswith("/_stub/"):
            await self._control(path, scope, receive, send)
            return
        if not path.startswith(BASE):
            await _answer(send, 404, {"error": {"code": 404, "errors": [{"reason": "notFound"}]}})
            return
        account = self.accounts.account_for(_bearer(scope))
        if account is None:
            body = {"error": {"code": 401, "errors": [{"reason": "authError"}]}}
            await _answer(send, 401, body)
            return
        app: ASGIApp = account.app
        await app(scope, receive, send)

    async def _control(self, path: str, scope: Scope, receive: Receive, send: Send) -> None:
        accounts, method = self.accounts, scope["method"]
        query = dict(parse_qsl(scope.get("query_string", b"").decode()))
        if path == "/_stub/log" and method == "GET":
            await _answer(send, 200, {"requests": accounts.requests})
        elif path == "/_stub/subjects" and method == "GET":
            await _answer(send, 200, accounts.subjects())
        elif path == "/_stub/events" and method == "GET":
            await _answer(send, 200, {"items": accounts.events(query.get("subject", ""))})
        elif path == "/_stub/expect" and method == "POST":
            body = await _json(receive)
            accounts.expect(str(body["subject"]), str(body.get("summary", body["subject"])))
            await _answer(send, 200, {})
        elif path == "/_stub/edit" and method == "POST":
            body = await _json(receive)
            found = accounts.edit(str(body["subject"]), str(body["summary"]), dict(body["set"]))
            await _answer(send, 200 if found else 404, {"id": found})
        elif path == "/_stub/reset" and method == "POST":
            accounts.reset()
            await _answer(send, 200, {})
        else:
            await _answer(send, 404, {})


async def _json(receive: Receive) -> Any:
    chunks: list[bytes] = []
    while True:
        message = await receive()
        chunks.append(message.get("body", b""))
        if not message.get("more_body"):
            return json.loads(b"".join(chunks) or b"{}")


async def _answer(send: Send, status: int, payload: Any) -> None:
    body = json.dumps(payload).encode()
    headers = [(b"content-type", b"application/json")]
    await send({"type": "http.response.start", "status": status, "headers": headers})
    await send({"type": "http.response.body", "body": body})


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--certfile", required=True)
    parser.add_argument("--keyfile", required=True)
    parser.add_argument("--name", default="localhost", help="the host name clients use")
    args = parser.parse_args()
    uvicorn.run(
        Served(Accounts()),
        host=args.host,
        port=args.port,
        log_level="warning",
        ssl_certfile=args.certfile,
        ssl_keyfile=args.keyfile,
    )


if __name__ == "__main__":
    main()
