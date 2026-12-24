"""How names and lists reach the model within the loop's cut (review M11 R17-2, used by
the Drive tools, and since review M5 RA5-4/RA5-5 by `search` and `read_attachment`):
a name quoted as Python writes it and cut after quoting, so characters `repr` escapes
never make it longer; a list's lines stop before `TEXT_CHARS`, leaving room for a note
in `runtime/untrusted.MAX_TOOL_CHARS` (8,000)."""

NAME_CHARS = 200  # a name or title as shown to the model, quoted
TEXT_CHARS = 7_000  # a list's lines; with its notes within the loop's cut (8,000)


def shown(value: str, most: int = NAME_CHARS) -> str:
    """`value` quoted as Python writes it, at most `most` characters."""
    quoted = repr(value)
    return quoted if len(quoted) <= most else quoted[: most - 2] + "…'"


def within(lines: list[str], line: str) -> bool:
    """Whether `line` still fits beside `lines` in what the loop shows of a result
    (`TEXT_CHARS`, room left for a note)."""
    return sum(len(x) + 1 for x in lines) + len(line) <= TEXT_CHARS
