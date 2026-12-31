"""The demo's parts in the order `build.seed` builds them, what each needs and which a
request builds (`built_parts`); `build` re-exports them. And the team space's name."""

from app.demo.api import Locale

SPACE: dict[Locale, str] = {"de": "Team Nord", "en": "Team North"}

# The parts in the order they are built; each needs the parts `NEEDS` names (built
# before it): messages hang on a page, tickets link a page and a channel, the agents
# read pages, the automations post into channels, Drive links the epic, and the company goes on with
# what the pages, messages, tickets, sprints and the calendar began.
PARTS = (
    "pages",
    "messaging",
    "tickets",
    "sprints",
    "boards",
    "ai",
    "automations",
    "mcp",
    "oidc",
    "calendar",
    "drive",
    "mail",
    "company",
    "totp",
)
ALL_PARTS = frozenset(PARTS)
NEEDS: dict[str, frozenset[str]] = {
    "messaging": frozenset({"pages"}),
    "tickets": frozenset({"pages", "messaging"}),
    "sprints": frozenset({"tickets"}),
    "ai": frozenset({"pages"}),
    "automations": frozenset({"ai", "messaging", "tickets"}),
    "drive": frozenset({"tickets"}),
    "company": frozenset({"pages", "messaging", "tickets", "sprints", "calendar"}),
}


def built_parts(parts: frozenset[str]) -> frozenset[str]:
    """The parts `seed` builds of those asked for: each only with every part it needs
    (`ValueError` for a name not in `PARTS`)."""
    unknown = parts - ALL_PARTS
    if unknown:
        raise ValueError(f"unknown demo part: {', '.join(sorted(unknown))}")
    built: set[str] = set()
    for part in PARTS:
        if part in parts and NEEDS.get(part, frozenset()) <= built:
            built.add(part)
    return frozenset(built)
