"""YAML as people write it above a text, read safely and at a bounded cost."""

import re
from typing import Any

import yaml

from app.modules.wiki.models import MAX_PROPERTIES_CHARS

_MAX_NESTING = 20
_NESTED_BLOCKS = re.compile(r"(?m)^[ \t]*(?:[-?][ \t]+){21}")
_SURROGATE = re.compile(r"\\(?:u|U0000)[dD][89a-fA-F]")  # libyaml refuses the whole text
# libyaml's, where the package brings it: ten times as fast.
_SAFE = getattr(yaml, "CSafeLoader", yaml.SafeLoader)


def _nothing_else(loader: Any) -> Any:
    """The loader for which every value is as written, but nothing where nothing stands."""
    kept = {
        first: [(tag, regexp) for tag, regexp in found if tag.endswith(":null")]
        for first, found in loader.yaml_implicit_resolvers.items()
    }
    return type("Texts", (loader,), {"yaml_implicit_resolvers": kept})


_LOADERS = {  # by whether libyaml may read it, and whether values stay texts
    (fast, texts): _nothing_else(loader) if texts else loader
    for fast, loader in ((True, _SAFE), (False, yaml.SafeLoader))
    for texts in (True, False)
}


def load(text: str, *, texts: bool = False, limit: int = MAX_PROPERTIES_CHARS) -> object:
    """The YAML as data; `texts`: every value as written (`No`, `2026-12-30`), never a
    boolean or a date. `ValueError` for what is none and for what no person writes: aliases
    (a few bytes can stand for gigabytes), deep nesting (its reading grows with the square),
    and more than `limit` characters."""
    if len(text) > limit:
        raise ValueError("too long")
    if _NESTED_BLOCKS.search(text):
        raise ValueError("nested too deep")
    loader = _LOADERS[_SURROGATE.search(text) is None, texts]
    try:
        if "*" in text or text.count("[") + text.count("{") > _MAX_NESTING:
            _check(text, loader)
        return yaml.load(text, Loader=loader)  # noqa: S506 -- safe loaders all
    except (yaml.YAMLError, RecursionError, ArithmeticError, LookupError) as error:
        raise ValueError("no YAML") from error
    except (AttributeError, TypeError) as error:  # its readers of `!!bool x`, `!!timestamp x`
        raise ValueError("no YAML") from error


def _check(text: str, loader: Any) -> None:
    """Judged by what the parser meets: a bracket within a string opens and closes nothing,
    and what is composed recursively must not be deeper than its stack (review, 30 Dec)."""
    depth = 0
    for event in yaml.parse(text, loader):
        if isinstance(event, yaml.AliasEvent):
            raise ValueError("an alias")
        depth += isinstance(event, yaml.CollectionStartEvent)
        depth -= isinstance(event, yaml.CollectionEndEvent)
        if depth > _MAX_NESTING + 1:  # the mapping itself counts
            raise ValueError("nested too deep")
