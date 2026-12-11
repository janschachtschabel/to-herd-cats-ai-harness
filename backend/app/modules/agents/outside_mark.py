"""The outside mark (plan M11 decision 20): mail text can be sent by a stranger, unasked.
One rule, here, beside `personal_mark.py`: **a run is marked (`Reads.outside`,
journaled `read.outside`) once a ticket or a message with a `mail_ref`, a message of
the kind `mail`, or a result of `search_mail`/`read_mail` comes into its context, on
any path.** The paths, each with its test (`tests/test_outside_mark.py`):

- `read_mail`, `search_mail` (`toolbox/mail_reading.py`: always, `note`);
- `read_ticket` (the ticket and its parent), the ticket hits of `search`,
  `search_tickets` (also without a text, as a list): `judge_tickets`;
- `read_conversation` and the run's history window (a mail message, a mail a person
  took into the thread by hand): `judge_messages`; the take-up of a run in the thread
  of a ticket from outside (assignment, mention, handover: `take_up.py`);
- `search_past_runs` and an earlier answer an agent wrote (`carried.py`): what a
  marked run said carries the mark on, like the personal one.

Whether something is from a mail `tickets` and `messaging` answer through hooks that
`mail` registers (`mail/outside_hooks.py`, imported here). A reading tool whose result
names tickets or messages asks `mark_tickets` or `mark_messages`
(`tests/test_outside_mark_guard.py` walks the catalog).

From the mark on, `toolbox/policy.watched` treats the run like an event rule's: a
direct write or an outward tool that is `allow` becomes `confirm` (the asking person,
in an automation its owner, releases each call), every external tool's call waits for
a release; proposals (level 2) stay free. The mark never passes within the run (a
replay restores it from the journal). It holds for copies a person took over by hand
too: the text stays a stranger's. The price, accepted: in a space whose team mailbox
feeds tickets, almost every run that looks at tickets is marked."""

import uuid
from collections.abc import Collection

from sqlalchemy.ext.asyncio import AsyncSession

import app.modules.mail.outside_hooks  # noqa: F401 -- registers mail's answers
from app.modules.agents.actor import Reads
from app.modules.messaging.agent_hooks import outside_messages
from app.modules.tickets.agent_hooks import outside_tickets

OUTSIDE_LINE = "(from outside) "  # before a message from a mail in a tool's result
FROM_OUTSIDE = "an e-mail from outside"  # its author in the history's frame


def note(reads: Reads) -> None:
    """The run holds something from outside (journaled by the host with the call)."""
    reads.outside = True


async def mark_tickets(
    session: AsyncSession, org_id: uuid.UUID, reads: Reads, ticket_ids: Collection[uuid.UUID]
) -> set[uuid.UUID]:
    """Marks the run when any of the tickets came from outside; returns those that did."""
    found = await outside_tickets(session, org_id, set(ticket_ids))
    if found:
        note(reads)
    return found


async def mark_messages(
    session: AsyncSession, org_id: uuid.UUID, reads: Reads, message_ids: Collection[uuid.UUID]
) -> set[uuid.UUID]:
    """Marks the run when any of the messages came from outside; returns those that did."""
    found = await outside_messages(session, org_id, set(message_ids))
    if found:
        note(reads)
    return found


async def judge_tickets(
    session: AsyncSession, org_id: uuid.UUID, ticket_ids: Collection[uuid.UUID]
) -> bool:
    """Whether any of the tickets came from outside (a `mail_ref`)."""
    return bool(await outside_tickets(session, org_id, set(ticket_ids)))


async def judge_messages(
    session: AsyncSession, org_id: uuid.UUID, message_ids: Collection[uuid.UUID]
) -> bool:
    """Whether any of the messages came from outside (kind `mail`, or a `mail_ref`)."""
    return bool(await outside_messages(session, org_id, set(message_ids)))


async def messages_from_outside(
    session: AsyncSession, org_id: uuid.UUID, message_ids: Collection[uuid.UUID]
) -> set[uuid.UUID]:
    """Which of the messages came from outside (to show them as such)."""
    return await outside_messages(session, org_id, set(message_ids))
