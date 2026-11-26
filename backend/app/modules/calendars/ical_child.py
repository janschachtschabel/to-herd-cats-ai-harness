"""The child process that reads one iCalendar file (plan M10 task 7b; re-check M10
Task 7a: defence in depth): `python -m app.modules.calendars.ical_child ZONE LIMIT
CPU_SECONDS MEMORY_BYTES`, the file on stdin, `ical.transport` JSON on stdout.

It limits itself before it reads a byte: CPU time (`RLIMIT_CPU`: SIGXCPU at the soft
limit, SIGKILL a second later) and address space (`RLIMIT_AS`: a `MemoryError`). It
imports the reader and nothing else of the app: no settings, no database, no network
(the bytes are already here), and it writes nothing but its answer. Its only caller is
`ical_bounded.parse_bounded`.
"""

import resource
import sys

from app.modules.calendars.ical import reading, transport


def main(argv: list[str]) -> int:
    zone, limit, cpu_seconds, memory_bytes = argv
    cpu, memory = int(cpu_seconds), int(memory_bytes)
    resource.setrlimit(resource.RLIMIT_CPU, (cpu, cpu + 1))
    resource.setrlimit(resource.RLIMIT_AS, (memory, memory))
    data = sys.stdin.buffer.read()
    parsed = reading.parse(data, default_zone=zone, limit=int(limit))
    sys.stdout.buffer.write(transport.dump(parsed))
    sys.stdout.buffer.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
