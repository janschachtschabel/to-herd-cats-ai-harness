"""A Starlette app on 127.0.0.1 in a thread of its own, over https with a certificate of
its own for `names` (`cert_path` is what a test's egress guard trusts)."""

import socket
import tempfile
import threading
from pathlib import Path

import uvicorn
from starlette.applications import Starlette

from tests.support.openai_stub import self_signed


class HttpsStub:
    def __init__(self, app: Starlette, names: list[str]) -> None:
        self._dir = tempfile.TemporaryDirectory()
        self.cert_path, key_path = self_signed(Path(self._dir.name), names)
        self._socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._socket.bind(("127.0.0.1", 0))
        self.port: int = self._socket.getsockname()[1]
        self._server = uvicorn.Server(
            uvicorn.Config(
                app,
                log_config=None,
                log_level=None,
                access_log=False,
                ssl_certfile=str(self.cert_path),
                ssl_keyfile=str(key_path),
                timeout_graceful_shutdown=1,
            )
        )
        self._thread = threading.Thread(
            target=self._server.run, kwargs={"sockets": [self._socket]}, daemon=True
        )

    def start(self) -> None:
        self._thread.start()
        for _ in range(500):
            if self._server.started:
                return
            threading.Event().wait(0.01)
        raise RuntimeError("stub did not start")

    def stop(self) -> None:
        self._server.should_exit = True
        self._thread.join(timeout=5)
        self._socket.close()
        self._dir.cleanup()
