"""What the reader's child process (`mail/mime_child.py`) hands back to the process
that started it (`mail/mime_bounded.py`), as JSON (plan M11 decision 13). Pure.

`dumps` writes every field of a `ReadMail`; `loads` takes back only what `dumps`
writes, type by type and within the reader's own limits; anything else is
`TransportError`, and the receiver keeps no part of it. An attachment's answer is
its `AttachmentInfo` or a refusal's code (`dump_attachment`, `dump_refusal`,
`load_attachment`); its bytes never travel here, the child writes them to a file.
"""

import json
from datetime import datetime
from typing import Any

from app.modules.mail.mime import headers, problems
from app.modules.mail.mime.headers import Address
from app.modules.mail.mime.parts import MAX_ATTACHMENTS, AttachmentInfo
from app.modules.mail.mime.reading import TEXT_LIMIT, ReadMail

MAX_FIELD = headers.MAX_FIELD


class TransportError(ValueError):
    """An answer that is not what `dumps` writes."""


def _address(person: Address) -> list[str]:
    return [person.name, person.address]


def _info(info: AttachmentInfo) -> dict[str, Any]:
    return {"index": info.index, "filename": info.filename, "mime": info.mime, "size": info.size}


def dumps(mail: ReadMail) -> bytes:
    body = {
        "subject": mail.subject,
        "sender": _address(mail.sender),
        "reply_to": [_address(p) for p in mail.reply_to],
        "to": [_address(p) for p in mail.to],
        "cc": [_address(p) for p in mail.cc],
        "date": mail.date.isoformat() if mail.date else None,
        "message_id": mail.message_id,
        "in_reply_to": mail.in_reply_to,
        "references": list(mail.references),
        "text": mail.text,
        "truncated": mail.truncated,
        "from_html": mail.from_html,
        "attachments": [_info(a) for a in mail.attachments],
        "attachments_complete": mail.attachments_complete,
        "problems": list(mail.problems),
        "automatic": mail.automatic,
    }
    return json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode()


def loads(data: bytes) -> ReadMail:
    try:
        body = _dict(json.loads(data))
        return ReadMail(
            subject=_str(body["subject"]),
            sender=_load_address(body["sender"]),
            reply_to=_addresses(body["reply_to"]),
            to=_addresses(body["to"]),
            cc=_addresses(body["cc"]),
            date=_date(body["date"]),
            message_id=_optional(body["message_id"]),
            in_reply_to=_optional(body["in_reply_to"]),
            references=tuple(_str(i) for i in _list(body["references"], headers.MAX_IDS)),
            text=_str(body["text"], TEXT_LIMIT),
            truncated=_bool(body["truncated"]),
            from_html=_bool(body["from_html"]),
            attachments=tuple(_load_info(a) for a in _list(body["attachments"], MAX_ATTACHMENTS)),
            attachments_complete=_bool(body["attachments_complete"]),
            problems=tuple(_code(c) for c in _list(body["problems"], len(problems.CODES))),
            automatic=_bool(body["automatic"]),
        )
    except (KeyError, TypeError, ValueError, RecursionError) as exc:
        raise TransportError("unreadable answer") from exc


def dump_attachment(info: AttachmentInfo) -> bytes:
    return json.dumps({"attachment": _info(info)}, ensure_ascii=False).encode()


def dump_refusal(code: str) -> bytes:
    return json.dumps({"refused": code}).encode()


def load_attachment(data: bytes) -> AttachmentInfo | str:
    """The written attachment's `AttachmentInfo`, or the code the child refused with."""
    try:
        body = _dict(json.loads(data))
        if set(body) == {"refused"}:
            return _code(body["refused"])
        if set(body) != {"attachment"}:
            raise TransportError("unknown answer")
        return _load_info(body["attachment"])
    except (KeyError, TypeError, ValueError, RecursionError) as exc:
        raise TransportError("unreadable answer") from exc


# -- type by type ------------------------------------------------------------------------


def _dict(value: object) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise TransportError("not an object")
    return value


def _list(value: object, most: int) -> list[Any]:
    if not isinstance(value, list) or len(value) > most:
        raise TransportError("not a list")
    return value


def _str(value: object, most: int = MAX_FIELD) -> str:
    if not isinstance(value, str) or len(value) > most:
        raise TransportError("not a string")
    return value


def _optional(value: object) -> str | None:
    return None if value is None else _str(value)


def _bool(value: object) -> bool:
    if not isinstance(value, bool):
        raise TransportError("not a boolean")
    return value


def _int(value: object) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise TransportError("not a count")
    return value


def _code(value: object) -> str:
    if value not in problems.CODES:
        raise TransportError("unknown code")
    return str(value)


def _date(value: object) -> datetime | None:
    if value is None:
        return None
    moment = datetime.fromisoformat(_str(value, 64))
    if moment.tzinfo is None:
        raise TransportError("a naive date")
    return moment


def _load_address(value: object) -> Address:
    name, address = _list(value, 2)
    return Address(_str(name, headers.MAX_NAME), _str(address, headers.MAX_ADDRESS))


def _addresses(value: object) -> tuple[Address, ...]:
    return tuple(_load_address(p) for p in _list(value, headers.MAX_ADDRESSES))


def _load_info(value: object) -> AttachmentInfo:
    body = _dict(value)
    if set(body) != {"index", "filename", "mime", "size"}:
        raise TransportError("unknown attachment")
    return AttachmentInfo(
        index=_int(body["index"]),
        filename=_str(body["filename"]),
        mime=_str(body["mime"]),
        size=_int(body["size"]),
    )
