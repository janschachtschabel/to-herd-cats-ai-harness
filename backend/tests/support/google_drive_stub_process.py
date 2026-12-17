"""The Google Drive stub (`google_drive_stub.py`) as a process of its own for the browser
tests and the demo (plan M11 task 22): served over https for one name (`--name`, e.g.
`localhost`) under `/drive/v3`. Any bearer token opens every file (the tokens come from
the OAuth stub, another process), and every token reaches the one Google account
`permission-1`.

It starts with the files `SEEDED` names: in the root (`root`, Google's alias) the
folder „Projekt Kranich“ holding the Google document „Angebot Kranich“ (exported as
Markdown), the text file „Notizen Kranich.txt“ and the subfolder „Entwürfe“, and beside
it the spreadsheet „Budget 2027“.

Control (no authentication, never part of the API's answers):
- `GET /_stub/log`: how many API requests came (also the readiness check);
- `GET /_stub/requests`: each API request's method, path and query (never a header);
- `POST /_stub/files` `{"id", "name", "mime", "parents", "content", "exports"}`: a file
  added or replaced (`content` text, `exports` a map of type to text);
- `POST /_stub/reset`: the seeded files again, the log emptied.
"""

import argparse
import json
from typing import Any

import uvicorn
from starlette.types import Receive, Scope, Send

from tests.support.google_drive_state import BASE, FOLDER, DriveStubState
from tests.support.google_drive_stub import build_app

DOC = "application/vnd.google-apps.document"
SHEET = "application/vnd.google-apps.spreadsheet"
FOLDER_ID = "fold-kranich"
OFFER = "# Angebot Kranich\n\nLeistungen, Termine und Preise für das Projekt Kranich.\n"
NOTES = "Notizen zum Projekt Kranich: Kick-off am Mittwoch, Raum Elbe.\n"
SEEDED: list[dict[str, Any]] = [
    {"id": "root", "name": "Meine Ablage", "mime": FOLDER},  # Google's alias of the root
    {"id": FOLDER_ID, "name": "Projekt Kranich", "mime": FOLDER, "parents": ["root"]},
    {
        "id": "doc-angebot",
        "name": "Angebot Kranich",
        "mime": DOC,
        "parents": [FOLDER_ID],
        "exports": {"text/markdown": OFFER},
    },
    {
        "id": "file-notizen",
        "name": "Notizen Kranich.txt",
        "parents": [FOLDER_ID],
        "content": NOTES,
    },
    {"id": "fold-entwuerfe", "name": "Entwürfe", "mime": FOLDER, "parents": [FOLDER_ID]},
    {
        "id": "sheet-budget",
        "name": "Budget 2027",
        "mime": SHEET,
        "parents": ["root"],
        "exports": {"text/csv": "Posten,Betrag\nReise,1200\n"},
    },
]


def add(state: DriveStubState, body: dict[str, Any]) -> None:
    exports = {str(k): str(v).encode() for k, v in dict(body.get("exports") or {}).items()}
    state.add(
        str(body["id"]),
        str(body["name"]),
        mime=str(body.get("mime") or "text/plain"),
        parents=[str(p) for p in body.get("parents") or []],
        content=str(body.get("content") or "").encode(),
        exports=exports,
    )


def seeded() -> DriveStubState:
    state = DriveStubState()
    for body in SEEDED:
        add(state, body)
    return state


class Served:
    """The control routes, and every API request answered by the Drive stub."""

    def __init__(self) -> None:
        self.state = seeded()
        self.app = build_app(self.state)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            return
        path: str = scope["path"]
        if not path.startswith("/_stub/"):
            await self.app(scope, receive, send)
            return
        state, method = self.state, scope["method"]
        if path == "/_stub/log" and method == "GET":
            with state.lock:
                await _answer(send, 200, {"requests": len(state.requests())})
        elif path == "/_stub/requests" and method == "GET":
            with state.lock:
                logged = [
                    {"method": r.method, "path": r.path, "query": r.query} for r in state.requests()
                ]
            await _answer(send, 200, {"items": logged})
        elif path == "/_stub/files" and method == "POST":
            body = await _json(receive)
            with state.lock:
                add(state, body)
            await _answer(send, 200, {"id": body["id"]})
        elif path == "/_stub/reset" and method == "POST":
            fresh = seeded()
            with state.lock:
                state.files = fresh.files
                state.log.clear()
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
        Served(),
        host=args.host,
        port=args.port,
        log_level="warning",
        ssl_certfile=args.certfile,
        ssl_keyfile=args.keyfile,
    )


if __name__ == "__main__":
    main()


__all__ = ["BASE", "SEEDED", "Served", "main"]
