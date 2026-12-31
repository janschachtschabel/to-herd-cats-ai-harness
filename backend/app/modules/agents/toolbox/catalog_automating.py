"""The catalog's tools for automatic tasks (`automation_tools.py`)."""

from app.modules.agents.toolbox import automation_args, automation_tools
from app.modules.agents.toolbox.base import Effect, Grant, ToolSpec

AUTOMATING: tuple[ToolSpec, ...] = (
    ToolSpec(
        "list_automations",
        "List the person's automatic tasks with you, the time now, her time zone, and the "
        "spaces and channels (with ids) a new one may listen to. Only in the direct "
        "messages alone with her.",
        automation_args.ListAutomationsArgs,
        automation_tools.list_automations,
        1,
    ),
    ToolSpec(
        "create_automation",
        "Set up an automatic task for the person, when she asks for one or your "
        "instructions say when you shall work by yourself: once (at), recurring (cron), "
        "heartbeat (a check every interval_minutes) or event (something new in a space: "
        "tickets, pages, files, calendar, mail tickets, messages in channels). "
        "`instruction` says what you do each time, complete in itself. Call "
        "list_automations first: for ids and to make none twice. She releases each one. "
        "Her own mailbox wakes nobody: use a heartbeat that calls search_mail without a "
        "query. Only in the direct messages alone with her.",
        automation_args.CreateAutomationArgs,
        automation_tools.create_automation,
        2,
        Effect.WRITE,
        automation_tools.automation_subjects,
        floor=Grant.CONFIRM,
    ),
)
