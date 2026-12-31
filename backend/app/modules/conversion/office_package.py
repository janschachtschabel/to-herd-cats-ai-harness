"""An Office file as a package of parts (spec 2026-12-30), pure: a ZIP checked by
`office_limits` before anything is unpacked, whose parts point at each other through
relationship files. Only parts of the package are ever opened, never an outside one."""

import posixpath
import zipfile
import zlib
from contextlib import suppress
from typing import IO, NamedTuple

from app.modules.conversion import office_limits
from app.modules.conversion.office_xml import Broken, Handler, read

_UNREADABLE = (zipfile.BadZipFile, zlib.error, EOFError, OSError, NotImplementedError, RuntimeError)


class Relation(NamedTuple):
    kind: str  # the last word of its type: `styles`, `slide`, …
    target: str  # the part's name


class _Relations(Handler):
    def __init__(self, base: str) -> None:
        self.base = base
        self.found: dict[str, Relation] = {}

    def start(self, name: str, attributes: dict[str, str]) -> None:
        if name != "Relationship" or attributes.get("TargetMode") == "External":
            return
        target = attributes.get("Target", "")
        part = posixpath.normpath(posixpath.join("/" + self.base, target)).lstrip("/")
        kind = attributes.get("Type", "").rpartition("/")[2]
        self.found[attributes.get("Id", "")] = Relation(kind, part)


class Package:
    def __init__(self, file: IO[bytes]) -> None:
        office_limits.check(file)
        try:
            self._zip = zipfile.ZipFile(file)
        except _UNREADABLE:
            raise Broken("no archive") from None
        self._names = {name.lower(): name for name in reversed(self._zip.namelist())}

    def read(self, part: str, handler: Handler) -> bool:
        """Stream the part through `handler`; False when there is none."""
        name = self._names.get(part.lower())
        if name is None:
            return False
        try:
            with self._zip.open(name) as stream:
                read(stream, handler)
        except _UNREADABLE:
            raise Broken("an unreadable part") from None
        return True

    def relations(self, part: str) -> dict[str, Relation]:
        """What `part` points at, by id (`""`: the package itself)."""
        folder, _, name = part.rpartition("/")
        found = _Relations(folder)
        with suppress(Broken):
            self.read(posixpath.join(folder, "_rels", f"{name}.rels"), found)
        return found.found

    def main(self) -> str:
        for relation in self.relations("").values():
            if relation.kind == "officeDocument":
                return relation.target
        raise Broken("no main part")

    def beside(self, part: str, kind: str) -> str | None:
        """The part of that kind `part` points at."""
        found = self.relations(part).values()
        return next((r.target for r in found if r.kind == kind), None)
