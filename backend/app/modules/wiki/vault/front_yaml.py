"""YAML as people write it above a text, read safely and at a bounded cost."""

import re

import yaml

from app.modules.wiki.models import MAX_PROPERTIES_CHARS

_BRACKETS = re.compile(r"[\[\]{}]")
_MAX_NESTING = 20
_NESTED_BLOCKS = re.compile(r"(?m)^[ \t]*(?:[-?][ \t]+){21}")
_SURROGATE = re.compile(r"\\(?:u|U0000)[dD][89a-fA-F]")  # libyaml refuses the whole text
# libyaml's, where the package brings it: ten times as fast.
_SAFE = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
_TEXTS = getattr(yaml, "CBaseLoader", yaml.BaseLoader)


def load(text: str, *, texts: bool = False, limit: int = MAX_PROPERTIES_CHARS) -> object:
    """The YAML as data; `texts`: every value as written (`No`, `2026-12-30`), never a
    boolean or a date. `ValueError` for what is none and for what no person writes: aliases
    (a few bytes can stand for gigabytes), deep nesting (its reading grows with the square),
    and more than `limit` characters."""
    if len(text) > limit:
        raise ValueError("too long")
    depth = deepest = 0
    for char in _BRACKETS.findall(text):
        depth += 1 if char in "[{" else -1
        deepest = max(deepest, depth)
    if deepest > _MAX_NESTING or _NESTED_BLOCKS.search(text):
        raise ValueError("nested too deep")
    slow = _SURROGATE.search(text) is not None
    safe = yaml.SafeLoader if slow else _SAFE
    loader = safe if not texts else yaml.BaseLoader if slow else _TEXTS
    try:
        if "*" in text and any(isinstance(e, yaml.AliasEvent) for e in yaml.parse(text, safe)):
            raise ValueError("an alias")
        return yaml.load(text, Loader=loader)  # noqa: S506 -- both are safe
    except (yaml.YAMLError, RecursionError, ArithmeticError, LookupError) as error:
        raise ValueError("no YAML") from error
    except (AttributeError, TypeError) as error:  # its readers of `!!bool x`, `!!timestamp x`
        raise ValueError("no YAML") from error
