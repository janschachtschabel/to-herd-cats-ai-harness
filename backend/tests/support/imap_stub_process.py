"""The IMAP stub of the tests as a process of its own, for the mail measurement (plan
M11 Task 23): TLS from the first byte for `localhost` with a certificate that is its own
CA, one user, an inbox made up at start, and a set delay before each connection's
greeting (one provider call opens one connection, so the delay is what each call waits
for the server). `--mode silent` accepts and never answers (a hanging server).

    python -m tests.support.imap_stub_process --user U --password P [--delay-ms 200]
        [--mails 60] [--mail-bytes 8192] [--text-bytes N] [--attachment-bytes N]
        [--mode silent]

It prints one JSON line (`port`, `ca`: the certificate to trust) once it listens, then
serves until SIGTERM. Every mail's INTERNALDATE is the moment it started. The log the
stub keeps of what it read is emptied now and then (a long run would hold it all)."""

import argparse
import base64
import json
import signal
import sys
import threading
import time
from datetime import UTC, datetime
from email.utils import format_datetime

from tests.support.imap_stub import ImapStub
from tests.support.imap_stub_box import Mail
from tests.support.mail_line_stub import Wire

KEEP_LINES = 10_000


class ProcessStub(ImapStub):
    names = ("localhost",)

    def __init__(self, delay: float) -> None:
        super().__init__("tls")
        self.delay = delay

    def _run(self, wire: Wire) -> None:
        with self.state.lock:
            if len(self.state.log) > KEEP_LINES:
                self.state.log.clear()
        if self.delay:
            time.sleep(self.delay)
        super()._run(wire)


def _head(n: int, at: datetime, kind: str) -> bytes:
    return (
        f"From: Absender {n} <absender{n}@messung.example>\r\n"
        f"To: Team <team@messung.example>\r\nSubject: Messung {n}\r\n"
        f"Date: {format_datetime(at)}\r\nMessage-ID: <messung-{n}-{int(at.timestamp())}"
        f"@messung.example>\r\nMIME-Version: 1.0\r\n{kind}\r\n"
    ).encode()


def plain(n: int, at: datetime, size: int) -> bytes:
    line = b"Ein Satz der Messung, der sich wiederholt, bis die Mail lang genug ist.\r\n"
    body = (line * (size // len(line) + 1))[:size]
    return _head(n, at, "Content-Type: text/plain; charset=utf-8") + b"\r\n" + body


def alternative(n: int, at: datetime, size: int) -> bytes:
    """A text and an HTML part of `size` bytes together."""
    half = size // 2
    text = plain(n, at, half).split(b"\r\n\r\n", 1)[1]
    cell = b"<p>Ein Absatz <b>mit</b> <a href='https://messung.example/'>Verweis</a>.</p>\r\n"
    html = (cell * (half // len(cell) + 1))[:half]
    head = _head(n, at, 'Content-Type: multipart/alternative; boundary="b"')
    return (
        head
        + b"\r\n--b\r\nContent-Type: text/plain; charset=utf-8\r\n\r\n"
        + text
        + b"\r\n--b\r\nContent-Type: text/html; charset=utf-8\r\n\r\n"
        + html
        + b"\r\n--b--\r\n"
    )


def with_attachment(n: int, at: datetime, size: int) -> bytes:
    """A short text and an attachment of `size` bytes, base64 in lines of 76."""
    encoded = base64.encodebytes(bytes(range(256)) * (size // 256 + 1))
    data = encoded[: (size * 4 // 3) // 77 * 77].replace(b"\n", b"\r\n")
    head = _head(n, at, 'Content-Type: multipart/mixed; boundary="m"')
    return (
        head
        + b"\r\n--m\r\nContent-Type: text/plain; charset=utf-8\r\n\r\nAnbei.\r\n"
        + b'--m\r\nContent-Type: application/octet-stream; name="daten.bin"\r\n'
        + b'Content-Disposition: attachment; filename="daten.bin"\r\n'
        + b"Content-Transfer-Encoding: base64\r\n\r\n"
        + data
        + b"\r\n--m--\r\n"
    )


def main(argv: list[str]) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--user", required=True)
    parser.add_argument("--password", required=True)
    parser.add_argument("--delay-ms", type=int, default=0)
    parser.add_argument("--mails", type=int, default=0)
    parser.add_argument("--mail-bytes", type=int, default=8192)
    parser.add_argument("--text-bytes", type=int, default=0)
    parser.add_argument("--attachment-bytes", type=int, default=0)
    parser.add_argument("--mode", choices=["silent"], default=None)
    args = parser.parse_args(argv)
    stub = ProcessStub(args.delay_ms / 1000)
    stub.state.users[args.user] = args.password
    if args.mode:
        stub.state.modes.add(args.mode)
    at = datetime.now(UTC).replace(microsecond=0)
    for n in range(args.mails):
        stub.state.box.put(Mail(plain(n, at, args.mail_bytes), at))
    if args.text_bytes:
        stub.state.box.put(Mail(alternative(10_000, at, args.text_bytes), at))
    if args.attachment_bytes:
        stub.state.box.put(Mail(with_attachment(10_001, at, args.attachment_bytes), at))
    stub.start()
    print(json.dumps({"port": stub.port, "ca": str(stub.cert_path)}), flush=True)
    done = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: done.set())
    signal.signal(signal.SIGINT, lambda *_: done.set())
    done.wait()
    stub.stop()


if __name__ == "__main__":
    main(sys.argv[1:])
