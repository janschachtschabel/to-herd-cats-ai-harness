"""Stand-ins for the converter's child (`conversion/child.py`) that misbehave on
purpose, for `tests/test_conversion_bounded.py`: started in place of the real child
with its arguments (`CPU MEMORY MAX_CHARS MIME PATH`); what it does is the file's
text."""

import json
import os
import sys
import time

from app.modules.conversion import child, transport
from app.modules.conversion.texts import Markdown


def main(argv: list[str]) -> int:
    with open(argv[-1], encoding="utf-8") as file:
        how = file.read()
    if how == "environment":  # what the child was given, as its text
        answer = transport.dump(Markdown(json.dumps(sorted(os.environ)), False))
    elif how == "flood":  # far more than any answer may hold
        answer = b'{"text":"' + b"x" * (8 * 1024 * 1024) + b'","truncated":false}'
    elif how == "garbage":
        answer = b"not json"
    elif how == "exit":
        return 3
    elif how == "hang":  # past any wall time
        time.sleep(30)
        return 0
    elif how == "allocate":  # beyond the address space, under the real child's limits
        child._limit(argv[0], argv[1])
        bytearray(2 * int(argv[1]))
        answer = transport.dump(Markdown("unbegrenzt", False))
    elif how == "burn":  # CPU until the real child's limit ends it (SIGXCPU)
        child._limit(argv[0], argv[1])
        while True:
            pass
    elif how == "sleep":
        time.sleep(1.5)
        answer = transport.dump(Markdown("wach", False))
    else:
        return 2
    sys.stdout.buffer.write(answer)
    sys.stdout.buffer.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
