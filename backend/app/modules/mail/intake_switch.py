"""A team mailbox's intake switched on or off (plan M11 decision 17, task 15b), in
`PATCH /api/mailboxes/{id}` (`mail.moderate`, `mailbox_changes.update`).

- On: only a space's mailbox (a person's: 422 `mailbox.intake_team_only`).
  `intake_since` is now: nothing that arrived before is taken (no back-filling); the
  cursor is forgotten, so the first poll reads from `intake_since`; failures and a
  stuck mail are forgotten; due now, never before the provider's wait (`not_before`).
- Off: no longer polled; what it made stays.

`moved(box)`: a new IMAP host, port or user name (`mailbox_changes.update`, review M11b
MB-5) is another inbox: the cursor, stuck and skipped mail are forgotten and, while the
intake is on, it reads from the move on (`intake_since` now), as switching it on does;
else a new server with the same UIDVALIDITY would hand every UID above the old cursor
over, whatever its age.

`due_again(box, now)`: what a moderator's change or a successful "Prüfen" leaves for
the next poll: now, never before `not_before`, and no lease (`changed`: every change
that raises `version` lets the lease go). The time comes from `CLOCK` (tests set it)."""

from datetime import datetime

from app.core.clock import SYSTEM_CLOCK, Clock
from app.core.errors import ValidationFailed
from app.modules.mail.models import Mailbox

CLOCK: Clock = SYSTEM_CLOCK
TEAM_ONLY = "mailbox.intake_team_only"


def due_again(box: Mailbox, now: datetime) -> None:
    if box.intake:
        box.next_poll_at = now if box.not_before is None else max(now, box.not_before)
    changed(box)


def changed(box: Mailbox) -> None:
    """A moderator's change raised the row's `version`: a poll begun before writes
    nothing more, and its lease goes, so a worker that died holding it keeps nothing
    from the next claim (review R15b-9, as the calendar's `changing.changed`)."""
    box.leased_until = None


def switch(box: Mailbox, on: bool) -> bool:
    """Whether the switch changed."""
    if on == box.intake:
        return False
    if on and box.space_id is None:
        raise ValidationFailed(code=TEAM_ONLY)
    now = CLOCK.now()
    box.intake = on
    if on:
        _from(box, now)
        box.failures = 0
        due_again(box, now)
    else:
        box.next_poll_at = None
    return True


def moved(box: Mailbox) -> None:
    now = CLOCK.now()
    if box.intake:
        _from(box, now)
    else:
        _forget(box)
    due_again(box, now)


def _from(box: Mailbox, now: datetime) -> None:
    box.intake_since = now
    _forget(box)


def _forget(box: Mailbox) -> None:
    box.poll_cursor = None
    box.last_polled_at = None
    box.stuck_remote_id, box.stuck_tries = None, 0
    box.poll_skipped = []


def checked(box: Mailbox) -> None:
    """A successful "Prüfen" (`mailbox_changes.check`): the failures in a row are
    forgotten and the intake due again (never before `not_before`)."""
    box.failures = 0
    due_again(box, CLOCK.now())
