"""The CalDAV stub (`caldav_stub`) as a process of its own for the browser tests (plan
M10 task 17): served over https for one name (`--name`, e.g. `localhost`), every request
answered as if it had been sent to `dav.test`, the host the stub's rules are written
for. Its calendar „Arbeit“ holds one event, „Planung“, tomorrow at 09:00 UTC.

Control (no authentication, never part of the CalDAV answers):
- `GET /_stub/log`: how many CalDAV requests came (also the readiness check);
- `POST /_stub/retitle` with `{"title": "…"}`: the event as another client of the
  server changes it (a new ETag), so a change made here meanwhile loses against it.
"""

import argparse
import json
from datetime import UTC, datetime, timedelta
from typing import Any

import uvicorn
from starlette.types import ASGIApp, Receive, Scope, Send

from tests.support.caldav_stub import CalDavState, build_app

SEGMENT = "planung.ics"
UID = "planung-e2e@dav.test"


def event_body(title: str, start: datetime) -> bytes:
    stamp = start.strftime("%Y%m%dT%H%M%SZ")
    end = (start + timedelta(hours=1)).strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//herd e2e//caldav stub//DE",
        "BEGIN:VEVENT",
        f"UID:{UID}",
        f"DTSTAMP:{stamp}",
        f"DTSTART:{stamp}",
        f"DTEND:{end}",
        f"SUMMARY:{title}",
        "END:VEVENT",
        "END:VCALENDAR",
        "",
    ]
    return "\r\n".join(lines).encode()


class Served:
    """The stub's app behind the control routes, every other request's Host made
    `dav.test` (with the port it was sent to)."""

    def __init__(self, state: CalDavState, start: datetime) -> None:
        self.state = state
        self.start = start
        self.app: ASGIApp = build_app(state)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        path: str = scope["path"]
        if path == "/_stub/log":
            await self._answer(send, {"requests": len(self.state.requests())})
            return
        if path == "/_stub/retitle" and scope["method"] == "POST":
            body = await self._body(receive)
            title = str(json.loads(body or b"{}").get("title", "Geändert"))
            etag = self.state.put(SEGMENT, event_body(title, self.start))
            await self._answer(send, {"etag": etag})
            return
        host = f"dav.test:{self.state.port}".encode()
        headers = [(k, host if k == b"host" else v) for k, v in scope["headers"]]
        await self.app({**scope, "headers": headers}, receive, send)

    @staticmethod
    async def _body(receive: Receive) -> bytes:
        chunks: list[bytes] = []
        while True:
            message = await receive()
            chunks.append(message.get("body", b""))
            if not message.get("more_body"):
                return b"".join(chunks)

    @staticmethod
    async def _answer(send: Send, payload: dict[str, Any]) -> None:
        body = json.dumps(payload).encode()
        headers = [(b"content-type", b"application/json")]
        await send({"type": "http.response.start", "status": 200, "headers": headers})
        await send({"type": "http.response.body", "body": body})


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--certfile", required=True)
    parser.add_argument("--keyfile", required=True)
    parser.add_argument("--name", default="localhost", help="the host name clients use")
    args = parser.parse_args()
    state = CalDavState(port=args.port)
    state.reset()
    tomorrow = datetime.now(UTC).replace(hour=9, minute=0, second=0, microsecond=0)
    start = tomorrow + timedelta(days=1)
    state.put(SEGMENT, event_body("Planung", start))
    uvicorn.run(
        Served(state, start),
        host=args.host,
        port=args.port,
        log_level="warning",
        ssl_certfile=args.certfile,
        ssl_keyfile=args.keyfile,
    )


if __name__ == "__main__":
    main()
