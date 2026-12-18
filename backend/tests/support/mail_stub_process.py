"""The IMAP and SMTP stubs of the tests (`imap_stub.py`, `smtp_stub.py`) as one process
for the browser tests and the demo (plan M11 task 22): both with TLS from the first
byte for `--name` (e.g. `localhost`) with the certificate given (`--certfile`,
`--keyfile`; the app trusts it through `SSL_CERT_FILE`), IMAP on `--imap-port`, SMTP on
`--smtp-port`, one user (`USER`, `PASSWORD`: the stub's fixed test access, no secret of
anyone) for both. The inbox starts empty.

Control over plain http on `--control-port` (127.0.0.1 only, never part of the API):
- `GET /_stub/log`: how many connections came (also the readiness check), and the
  ports, user and password to connect with;
- `POST /_stub/mail`: the body is one mail as it arrives (RFC 5322 bytes), put into the
  inbox with the present moment as its INTERNALDATE; answers its UID;
- `GET /_stub/sent`: every mail the SMTP stub accepted (`sender`, `recipients`, `text`);
- `POST /_stub/reset`: an empty inbox under a new UIDVALIDITY, nothing sent.
"""

import argparse
import json
import signal
import socket
import ssl
import threading
from datetime import UTC, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from tests.support.imap_stub import ImapStub
from tests.support.imap_stub_box import Box, Mail
from tests.support.mail_line_stub import LineStub
from tests.support.smtp_stub import SmtpStub

USER = "team@stub.example"
PASSWORD = "stub-mail-password"  # noqa: S105 -- the stub's fixed test access


def _serve_at(stub: LineStub, port: int, context: ssl.SSLContext, name: str) -> None:
    """The stub on 127.0.0.1:`port` (0: any free one) with `context`, in place of its
    own port and CA."""
    stub.names = (name,)
    stub.server_context = context
    stub._listener.close()  # noqa: SLF001 -- the stub's port, chosen here instead
    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    listener.bind(("127.0.0.1", port))
    listener.listen(32)
    listener.settimeout(0.2)
    stub._listener = listener  # noqa: SLF001
    stub.port = int(listener.getsockname()[1])


class Mailhost:
    """Both stubs and what the control routes do with them."""

    def __init__(self, imap: ImapStub, smtp: SmtpStub) -> None:
        self.imap, self.smtp = imap, smtp
        self.lock = threading.Lock()
        self._users()

    def _users(self) -> None:
        for stub in (self.imap, self.smtp):
            stub.state.users[USER] = PASSWORD

    def log(self) -> dict[str, Any]:
        return {
            "connections": self.imap.state.connections + self.smtp.state.connections,
            "imap_port": self.imap.port,
            "smtp_port": self.smtp.port,
            "user": USER,
            "password": PASSWORD,
        }

    def put(self, raw: bytes) -> int:
        """The mail arrives now; INTERNALDATE holds whole seconds, so it is rounded up
        (an intake switched on earlier in the same second still takes it)."""
        now = datetime.now(UTC)
        at = now.replace(microsecond=0) + (timedelta(seconds=1) if now.microsecond else timedelta())
        with self.imap.state.lock:
            return self.imap.state.box.put(Mail(raw, at))

    def sent(self) -> list[dict[str, Any]]:
        with self.smtp.state.lock:
            kept = list(self.smtp.state.messages)
        return [
            {"sender": s, "recipients": r, "text": t.decode("utf-8", "replace")} for s, r, t in kept
        ]

    def reset(self) -> None:
        with self.imap.state.lock:
            validity = self.imap.state.box.validity + 1
        self.imap.state.reset()
        self.smtp.state.reset()
        with self.imap.state.lock:
            self.imap.state.box = Box(validity=validity)
        self._users()


def handler(host: Mailhost) -> type[BaseHTTPRequestHandler]:
    class Control(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def _answer(self, status: int, payload: Any) -> None:
            body = json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:  # noqa: N802
            if self.path == "/_stub/log":
                self._answer(200, host.log())
            elif self.path == "/_stub/sent":
                self._answer(200, {"items": host.sent()})
            else:
                self._answer(404, {})

        def do_POST(self) -> None:  # noqa: N802
            size = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(size)
            if self.path == "/_stub/mail" and body:
                self._answer(200, {"uid": host.put(body)})
            elif self.path == "/_stub/reset":
                host.reset()
                self._answer(200, {})
            else:
                self._answer(404, {})

    return Control


def start(
    imap_port: int, smtp_port: int, certfile: str, keyfile: str, name: str = "localhost"
) -> Mailhost:
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(certfile, keyfile)
    imap, smtp = ImapStub("tls"), SmtpStub("tls")
    _serve_at(imap, imap_port, context, name)
    _serve_at(smtp, smtp_port, context, name)
    imap.start()
    smtp.start()
    return Mailhost(imap, smtp)


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("--imap-port", type=int, required=True)
    parser.add_argument("--smtp-port", type=int, required=True)
    parser.add_argument("--control-port", type=int, required=True)
    parser.add_argument("--certfile", required=True)
    parser.add_argument("--keyfile", required=True)
    parser.add_argument("--name", default="localhost", help="the host name clients use")
    args = parser.parse_args()
    host = start(args.imap_port, args.smtp_port, args.certfile, args.keyfile, args.name)
    control = ThreadingHTTPServer(("127.0.0.1", args.control_port), handler(host))
    done = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: done.set())
    signal.signal(signal.SIGINT, lambda *_: done.set())
    threading.Thread(target=control.serve_forever, daemon=True).start()
    done.wait()
    control.shutdown()
    host.imap.stop()
    host.smtp.stop()


if __name__ == "__main__":
    main()
