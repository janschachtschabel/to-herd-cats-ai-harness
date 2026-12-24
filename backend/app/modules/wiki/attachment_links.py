"""Links to attachments, and their locks for AI, across an export and import (spec 9).

Pages link their attachments as `/api/attachments/<id>`. An exported archive lists
which attachment each file under `_attachments/` was, in `_attachments/manifest.json`
(`{"attachments": {"<entry name>": "<attachment id>"}, "no_ai": ["<attachment id>"]}`,
`no_ai` the files locked for AI, left out when none is; audit AU2-1); the import points links to
the attachments it brought in at their new ids. Links to anything else (attachments
the archive does not carry or the import refused, other hosts) stay as they were.
"""

import json
import re
import uuid
import zipfile
from dataclasses import dataclass, field

from app.modules.wiki import archive

MANIFEST = "_attachments/manifest.json"
MANIFEST_MAX_BYTES = 1024 * 1024

# Root-relative only: a link with a host in front belongs to another installation.
_LINK = re.compile(
    r"(?<![\w/.:-])(/api/attachments/)"
    r"([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})(?![\w-])"
)


class InvalidManifest(ValueError):
    """Not a manifest this code wrote."""


@dataclass
class Manifest:
    """What an archive says of the files under `_attachments/`."""

    listed: dict[str, uuid.UUID] = field(default_factory=dict)  # entry → the attachment
    locked: set[uuid.UUID] = field(default_factory=set)  # those locked for AI
    invalid: bool = False  # there was one, but it cannot be read

    def locks(self, entry: str) -> bool:
        """Whether the file is locked for AI, in doubt yes: the manifest cannot be read,
        or it locks files and does not know this one (renamed in the archive)."""
        old = self.listed.get(entry)
        return self.invalid or (bool(self.locked) and (old is None or old in self.locked))


def manifest_json(manifest: Manifest) -> str:
    data: dict[str, object] = {
        "attachments": {name: str(i) for name, i in sorted(manifest.listed.items())}
    }
    if manifest.locked:
        data["no_ai"] = sorted(str(i) for i in manifest.locked)
    return json.dumps(data, indent=1)


def read_manifest(zipped: zipfile.ZipFile, info: zipfile.ZipInfo) -> Manifest:
    """The manifest; `InvalidManifest` for anything else
    (too large, not JSON, wrong shape, an id that is no UUID)."""
    try:
        raw = archive.read_entry(zipped, info, MANIFEST_MAX_BYTES)
    except archive.UNREADABLE:
        raise InvalidManifest from None
    if raw is None:
        raise InvalidManifest
    try:
        data = json.loads(raw.decode("utf-8"))
        listed = data["attachments"]
        locked = data.get("no_ai", [])
        if not isinstance(listed, dict) or not isinstance(locked, list):
            raise InvalidManifest
        return Manifest(
            {str(name): uuid.UUID(str(old)) for name, old in listed.items()},
            {uuid.UUID(str(old)) for old in locked},
        )
    except (UnicodeDecodeError, ValueError, TypeError, KeyError):
        raise InvalidManifest from None


def rewrite_links(markdown: str, new_ids: dict[uuid.UUID, uuid.UUID]) -> str:
    """`markdown` with links to the old ids in `new_ids` pointing at the new ones."""
    if not new_ids or "/api/attachments/" not in markdown:
        return markdown

    def replace(match: re.Match[str]) -> str:
        new = new_ids.get(uuid.UUID(match.group(2)))
        return f"{match.group(1)}{new}" if new else match.group(0)

    return _LINK.sub(replace, markdown)
