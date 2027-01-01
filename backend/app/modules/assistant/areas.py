"""What the AI chat may do, by area (Jan, 25 Dec 2026: "optionally everything, from mail to
calendar, tickets, tasks, and maybe asking the AI members"). An administrator sets one
mode per area; pure, no SQL.

A mode is nothing of its own in the database: it is written as the assistant's entries
per tool (`agent_tool`), which every run obeys already (`agents/toolbox/policy.py`), and
read back from them. Entries somebody set by hand on single tools read as no mode
(`None`), and stay until the area is set again; entries for external tools (MCP servers)
belong to no area and always stay.

- `off`: no tool of the area.
- `read`: its reading tools; the others blocked.
- `ask`: its writing tools wait for the person's release, proposals go out at once (a
  person decides on them anyway), and so do files for the person's own space (elsewhere
  they ask as a page does: `toolbox/file_target.py`).
- `write`: writing without asking. What the person's rights, a space's policy or a tool's
  own floor (`send_mail`, `invite_external`) demand stays demanded.

`agents` (asking AI members) is off or on: `write`. `ALWAYS` belongs to no area: reading
the chat itself, earlier runs of the person, skills, asking her back, handing in a result.
`NOT_ASSISTANT` (setting up automatic tasks) is never the chat's: it owns none.
Every tool of the catalog stands in exactly one place (`tests/test_assistant_areas.py`)."""

from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum

from app.modules.agents.toolbox.base import Grant
from app.modules.agents.toolbox.policy import ASSISTANT_ONLY


class Area(StrEnum):
    WIKI = "wiki"
    TICKETS = "tickets"
    CALENDAR = "calendar"
    MAIL = "mail"
    DRIVE = "drive"
    CHANNELS = "channels"
    BOARDS = "boards"
    AGENTS = "agents"
    MEMORY = "memory"


class Mode(StrEnum):
    OFF = "off"
    READ = "read"
    ASK = "ask"
    WRITE = "write"


@dataclass(frozen=True, slots=True)
class Tools:
    read: tuple[str, ...] = ()
    propose: tuple[str, ...] = ()
    write: tuple[str, ...] = ()
    modes: tuple[Mode, ...] = tuple(Mode)


AREAS: dict[Area, Tools] = {
    Area.WIKI: Tools(
        read=("search", "read_page", "read_attachment", "list_tree", "list_versions"),
        propose=(
            *("propose_page_change", "propose_new_page", "propose_skill"),
            *("create_document", "create_spreadsheet"),  # `toolbox/file_target.py`
        ),
        write=("update_page", "create_page"),
    ),
    Area.TICKETS: Tools(
        read=("read_ticket", "search_tickets"),
        write=(
            "create_ticket",
            "comment_ticket",
            "set_ticket_status",
            "link_ticket_page",
            "assign_ticket",
        ),
    ),
    Area.CALENDAR: Tools(
        read=("list_calendars", "list_events", "read_event", "find_free_time"),
        propose=("propose_event",),
        write=("create_event", "update_event", "invite_external"),
    ),
    Area.MAIL: Tools(
        read=("search_mail", "read_mail"), propose=("draft_mail",), write=("send_mail",)
    ),
    Area.DRIVE: Tools(
        read=("list_drive_links", "search_drive", "read_drive_file"),
        modes=(Mode.OFF, Mode.READ),
    ),
    Area.CHANNELS: Tools(read=("read_channel",), write=("post_message",)),
    Area.BOARDS: Tools(
        read=("list_boards", "read_board"),
        propose=("suggest_board_notes",),
        modes=(Mode.OFF, Mode.READ, Mode.ASK),
    ),
    Area.AGENTS: Tools(read=("list_agents",), write=("ask_agent",), modes=(Mode.OFF, Mode.WRITE)),
    Area.MEMORY: Tools(write=("update_memory",), modes=(Mode.OFF, Mode.ASK, Mode.WRITE)),
}

ALWAYS = frozenset(
    {"read_conversation", "search_past_runs", "load_skill", "ask_user", "submit_result"}
)

# Offered only where an entry names them (`ToolSpec.explicit`): on is an entry.
_EXPLICIT = ASSISTANT_ONLY

# When an administrator sets the chat up: everything within reach, nothing without asking.
DEFAULTS: dict[Area, Mode] = {
    Area.WIKI: Mode.ASK,
    Area.TICKETS: Mode.ASK,
    Area.CALENDAR: Mode.ASK,
    Area.MAIL: Mode.ASK,
    Area.DRIVE: Mode.READ,
    Area.CHANNELS: Mode.ASK,
    Area.BOARDS: Mode.ASK,
    Area.AGENTS: Mode.WRITE,
    Area.MEMORY: Mode.ASK,
}


def tools_of(area: Area) -> tuple[str, ...]:
    tools = AREAS[area]
    return (*tools.read, *tools.propose, *tools.write)


def _entries(area: Area, mode: Mode) -> dict[str, Grant]:
    tools = AREAS[area]
    if mode == Mode.OFF:
        return dict.fromkeys(tools_of(area), Grant.BLOCK)
    found = {name: Grant.ALLOW for name in tools_of(area) if name in _EXPLICIT}
    if mode == Mode.READ:
        found |= dict.fromkeys((*tools.propose, *tools.write), Grant.BLOCK)
    elif mode == Mode.ASK:
        found |= dict.fromkeys(tools.write, Grant.CONFIRM)
    return found


def entries_of(modes: Mapping[Area, Mode]) -> dict[str, Grant]:
    """The assistant's entries for the areas in `modes`."""
    found: dict[str, Grant] = {}
    for area, mode in modes.items():
        found |= _entries(area, mode)
    return found


def modes_of(entries: Mapping[str, str]) -> dict[Area, Mode | None]:
    """Each area's mode by the stored entries (None: single tools were set by hand)."""
    found: dict[Area, Mode | None] = {}
    for area, tools in AREAS.items():
        stored = {name: Grant(entries[name]) for name in tools_of(area) if name in entries}
        found[area] = next((m for m in tools.modes if _entries(area, m) == stored), None)
    return found


def with_modes(entries: Mapping[str, str], modes: Mapping[Area, Mode]) -> dict[str, str]:
    """`entries` with the areas in `modes` set anew; everything else as it is."""
    renewed = {name for area in modes for name in tools_of(area)}
    kept = {name: policy for name, policy in entries.items() if name not in renewed}
    return kept | {name: grant.value for name, grant in entries_of(modes).items()}
