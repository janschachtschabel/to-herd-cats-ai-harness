"""A mail's text as Markdown that never acts (plan M11 decision 16, task 14), pure.

One mechanism keeps a stranger's words from acting as Markdown, a mention, a ticket
key or an autolink: the text stands in a fenced block whose fence is longer than any
run of backticks in it (`fenced`), so no line of the text can close it; names, the
address, the subject and the attachments' names stand in code spans built the same
way (`code_span`). The frontend reads no mention, ticket card or autolink inside code
(`features/messaging/MessageMarkdown`, `features/tickets/refs.ts`).

- `as_ticket(mail)`: the title is the subject on one line (cut to 200 characters; an
  empty one is the fixed `NO_SUBJECT`, data, never translated), the description a
  line „Von … am …“, the text in its fence and the attachments' names, at most
  100,000 characters (the text cut with `CUT_NOTE` beyond).
- `as_message(mail)`: the same head with the subject, and the text, at most 20,000
  characters (a message's cap) with `CUT_NOTE` when cut. Task 15b posts mail with it.

What the reader could not read (`ReadMail.problems`) is named by its codes."""

import re
from datetime import UTC

from app.modules.mail.mime.reading import ReadMail
from app.modules.messaging.models import MAX_BODY_CHARS
from app.modules.tickets.models import MAX_DESCRIPTION_CHARS, MAX_TITLE_CHARS

NO_SUBJECT = "(ohne Betreff)"
CUT_NOTE = "(gekürzt, Original im Postfach)"
NO_NAME = "(ohne Namen)"
NAME_MAX = 255
MIN_FENCE = 3
_TICKS = re.compile(r"`+")
_BLANKS = re.compile(r"\s+")


def _longest_run(text: str) -> int:
    return max((len(run) for run in _TICKS.findall(text)), default=0)


def fenced(text: str) -> str:
    """`text` as a fenced block no line of it can close."""
    body = text.replace("\r\n", "\n").replace("\r", "\n")
    fence = "`" * max(MIN_FENCE, _longest_run(body) + 1)
    return f"{fence}\n{body}\n{fence}" if body else f"{fence}\n{fence}"


def one_line(text: str) -> str:
    return _BLANKS.sub(" ", text).strip()


def code_span(text: str) -> str:
    """`text` on one line as an inline code span (padded, so a backtick at either end
    stays in it); empty for an empty text."""
    line = one_line(text)
    if not line:
        return ""
    ticks = "`" * (_longest_run(line) + 1)
    return f"{ticks} {line} {ticks}"


def title_of(mail: ReadMail) -> str:
    subject = one_line(mail.subject)
    if not subject:
        return NO_SUBJECT
    return subject if len(subject) <= MAX_TITLE_CHARS else subject[: MAX_TITLE_CHARS - 1] + "…"


def _head(mail: ReadMail) -> str:
    sender = code_span(mail.sender.shown()) or code_span("?")
    if mail.date is None:
        return f"Von {sender}"
    when = mail.date.astimezone(UTC).strftime("%Y-%m-%d %H:%M UTC")
    return f"Von {sender} am {when}"


def _problems(mail: ReadMail) -> list[str]:
    if not mail.problems:
        return []
    return ["Hinweise: " + ", ".join(code_span(code) for code in mail.problems)]


def _attachments(mail: ReadMail) -> list[str]:
    if not mail.attachments and mail.attachments_complete:
        return []
    lines = ["Anhänge:"]
    for found in mail.attachments:
        lines.append("- " + (code_span(found.filename[:NAME_MAX]) or code_span(NO_NAME)))
    if not mail.attachments_complete:
        lines.append("- …")
    return lines


def _fitted(before: list[str], text: str, after: list[str], limit: int, *, cut: bool) -> str:
    """The parts joined by blank lines, the text cut to the longest start of it with
    which the whole fits `limit` (the fence follows the cut text, so the search is a
    bisection); `CUT_NOTE` after the text when it is cut (here, or by the reader:
    `cut`)."""

    def joined(length: int, noted: bool) -> str:
        tail = [CUT_NOTE] if noted else []
        return "\n\n".join([*before, fenced(text[:length]), *tail, *after])

    whole = joined(len(text), cut)
    if len(whole) <= limit:
        return whole
    low, high = 0, len(text)  # joined(low) fits (or nothing does), joined(high) does not
    while high - low > 1:
        middle = (low + high) // 2
        if len(joined(middle, True)) <= limit:
            low = middle
        else:
            high = middle
    return joined(low, True)[:limit]


def as_ticket(mail: ReadMail) -> tuple[str, str]:
    """The ticket's title and description."""
    before = [_head(mail), *_problems(mail)]
    listed = _attachments(mail)
    after = ["\n".join(listed)] if listed else []
    description = _fitted(before, mail.text, after, MAX_DESCRIPTION_CHARS, cut=mail.truncated)
    return title_of(mail), description


def as_message(mail: ReadMail) -> str:
    """A message's body: head, subject, the text (and the problems' codes)."""
    subject = code_span(one_line(mail.subject) or NO_SUBJECT)
    before = [_head(mail), f"Betreff: {subject}", *_problems(mail)]
    return _fitted(before, mail.text, [], MAX_BODY_CHARS, cut=mail.truncated)
