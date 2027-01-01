"""How long the rows of each table stay (plan M9 task 8): one rule per table, and a test
(`tests/test_retention.py`) fails for a table that has none.

- `Keep`: the rows stay until a person, an admin or a cascade from their parent removes
  them; the reason says why nothing removes them on a schedule. Deleting audit, usage
  or run history is the operator's decision (`docs/BACKUP.md`).
- `Upkeep`: the worker's due loop removes rows `after` the time `since` names (for the
  generic expiry upkeep, `EXPIRY`, a column of the table); `by` names the code that
  does it (`module:attribute`, resolved by the test).
- `Cleans`: the module that owns the rows removes them itself; `by` names that code.

The catalogue holds names, never imports: `app.core` knows no module. Code whose
retention is fixed here reads its period from it (`upkeep_after`).
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import timedelta

EXPIRY = "app.worker.upkeep:remove_expired"  # the generic expiry upkeep of the due loop


@dataclass(frozen=True, slots=True)
class Keep:
    reason: str


@dataclass(frozen=True, slots=True)
class Upkeep:
    since: str
    after: timedelta
    by: str


@dataclass(frozen=True, slots=True)
class Cleans:
    by: str
    how: str


type Retention = Keep | Upkeep | Cleans

_CONTENT = "content of the organisation; removed by its people (or the trash) and cascades"
_SETTING = "configuration an admin changes or deletes"
_PROOF = "evidence (spec 12.6); deleting it is the operator's decision (docs/BACKUP.md)"

RETENTION: Mapping[str, Retention] = {
    # Identity and organisation (M1)
    "organization": Keep("the installation's tenant; everything else hangs on it"),
    "app_user": Keep(
        "people are deactivated, never deleted (authorship stays readable); only a"
        " rejected sign-up, never active, is deleted (users/removal_repository.py)"
    ),
    "person_photo": Keep("a person's picture; replaced or removed by them, goes with them"),
    "user_group": Keep(_SETTING),
    "group_member": Keep(_SETTING),
    "space": Keep(_CONTENT),
    "space_member": Keep(_SETTING),
    "audit_log": Keep(_PROOF),
    "user_session": Upkeep("expires_at", timedelta(hours=1), EXPIRY),
    "rate_limit_hit": Upkeep("hit_at", timedelta(minutes=10), EXPIRY),  # the longest window
    # Second factor (M9 task 16)
    "user_totp": Keep("the person's own second factor; gone when they or an admin turn it off"),
    "totp_recovery_code": Cleans(
        "app.modules.totp.repository:TotpRepository",
        "each code is deleted by the statement that accepts it; all go with a new set or TOTP",
    ),
    "sign_in_challenge": Upkeep("expires_at", timedelta(0), EXPIRY),
    "page_watch": Keep("the pages a person watches; ended by them, goes with them or the page"),
    "favorite": Keep("what a person keeps at hand; let go by them, goes with them or its target"),
    # Whiteboards
    "board": Upkeep("deleted_at", timedelta(days=30), EXPIRY),
    "board_item": Upkeep("deleted_at", timedelta(days=30), EXPIRY),
    "board_vote": Keep("goes with what it is about, or cleared by an author"),
    "board_image": Keep("goes with its element"),
    "board_setting": Keep(_SETTING),
    # Wiki (M2, M9)
    "page": Keep(_CONTENT),
    "page_version": Keep("a page's history; goes with its page"),
    "page_collab_state": Keep("one live-editing state per page; goes with its page"),
    "attachment": Keep(_CONTENT),
    "space_files_page": Keep("which page takes a space's loose files; goes with either"),
    "wiki_care": Keep("which agent keeps a space's wiki; goes with either"),
    "attachment_conversion": Keep("a file's conversion to Markdown; goes with its attachment"),
    "embedding_index": Keep(
        "one row per generation of the semantic index; the older is retired when a new one is "
        "ready and deleted in batches by the index loop"
    ),
    "search_chunk": Keep(
        "a chunk of the semantic index; goes with its source (triggers) or its generation"
    ),
    "index_job": Cleans(
        "app.modules.search.index_repository:IndexRepository",
        "a worked job is deleted, a failing one after 24 tries; it ends with source or generation",
    ),
    "tag": Keep(_CONTENT),
    "tagging": Keep("goes with its tag or the tagged page or ticket"),
    "collab_grant": Upkeep("expires_at", timedelta(hours=1), EXPIRY),
    # A collab process that stopped beating an hour ago is gone for good (a running
    # one announces itself every 5 s and comes back by itself after a restore).
    "collab_instance": Upkeep("heartbeat_at", timedelta(hours=1), EXPIRY),
    "collab_page_owner": Keep(
        "one binding per page; goes with its page; kept so that its epoch only rises"
    ),
    "storage_tombstone": Upkeep(
        "buried_at", timedelta(hours=48), "app.core.storage_tombstones:remove_buried"
    ),
    # Messaging (M3)
    "conversation": Keep(_CONTENT),
    "conversation_participant": Keep("who is in a conversation; goes with it"),
    "conversation_read": Keep("one read position per person and conversation"),
    "message": Keep(_CONTENT),
    "message_mention": Keep("goes with its message"),
    "reaction": Keep("goes with its message"),
    # The person's own inbox: read and done are states, nothing deletes a notification
    # but its message, thread, proposal, account or event going; only a calendar
    # reminder's (one per person and occurrence) goes 30 days after its occurrence
    # began (module review M10a, A-6).
    "notification": Upkeep(
        "occurs_at of `event_reminder` rows (every other reason stays)",
        timedelta(days=30),
        "app.modules.calendars.reminder_upkeep:delete_reminders_before",
    ),
    "dm_inspection": Keep(_PROOF),
    "event_outbox": Cleans(
        "app.worker.dispatcher:Dispatcher.cleanup",
        "7 days after dispatch; failed events stay for the operator (`herd_outbox_failed`)",
    ),
    "event_lane": Cleans(
        "app.worker.repository:OutboxRepository.drop_lanes",
        "removed when its handler has had the event; goes with the event",
    ),
    "event_delivery": Cleans(
        "app.worker.repository:OutboxRepository.delete_dispatched_before",
        "goes with its event (cascade)",
    ),
    # Tickets (M4, M4b)
    "work_item": Keep(_CONTENT),
    "ticket_status": Keep(_SETTING),
    "ticket_counter": Keep("one counter per organisation: a ticket number is never reused"),
    "ticket_place": Keep("one row per ticket laid by hand on the board, written over"),
    "ticket_page_link": Keep("goes with its ticket or page"),
    "sprint": Keep(_CONTENT),
    # AI (M5)
    "ai_connection": Keep(_SETTING),
    "ai_org_assignment": Keep(_SETTING),
    "ai_group_assignment": Keep(_SETTING),
    "ai_user_assignment": Keep(_SETTING),
    "ai_budget": Keep(_SETTING),
    "ai_rate_window": Upkeep("window_start", timedelta(hours=1), EXPIRY),
    "usage_record": Keep(_PROOF),
    # Agents (M5, M6)
    "agent": Keep(_SETTING),
    "agent_tool": Keep(_SETTING),
    "agent_skill": Keep(_SETTING),
    "agent_memory": Keep("the agent's memory page reference; goes with agent or space"),
    "run": Keep(_PROOF),
    "run_event": Keep(_PROOF),
    "run_cancel_request": Keep("who stopped a run; goes with the run"),
    "run_question": Keep("part of a run's record; goes with the run"),
    "run_ask": Keep("a question under way; gone once its answer was read, or with the run"),
    "question_reads": Keep("what a chat had read when it asked; goes with the question"),
    "approval": Keep("part of a run's record; goes with the run"),
    "page_proposal": Keep("decided proposals are the record of an agent's edit"),
    "skill": Keep(_CONTENT),
    "skill_version": Keep("a skill's history; goes with its skill"),
    "skill_proposal": Keep("decided proposals are the record of an agent's edit"),
    # Automations (M7)
    "automation": Keep(_SETTING),
    "automation_firing": Upkeep(
        "fired_at",
        timedelta(days=90),
        "app.modules.automations.upkeep_repository:UpkeepRepository.delete_terms_before",
    ),
    "automation_event": Upkeep(
        "the fired_at of the term that took it",
        timedelta(days=7),
        "app.modules.automations.upkeep_repository:UpkeepRepository.delete_events_taken_before",
    ),
    # MCP (M8)
    "access_token": Keep("expired and revoked tokens stay listed: their calls name them"),
    "mcp_call": Upkeep(
        "created_at", timedelta(days=90), "app.modules.mcp_tools.repository:delete_calls_before"
    ),
    "mcp_server": Keep(_SETTING),
    "mcp_server_tool": Keep("a server's approved tools; go with the server"),
    "mcp_setting": Keep(_SETTING),
    "connector": Keep(_SETTING),
    "oauth_client": Keep(_SETTING),
    "oauth_flow": Upkeep("expires_at", timedelta(0), EXPIRY),
    # Operations and sign-in (M9)
    "backup_run": Keep("a row per backup: the history the backup gauges read, ~1 a day"),
    "backup_drive": Keep(
        "one row per organisation: where backup copies go, and the key that opens them"
    ),
    "demo_load": Keep(
        "one row per organisation: whether the demo was loaded (final package); the"
        " backup before it is the way back"
    ),
    "installation_setup": Keep(
        "one row: whether the installation was set up (the wizard); never cleared"
    ),
    "maintenance": Keep("one row per organisation: whether it is in maintenance (M9b)"),
    "oidc_provider": Keep(_SETTING),
    "oidc_flow": Upkeep("expires_at", timedelta(0), EXPIRY),
    "user_identity": Keep("a person's link to a sign-in provider; she or an admin unlinks"),
    # Calendars (M10)
    "calendar": Keep(
        _CONTENT + "; an archived calendar is emptied when archived (its events go at once,"
        " M10c-C-2; a row that raced it goes with the next upkeep, worker/upkeep.py,"
        " RC-M10c-C-1), its row stays: its ended feeds and expired proposals point at it"
    ),
    "calendar_setting": Keep(_SETTING),
    # Drive and mail (M11)
    "integration_setting": Keep(_SETTING),
    "drive_account": Keep(
        "a Drive connection of a person or a space; it goes when disconnected, and with"
        " its person or space (revoked at Google first, `drive/ending.py`)"
    ),
    "drive_link": Keep(
        "a file attached to a page, ticket or space; it goes when detached and with its"
        " target (foreign keys), and outlives its connection as its title"
    ),
    "mailbox": Keep(
        "a mailbox of a person or a space; it goes when disconnected, and with its person"
        " or space (revoked at Google first, `mail/ending.py`)"
    ),
    # A sent or discarded draft goes 30 days after it ended; open, failed and unknown
    # ones stay until their person ends them, or with their mailbox.
    "mail_draft": Upkeep("ended_at", timedelta(days=30), EXPIRY),
    "mail_ref": Keep(
        "a mail taken over as a ticket or a message (task 14); it goes with its ticket or"
        " message (foreign keys) and outlives its mailbox as the bond of the copy"
    ),
    # Each send's attempt (review R13-3): the day's limit counts them; gone after two days.
    "mail_send_attempt": Upkeep("at", timedelta(days=2), EXPIRY),
    # A deleted event stays a tombstone for sync and feeds, then goes; a series takes
    # its overrides along (foreign key, ON DELETE CASCADE). A tombstone whose event link
    # (its own or its series') is not `synced` stays until its deletion is sent or its
    # link goes (worker/upkeep.SPARED, review R13b-11): then it goes at once or by age.
    "calendar_event": Upkeep("deleted_at", timedelta(days=30), EXPIRY),
    "calendar_event_attendee": Keep(
        "an event's invitations and answers; go with the event (also its tombstone's upkeep)"
    ),
    # A revoked feed stays listed for a month (its person sees what she ended), then goes.
    "calendar_feed": Upkeep("revoked_at", timedelta(days=30), EXPIRY),
    "obsidian_connection": Upkeep("revoked_at", timedelta(days=30), EXPIRY),
    "calendar_event_reminder": Keep(
        "a person's reminders of an event, at most three per row; go with the event (also"
        " its tombstone's upkeep) and with the person; the due loop deletes those of"
        " someone who no longer sees the event"
    ),
    "calendar_subscription": Keep(
        _SETTING.replace("an admin", "a moderator") + "; goes with its calendar (cascade)"
    ),
    # Linked calendars (task 13b): a person's accesses and what they mirror.
    "calendar_account": Keep(
        "a person's link to a calendar provider; she disconnects it, it goes with her and"
        " with its connector (cascade)"
    ),
    "calendar_link": Keep("a remote calendar mirrored into one calendar; goes with both"),
    "calendar_event_link": Keep(
        "an event's remote object, with a CalDAV resource's text as last read or written"
        " (`remote_text`: content, at most 256 KiB, 32 MiB a link); goes with the event"
        " (also its tombstone's upkeep) and with its link, the text never apart from it"
    ),
    # The local version that lost against a remote change, kept read-only for a month.
    "calendar_sync_conflict": Upkeep("created_at", timedelta(days=30), EXPIRY),
    # A copy's remote object to delete (task 16, review R16-1): a round of its account
    # deletes the row once the deletion is sent; one no round reached in 30 days goes.
    "calendar_remote_deletion": Upkeep("created_at", timedelta(days=30), EXPIRY),
    # An agent's event proposal (task 19): open ones expire after 14 days; every row,
    # decided or not, goes 30 days after it expired.
    "calendar_event_proposal": Upkeep("expires_at", timedelta(days=30), EXPIRY),
}


def upkeep_after(table: str) -> timedelta:
    """The period after which the due loop removes `table`'s rows."""
    rule = RETENTION[table]
    if not isinstance(rule, Upkeep):
        raise TypeError(f"{table} has no upkeep rule")
    return rule.after
