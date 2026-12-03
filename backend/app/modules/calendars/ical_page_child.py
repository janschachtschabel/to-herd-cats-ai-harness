"""The child process that reads one CalDAV page (plan M10 task 15, review R15-1):
`python -m app.modules.calendars.ical_page_child ZONE LIMIT CPU_SECONDS MEMORY_BYTES`,
the page's bodies framed on stdin (`ical.pages.frame`), one `ical.transport` answer per
body framed on stdout, in their order.

As `ical_child.py`: it limits itself before it reads a byte (`RLIMIT_CPU`,
`RLIMIT_AS`), imports the reader and nothing else of the app, and writes nothing but
its answer; the bodies share one work budget (`pages.parse_many`). Its only caller is
`ical_bounded.parse_many_bounded`.
"""

import resource
import sys

from app.modules.calendars.ical import pages, transport


def main(argv: list[str]) -> int:
    zone, limit, cpu_seconds, memory_bytes = argv
    cpu, memory = int(cpu_seconds), int(memory_bytes)
    resource.setrlimit(resource.RLIMIT_CPU, (cpu, cpu + 1))
    resource.setrlimit(resource.RLIMIT_AS, (memory, memory))
    bodies = pages.unframe(sys.stdin.buffer.read())
    parsed = pages.parse_many(bodies, default_zone=zone, limit=int(limit))
    sys.stdout.buffer.write(pages.frame([transport.dump(p) for p in parsed]))
    sys.stdout.buffer.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
