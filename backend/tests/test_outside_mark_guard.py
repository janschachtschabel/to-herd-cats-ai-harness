"""Plan M11 task 18, decision 20: a guard over the catalog, as
`test_agent_calendar_sight_only.py` guards the calendar's sight. Every tool is either
one whose result may carry a ticket's or a message's words (or a mail's) and then asks
the outside mark (`agents/outside_mark.py`), or one named here with why its result
carries none. A future list or board tool that shows tickets fails here until it is
placed."""

import inspect

from app.modules.agents.toolbox.catalog import CATALOG

MARKS = {  # their results show tickets, messages or mail
    "search",
    "read_ticket",
    "search_tickets",
    "read_conversation",
    "read_channel",
    "search_past_runs",
    "search_mail",
    "read_mail",
    "ask_agent",  # another agent's answer, which may rest on them
}
# Asked where the answer is given, or the messages are shown, beside the tool.
IN_A_HELPER = {"ask_agent", "read_channel", "read_conversation"}
CARRIES_NONE = {  # why their results show no ticket's or message's words
    "list_automations": "the asking person's own tasks, names of spaces and channels",
    "create_automation": "a confirmation of the task it set up",
    "read_page": "a page's text; it names no ticket (no tickets of a page are shown)",
    "read_attachment": "a file's converted text (as a page's)",
    "list_boards": "whiteboards' titles",
    "read_board": "what stands on a whiteboard",
    "list_tree": "page titles and paths",
    "list_versions": "a page's versions",
    "list_calendars": "calendars",
    "list_events": "events",
    "read_event": "one event",
    "find_free_time": "free slots",
    "list_drive_links": "Drive links' titles (a ticket only as the target the run named)",
    "search_drive": "Drive files",
    "read_drive_file": "a Drive file's text",
    "load_skill": "a skill",
    "list_agents": "names and introductions of agents",
    "ask_user": "the asker's own answer",
    "submit_result": "the run's own result",
    "propose_page_change": "the run's own proposal",
    "propose_new_page": "the run's own proposal",
    "propose_skill": "the run's own proposal",
    "propose_event": "the run's own proposal",
    "update_memory": "the run's own memory page",
    "comment_ticket": "a confirmation of its own comment",
    "set_ticket_status": "a confirmation of its own change",
    "create_ticket": "the key of its own ticket",
    "suggest_board_notes": "a confirmation of its own notes",
    "link_ticket_page": "a confirmation of its own link",
    "update_page": "a confirmation of its own change",
    "create_page": "a confirmation of its own page",
    "create_document": "a confirmation and the link of its own file",
    "create_spreadsheet": "a confirmation and the link of its own file",
    "assign_ticket": "a confirmation of its own change",
    "post_message": "a confirmation of its own message",
    "create_event": "its own event",
    "update_event": "its own change",
    "invite_external": "its own invitation",
    "draft_mail": "the id of its own draft, or the ids and labels of mailboxes",
    "send_mail": "the outcome of its own send",
}


def _source(name: str) -> str:
    spec = CATALOG[name]
    if spec.outside is not None:  # its record's module (the helpers it shares)
        return inspect.getsource(inspect.getmodule(spec.outside.record))  # type: ignore[arg-type]
    if name in IN_A_HELPER:
        return inspect.getsource(inspect.getmodule(spec.run))  # type: ignore[arg-type]
    return inspect.getsource(spec.run)


def test_every_reading_tool_that_names_tickets_or_messages_asks_the_outside_mark() -> None:
    assert not MARKS & set(CARRIES_NONE)
    assert set(CATALOG) == MARKS | set(CARRIES_NONE), "place the new tool here"
    for name in MARKS:
        source = _source(name)
        assert "outside_mark" in source or "reads.outside" in source, name
