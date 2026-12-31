"""The child process that converts one file (plan M5 rest, decision 7): defence in depth
beside the converters' own caps. Its only caller is `conversion/bounded.py`.

`python -E -s -m app.modules.conversion.child CPU MEMORY MAX_CHARS MIME PATH`: reads the
spooled file at PATH, converts it with the register's converter for MIME, cuts the text
to MAX_CHARS and writes `transport` JSON on stdout.

It limits itself before it reads a byte: CPU time (`RLIMIT_CPU`) and address space
(`RLIMIT_AS`). It imports the register and nothing else of the app: no settings, no
database, no network, and it writes nothing but its answer. A PDF or Office file is read
by `documents.DOCUMENTS`; exit `PROTECTED` for one that asks for a password, `TOO_LARGE`
for one beyond `office_limits`."""

import resource
import sys

from app.modules.conversion import office_limits, transport
from app.modules.conversion.document_text import Protected
from app.modules.conversion.documents import DOCUMENTS
from app.modules.conversion.registry import CONVERTERS
from app.modules.conversion.texts import Markdown, cut

PROTECTED, TOO_LARGE = 4, 5  # exit statuses `bounded` knows


def _limit(cpu_seconds: str, memory_bytes: str) -> None:
    cpu, memory = int(cpu_seconds), int(memory_bytes)
    resource.setrlimit(resource.RLIMIT_CPU, (cpu, cpu + 1))
    resource.setrlimit(resource.RLIMIT_AS, (memory, memory))


def convert(max_chars: int, mime: str, path: str) -> Markdown:
    with open(path, "rb") as file:
        read = DOCUMENTS.get(mime)
        found = read(file) if read else CONVERTERS[mime](file.read())
    shorter = cut(found.text, max_chars)
    return Markdown(shorter.text, found.truncated or shorter.truncated)


def main(argv: list[str]) -> int:
    cpu_seconds, memory_bytes, max_chars, mime, path = argv
    _limit(cpu_seconds, memory_bytes)
    try:
        answer = transport.dump(convert(int(max_chars), mime, path))
    except Protected:
        return PROTECTED
    except office_limits.TooLarge:
        return TOO_LARGE
    sys.stdout.buffer.write(answer)
    sys.stdout.buffer.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
