"""What the routes of linked calendars take and give (plan M10 task 13c): never a
secret (the app password goes in once, `enc:`, and never comes back), never text of a
provider's answer (codes only)."""

import uuid
from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr, model_validator

from app.modules.calendars.sync.conflict_models import CalendarSyncConflict
from app.modules.calendars.sync.models import REMOTE_ID_MAX, CalendarAccount, LinkMode, LinkStatus

Origin = Annotated[str, Field(min_length=1, max_length=300)]
Username = Annotated[str, Field(min_length=1, max_length=256)]
Password = Annotated[SecretStr, Field(min_length=1, max_length=1024)]
MAX_ORIGINS = 3


class AccountCreate(BaseModel):
    """A new access to an external calendar (`calendar.sync`).

    - `caldav`: `origins` the person confirmed (1 to 3 bare `https://` origins, the
      first the server's, as `POST /api/calendar/accounts/caldav/discovery` found it;
      422 `connector.origin_invalid`, `calendar_sync.origin_private` for a private
      address and `calendar_sync.origin_not_https` for plain `http://` unless
      `HERD_CALENDAR_ALLOWED_HOSTS` names the host), `username` (no `:`, 422
      `calendar_sync.username_invalid`) and `password` (an app password, stored `enc:`,
      never shown again). The server is asked first, with these alone: calendars on an
      origin not among `origins` 409 `calendar_sync.caldav_other_host` with
      `details.hosts` (confirm them and send again), no `sync-collection` 422
      `calendar_sync.caldav_no_sync_collection`, a refused password 422
      `calendar_sync.not_authorized`, a server that fails 502. The account is synced at
      once.
    - `google`: `oauth_client_id`, a calendar app of the organisation (422
      `connector.oauth_client_invalid`). The account waits (`needs_reconnect`) until
      the person's consent: `POST /api/calendar/accounts/{id}/authorize`."""

    model_config = ConfigDict(extra="forbid")

    provider: Literal["caldav", "google"]
    origins: Annotated[list[Origin], Field(max_length=MAX_ORIGINS)] = []
    username: Username | None = None
    password: Password | None = None
    oauth_client_id: uuid.UUID | None = None

    @model_validator(mode="after")
    def _of_its_provider(self) -> "AccountCreate":
        caldav = (self.origins, self.username, self.password)
        if self.provider == "caldav":
            if not all(caldav) or self.oauth_client_id is not None:
                raise ValueError("caldav takes origins, username and password")
        elif any(caldav) or self.oauth_client_id is None:
            raise ValueError("google takes oauth_client_id alone")
        return self


class CalDavDiscoveryIn(BaseModel):
    """A CalDAV server's address as the person gives it (`https://`, or plain `http://`
    for a host the operator lists)."""

    model_config = ConfigDict(extra="forbid")

    url: Annotated[str, Field(min_length=1, max_length=2048)]


class CalDavDiscoveryOut(BaseModel):
    """The origin the address leads to (found without any credentials, following at
    most three redirects): shown to the person, who confirms it as the first of the
    account's `origins` before her password is sent. `redirects`: how many led there."""

    origin: str
    redirects: int


class AccessIn(BaseModel):
    """A CalDAV account's new app password (`calendar.sync`): a refused account
    (`needs_reconnect`) is synced again at once. `version`: the account's."""

    model_config = ConfigDict(extra="forbid")

    username: Username
    password: Password
    version: int


class AccountUpdate(BaseModel):
    """Her own pause at the account's `version`: `paused` true pauses it until she
    resumes it (the switch and her standing never do; works while the switch is off),
    false resumes it (`calendar.sync`). A refused account is not paused (409
    `calendar_sync.not_syncing`)."""

    model_config = ConfigDict(extra="forbid")

    paused: bool
    version: int


class CopyTargetIn(BaseModel):
    """Where the copies of her events go (decision 15): a `two_way` link of this
    account (`calendar.sync`), or null for none (works while the switch is off), at the
    account's `version` (409 `calendar_sync.account_version_conflict`). Another link is
    422 `calendar_sync.copy_target_invalid`, one not `two_way` 409
    `calendar_sync.copy_target_not_two_way`. The account is synced at once: copies go
    to the new target and leave the old one."""

    model_config = ConfigDict(extra="forbid")

    link_id: uuid.UUID | None
    version: int


class AccountOut(BaseModel):
    """`state`: `active`, `failing` (five failures in a row, still tried, at the longest
    backoff), `needs_reconnect` (the provider refused the access, or its app moved:
    connect again; a new Google account waits so for its consent), `paused` (the
    organisation's switch is off, or its person cannot sync now, or she paused it:
    `last_code` `calendar_sync.paused_by_person`). `origins`: where the
    access is sent. `last_code`: why the last round failed (`calendar_sync.*`, never
    text of an answer), or her pause. `next_sync_at`: when it is due. `copy_link_id`:
    the link the copies of her events go to (null: none; `PUT …/copy-target`).
    `app_name`: the calendar app a Google account connects through (null for CalDAV;
    review R17-10)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    provider: str
    state: str
    origins: list[str]
    failures: int
    last_code: str | None
    next_sync_at: datetime
    copy_link_id: uuid.UUID | None
    app_name: str | None
    version: int

    @classmethod
    def of(cls, row: CalendarAccount, app_name: str | None) -> "AccountOut":
        return cls(
            id=row.id,
            provider=row.provider,
            state=row.state,
            origins=list(row.origins),
            failures=row.failures,
            last_code=row.last_code,
            next_sync_at=row.next_sync_at,
            copy_link_id=row.copy_link_id,
            app_name=app_name,
            version=row.version,
        )


class CalendarAppOut(BaseModel):
    """A calendar app of the organisation to connect a Google account through
    (`AccountCreate.oauth_client_id`): its id and name, nothing else."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str


class RemoteCalendarOut(BaseModel):
    """A calendar of the account at its provider. `writable`: whether the provider
    lets it be written (else it is linked `read_only` or `busy_only`); `link_id`: its
    link, if linked."""

    remote_id: str
    name: str
    writable: bool
    time_zone: str | None
    link_id: uuid.UUID | None


class LinkCreate(BaseModel):
    """Mirror a remote calendar into a new `external` calendar of one's personal space
    (counts toward its 20 calendars). A remote calendar the provider lets be read only
    is linked `read_only` when `two_way` is asked."""

    model_config = ConfigDict(extra="forbid")

    remote_id: Annotated[str, Field(min_length=1, max_length=REMOTE_ID_MAX)]
    mode: LinkMode = LinkMode.TWO_WAY


class LinkModeIn(BaseModel):
    """A new mode at the link's `version` (409 `calendar_sync.link_version_conflict`).
    A change to or from `busy_only` empties the calendar and reads it anew."""

    model_config = ConfigDict(extra="forbid")

    mode: LinkMode
    version: int


class LinkOut(BaseModel):
    """`state`: `ok`, or `too_large` (over 20,000 events: kept as it is, no longer
    read). `held_back`: changes made here that are not sent because the provider holds
    a state of them this system did not take (sent again once a read takes it)."""

    id: uuid.UUID
    account_id: uuid.UUID
    calendar_id: uuid.UUID
    remote_id: str
    mode: LinkMode
    state: LinkStatus
    held_back: int
    version: int


class ConflictOut(BaseModel):
    """A local version that lost against the provider's (decision 14), kept read-only
    for 30 days: `kept` is the event as it stood here (its times, rule, title, place,
    text, status, visibility, busy and outside addresses, and those of its overrides
    by their recurrence ids). `event_id`: the event that took the remote state (null
    once the provider deleted it: `remote_deleted`)."""

    id: uuid.UUID
    account_id: uuid.UUID
    event_id: uuid.UUID | None
    remote_deleted: bool
    kept: dict[str, Any]
    created_at: datetime

    @classmethod
    def of(cls, row: CalendarSyncConflict) -> "ConflictOut":
        return cls(
            id=row.id,
            account_id=row.account_id,
            event_id=row.event_id,
            remote_deleted=row.remote_deleted,
            kept=row.kept,
            created_at=row.created_at,
        )
