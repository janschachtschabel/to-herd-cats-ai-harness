"""The remote ids we form before a first send (plan M10 I13, task 16, review M10b-B-1).

- An event of a linked calendar goes under its own id in hex and its generation
  (`CalendarEventLink.remote_id_for`): one link in the installation holds the event.
- A mirror copy goes under an id that names the account as well (`copy_id`): `v` and
  the base32hex of a digest of account and event, then the generation. So neither the
  event's own object nor another person's copy of it can ever hold a copy's id, also
  when several people link one remote calendar (a team calendar). `v` is outside the
  hex digits, so the two forms never meet. Copies stored under the older form keep
  their id; a new generation is formed by this rule (`formed`).
- `owner_mark`: what a copy carries at the provider to say whose it is (Google:
  `extendedProperties.private.herdCopy`), so a write that meets an object under our id
  tells our own lost attempt from someone else's object. A digest, never the ids.
  An object under a copy's id that is not ours is never written over: the copy is
  `Refused` (`ID_TAKEN`), counted, and given up for the round.

All characters are base32hex (`0-9`, `a-v`), as Google's ids; a CalDAV file is named
after the id.
"""

import base64
import hashlib
import uuid

from app.modules.calendars.sync.models import CalendarEventLink

ID_TAKEN = "calendar_sync.copy_id_taken"  # a copy's id held by an object not ours (B-1)
_COPY = b"herd-calendar-copy\x00"
_OWNER = b"herd-calendar-copy-owner\x00"


def _b32hex(data: bytes) -> str:
    return base64.b32hexencode(data).decode().rstrip("=").lower()


def copy_id(account_id: uuid.UUID, event_id: uuid.UUID, generation: int) -> str:
    digest = hashlib.sha256(_COPY + account_id.bytes + event_id.bytes).digest()[:20]
    return f"v{_b32hex(digest)}{generation}"


def owner_mark(account_id: uuid.UUID) -> str:
    return _b32hex(hashlib.sha256(_OWNER + account_id.bytes).digest()[:20])


def formed(known: CalendarEventLink, account_id: uuid.UUID) -> str:
    """The id of `known`'s current generation: a copy made here by the copy rule."""
    if known.copy:
        return copy_id(account_id, known.event_id, known.generation)
    return CalendarEventLink.remote_id_for(known.event_id, known.generation)
