"""What OKF v0.3 demands of a bundle, as its specification says it (sections 3 to 9)."""

import re
from posixpath import dirname, join, normpath
from urllib.parse import unquote

import yaml

_LINK = re.compile(r"(?<!\\)\]\(([^()\s]+)(?: \"[^\"\n]*\")?\)")
_AT = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?(Z|[+-]\d\d:\d\d)")


def front(text: str) -> tuple[dict[str, object] | None, str]:
    if not text.startswith("---\n"):
        return None, text
    head, _, body = text[4:].partition("\n---\n")
    data = yaml.load(head, Loader=yaml.BaseLoader)  # noqa: S506 - our own output
    assert isinstance(data, dict)
    return data, body


def problems(bundle: dict[str, bytes]) -> list[str]:
    found: list[str] = []
    folders = {dirname(name) for name in bundle}
    for name, raw in bundle.items():
        if not name.endswith(".md"):
            continue
        meta, body = front(raw.decode())
        leaf = name.rpartition("/")[2]
        if name == "index.md":
            if (meta or {}).get("okf_version") != "0.3" or 'okf_version: "0.3"' not in raw.decode():
                found.append(f"{name}: okf_version")
        elif leaf in ("index.md", "log.md"):
            if meta is not None:
                found.append(f"{name}: front matter")
        elif not str((meta or {}).get("type", "")).strip():
            found.append(f"{name}: no type")
        if meta and isinstance(made := meta.get("generated"), dict):
            by = str(made["by"])
            if not re.match(r"(human|process|team):\S+$|[^\s/]+/\S+$", by):
                found.append(f"{name}: generated.by {by}")
            if not _AT.fullmatch(str(made["at"])):
                found.append(f"{name}: generated.at {made['at']}")
        if leaf in ("index.md", "log.md"):
            for target in _LINK.findall(body):
                path = normpath(join(dirname(name), unquote(target)))
                if path not in bundle and path not in folders:
                    found.append(f"{name}: {target} leads nowhere")
    for folder in folders:
        if folder and not folder.startswith("_attachments") and f"{folder}/index.md" not in bundle:
            found.append(f"{folder}: no index.md")
    return found
