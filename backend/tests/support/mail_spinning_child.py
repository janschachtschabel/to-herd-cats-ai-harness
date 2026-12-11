"""A stand-in for `mail/mime_child.py` that limits itself as the child does and then
never ends on its own (`tests/test_mail_bounded.py`: the CPU limit ends it)."""

import sys

from app.modules.mail.mime_child import _limit


def main(argv: list[str]) -> None:
    _limit(argv[1], argv[2])
    sys.stdin.buffer.read()
    while True:
        pass


if __name__ == "__main__":
    main(sys.argv[1:])
