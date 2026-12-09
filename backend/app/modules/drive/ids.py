"""The fixed forms of what reaches a Google Drive address (plan M11 task 2, decision 7,
I11): a file or folder id is `[A-Za-z0-9_-]{1,128}` (`file_id`, else `InvalidId`),
a page token printable ASCII without spaces (at most 2,048 characters), a search text
at most `MAX_SEARCH_CHARS` printable characters written into a query only as a quoted
string (`quoted`: `\\` and `'` escaped, as Google's query language asks), and a query
at most `MAX_QUERY_CHARS` (Google refuses longer ones) over at most `MAX_FOLDERS`
folders (decision 9). The link to a file is built from its checked id alone
(`web_link`), never taken from an answer."""

import re
from collections.abc import Sequence

_FILE_ID = re.compile(r"[A-Za-z0-9_-]{1,128}")
MAX_PAGE_CHARS = 2048
MAX_SEARCH_CHARS = 200
MAX_QUERY_CHARS = 4000
MAX_FOLDERS = 40
FILE_LINK = "https://drive.google.com/file/d/{}/view"
FOLDER_LINK = "https://drive.google.com/drive/folders/{}"


class InvalidId(ValueError):
    """An id or page token of another form; it reaches no address."""


class InvalidQuery(ValueError):
    """A search text or folder list a query cannot carry."""


def file_id(value: str) -> str:
    if not isinstance(value, str) or _FILE_ID.fullmatch(value) is None:
        raise InvalidId("not a drive id")
    return value


def page_token(value: str) -> str:
    plain = isinstance(value, str) and value.isascii() and value.isprintable()
    if not plain or not 0 < len(value) <= MAX_PAGE_CHARS or " " in value:
        raise InvalidId("not a page token")
    return value


def web_link(value: str, is_folder: bool) -> str:
    return (FOLDER_LINK if is_folder else FILE_LINK).format(file_id(value))


def quoted(text: str) -> str:
    return "'" + text.replace("\\", "\\\\").replace("'", "\\'") + "'"


def search_text(text: str) -> str:
    """The text as searched: stripped, 1 to `MAX_SEARCH_CHARS` printable characters
    (no line break, control or format character)."""
    stripped = text.strip()
    if not stripped or len(stripped) > MAX_SEARCH_CHARS or not stripped.isprintable():
        raise InvalidQuery("not a search text")
    return stripped


def children_query(folder_id: str) -> str:
    return f"{quoted(file_id(folder_id))} in parents and trashed = false"


def search_query(text: str, folder_ids: Sequence[str]) -> str:
    """`fullText contains` the text in files directly within the folders, not trashed;
    `InvalidQuery` beyond `MAX_FOLDERS` folders or `MAX_QUERY_CHARS` characters."""
    if not 0 < len(folder_ids) <= MAX_FOLDERS:
        raise InvalidQuery("between 1 and 40 folders")
    parents = " or ".join(f"{quoted(file_id(f))} in parents" for f in folder_ids)
    query = f"fullText contains {quoted(search_text(text))} and trashed = false and ({parents})"
    if len(query) > MAX_QUERY_CHARS:
        raise InvalidQuery("query too long")
    return query


def fits(text: str, folder_ids: Sequence[str]) -> bool:
    """Whether one request can search these folders for the text (task 5 packs the
    folders of a search into requests by it)."""
    try:
        search_query(text, folder_ids)
    except InvalidQuery:
        return False
    return True
