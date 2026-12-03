"""A Google event's content as the sync engine reads it (plan M10 task 14): pure.

- Texts lose control characters and are cut to decision 5's lengths; visibility
  `private` and `confidential` are private; `transparent` is free.
- Attendees are addresses: a resource is left out, and the entry whose address is the
  account's own (`identity`, her primary calendar's id; review R14-4: never `self`,
  which names the calendar the copy lies on, e.g. a colleague's) is her answer
  (`Content.own`) unless she organises it, never an address. Without an identity
  nobody's entry is her answer.
- `Read.lossy`: something was left out that a send would take away at Google (review
  R14-3): a text cut, an attendee beyond `MAX_ATTENDEES` or one without a readable
  address. Such an event is read-only here (`mapping.to_local`, `writing.put`).
"""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from app.modules.calendars.attendee_models import EMAIL_MAX, fold_address
from app.modules.calendars.ical import lines
from app.modules.calendars.ical.drafts import (
    MAX_ATTENDEES,
    MAX_DESCRIPTION,
    MAX_LOCATION,
    MAX_TITLE,
    AttendeeDraft,
    Content,
    Response,
    Role,
    Status,
    Visibility,
)

type Json = Mapping[str, Any]

MAX_SEQUENCE = 2**31 - 1
RESPONSES: Mapping[str, Response] = {
    "needsAction": Response.NEEDS_ACTION,
    "accepted": Response.ACCEPTED,
    "tentative": Response.TENTATIVE,
    "declined": Response.DECLINED,
}


@dataclass(frozen=True, slots=True)
class Read:
    content: Content
    lossy: bool = False


def word(value: object, limit: int) -> str | None:
    if not isinstance(value, str):
        return None
    found = lines.one_word(value)
    return found if 0 < len(found) <= limit else None


def _text(value: object, limit: int) -> tuple[str, bool]:
    """The text cut to `limit`, and whether it was cut."""
    if not isinstance(value, str):
        return "", False
    cleaned = lines.clean(value)
    return cleaned[:limit], len(cleaned) > limit


def listed(event: Json | None) -> list[Json]:
    found = event.get("attendees") if event is not None else None
    return [a for a in found if isinstance(a, Mapping)] if isinstance(found, list) else []


def is_own(entry: Json, identity: str | None) -> bool:
    """Whether the entry is the account's own (by its address, review R14-4)."""
    email = entry.get("email")
    return (
        identity is not None
        and isinstance(email, str)
        and fold_address(email) == fold_address(identity)
    )


def _attendees(
    event: Json, identity: str | None
) -> tuple[tuple[AttendeeDraft, ...], Response | None, bool]:
    found: list[AttendeeDraft] = []
    own, lossy = None, False
    for entry in listed(event):
        if entry.get("resource") is True:
            continue
        response = RESPONSES.get(str(entry.get("responseStatus")), Response.NEEDS_ACTION)
        if is_own(entry, identity):
            if entry.get("organizer") is not True:
                own = response
            continue
        email = word(entry.get("email"), EMAIL_MAX)
        if email is None or len(found) >= MAX_ATTENDEES:
            lossy = True
            continue
        name = word(entry.get("displayName"), MAX_TITLE)
        role = Role.OPTIONAL if entry.get("optional") is True else Role.REQUIRED
        found.append(AttendeeDraft(email, name, role, response))
    return tuple(found), own, lossy


def content_of(event: Json, identity: str | None) -> Read:
    attendees, own, cut = _attendees(event, identity)
    title, title_cut = _text(event.get("summary"), MAX_TITLE)
    location, location_cut = _text(event.get("location"), MAX_LOCATION)
    description, description_cut = _text(event.get("description"), MAX_DESCRIPTION)
    status = {"tentative": Status.TENTATIVE, "cancelled": Status.CANCELLED}
    sequence = event.get("sequence")
    content = Content(
        title=title,
        location=location,
        description=description,
        status=status.get(str(event.get("status")), Status.CONFIRMED),
        visibility=(
            Visibility.PRIVATE
            if event.get("visibility") in ("private", "confidential")
            else Visibility.DEFAULT
        ),
        busy=event.get("transparency") != "transparent",
        sequence=min(max(sequence, 0), MAX_SEQUENCE) if isinstance(sequence, int) else 0,
        attendees=attendees,
        own=own,
    )
    return Read(content, cut or title_cut or location_cut or description_cut)
