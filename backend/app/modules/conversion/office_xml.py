"""An Office file's XML, read as a stream (spec 2026-12-30), pure. The file is
untrusted: the standard library's expat, hardened as `calendars/sync/caldav_xml.py`
hardens it (no document type, so no entity; nothing outside is ever fetched), at most
`MAX_DEPTH` levels, and nothing kept but what a `Handler` keeps. A handler ends the
reading early with `Enough`.

Names are local ones (`p`, `tbl`), as the files of Word, LibreOffice and the strict
variant of the format differ in their namespaces only; an attribute of a relationship
namespace is `r:<name>`, as a slide's `id` and `r:id` stand side by side."""

from typing import IO
from xml.parsers import expat

from app.modules.conversion.document_text import out_of_time

MAX_DEPTH = 400
TEXT_RUN = 64 * 1024
_LOOK_EVERY = 5000  # elements between two looks at the time


class Broken(ValueError):
    """No well-formed XML, or some this reader refuses."""


class Enough(Exception):  # noqa: N818 (the way out of a stream, no error)
    """The handler has all it needs."""


class Handler:
    """What a reader does with a stream; `SKIP` are elements passed over whole."""

    SKIP: frozenset[str] = frozenset()
    cut_short = False  # the time ran out before the end

    def start(self, name: str, attributes: dict[str, str]) -> None: ...

    def end(self, name: str) -> None: ...

    def text(self, value: str) -> None: ...


def _local(raw: str) -> str:
    namespace, _, name = raw.rpartition(" ")
    return f"r:{name}" if namespace.endswith("/relationships") else name


def _refuse(*_: object) -> int:
    raise Broken("refused")


def read(file: IO[bytes], handler: Handler) -> None:
    """Stream `file` through `handler`; `Broken` where it does not read on (what the
    handler gathered before stays)."""
    parser = expat.ParserCreate(namespace_separator=" ")
    parser.buffer_text = True
    parser.buffer_size = TEXT_RUN
    parser.SetParamEntityParsing(expat.XML_PARAM_ENTITY_PARSING_NEVER)
    parser.StartDoctypeDeclHandler = _refuse
    parser.EntityDeclHandler = _refuse
    parser.ExternalEntityRefHandler = _refuse
    depth = skipped_at = count = 0  # `skipped_at`: the depth of the element passed over

    def start(raw: str, attributes: dict[str, str]) -> None:
        nonlocal depth, skipped_at, count
        depth += 1
        count += 1
        if depth > MAX_DEPTH:
            raise Broken("too deep")
        if count % _LOOK_EVERY == 0 and out_of_time():
            handler.cut_short = True
            raise Enough
        if skipped_at:
            return
        name = raw.rpartition(" ")[2]
        if name in handler.SKIP:
            skipped_at = depth
            return
        handler.start(name, {_local(k): v for k, v in attributes.items()} if attributes else {})

    def end(raw: str) -> None:
        nonlocal depth, skipped_at
        depth -= 1
        if skipped_at:
            if depth < skipped_at:
                skipped_at = 0
            return
        handler.end(raw.rpartition(" ")[2])

    def text(value: str) -> None:
        if not skipped_at:
            handler.text(value)

    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.CharacterDataHandler = text
    try:
        parser.ParseFile(file)
    except Enough:
        return
    except expat.ExpatError:
        raise Broken("not well-formed") from None
