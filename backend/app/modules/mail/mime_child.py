"""The child process that reads one mail (plan M11 decision 13): defence in depth
beside the prepass's counted caps. Its only caller is `mail/mime_bounded.py`.

- `python -m app.modules.mail.mime_child read CPU MEMORY COMPLETE`: the mail on
  stdin, `mime.transport` JSON of `reading.read` on stdout.
- `python -m app.modules.mail.mime_child attachment CPU MEMORY INDEX MAX_BYTES RAW
  OUT`: reads the spooled mail at RAW, writes attachment INDEX decoded into the new
  file OUT (made here, never there before, 0600), at most MAX_BYTES; stdout holds its
  `AttachmentInfo` or a refusal's code, never its bytes.

It limits itself before it reads a byte: CPU time (`RLIMIT_CPU`), address space
(`RLIMIT_AS`) and, for an attachment, the size of a file it writes (`RLIMIT_FSIZE`).
It imports the reader and nothing else of the app: no settings, no database, no
network, and it writes nothing but its answer and that one file.
"""

import os
import resource
import sys

from app.modules.mail.mime import parts, prepass, problems, reading, transport


def _limit(cpu_seconds: str, memory_bytes: str) -> None:
    cpu, memory = int(cpu_seconds), int(memory_bytes)
    resource.setrlimit(resource.RLIMIT_CPU, (cpu, cpu + 1))
    resource.setrlimit(resource.RLIMIT_AS, (memory, memory))


def _read(complete: str) -> bytes:
    raw = sys.stdin.buffer.read()
    return transport.dumps(reading.read(raw, complete=complete == "1"))


def _attachment(index: str, max_bytes: str, raw_path: str, out_path: str) -> bytes:
    cap = int(max_bytes)
    resource.setrlimit(resource.RLIMIT_FSIZE, (cap + 1, cap + 1))
    with open(raw_path, "rb") as source:
        raw = source.read(cap + 1)
    if len(raw) > cap:
        return transport.dump_refusal(problems.TOO_LARGE)
    try:
        prepass.check(raw)
    except problems.TooCostly as refused:
        return transport.dump_refusal(refused.code)
    walked = parts.walk(reading.parse(raw))
    wanted = int(index)
    found = next(((i, p) for i, p in walked.attachments if i.index == wanted), None)
    if found is None:
        return transport.dump_refusal(problems.ATTACHMENT_MISSING)
    info, part = found
    data = parts.content(part)
    if len(data) > cap:
        return transport.dump_refusal(problems.TOO_LARGE)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
    descriptor = os.open(out_path, flags, 0o600)
    with os.fdopen(descriptor, "wb") as out:
        out.write(data)
    return transport.dump_attachment(info)


def main(argv: list[str]) -> int:
    mode, cpu_seconds, memory_bytes, *rest = argv
    _limit(cpu_seconds, memory_bytes)
    if mode == "read":
        answer = _read(*rest)
    elif mode == "attachment":
        answer = _attachment(*rest)
    else:
        return 2
    sys.stdout.buffer.write(answer)
    sys.stdout.buffer.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
