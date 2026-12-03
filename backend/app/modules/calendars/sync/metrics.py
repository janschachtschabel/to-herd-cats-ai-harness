"""Metrics of the calendar sync (plan M10 task 13b, spec 12.3), in the application's
registry: outcomes and counts only, never content."""

from prometheus_client import Counter

from app.core.metrics import REGISTRY

SYNC_ROUNDS = Counter(
    "herd_calendar_sync_rounds",
    "Rounds of linked calendar accounts the worker ran, by provider (google, caldav) and "
    "outcome: synced, failed (the "
    "code is kept on the account; backed off), failing (failed for the fifth time in a "
    "row), needs_reconnect (the provider refused the access), throttled (asked to wait), "
    "busy (the process's import slots were full: due again soon), lost (no longer this "
    "worker's, or maintenance began: nothing more written).",
    ["provider", "outcome"],
    registry=REGISTRY,
)

SYNC_EVENTS = Counter(
    "herd_calendar_sync_events",
    "What sync rounds did with events, by kind: the reconcile decisions of a read "
    "(pull, push, delete_local, delete_remote, conflict_remote_wins, nothing) and of a "
    "send (out_<decision>), conflict_kept (the losing local version kept for its person), "
    "pulled and pushed (written), skipped (a remote event the "
    "import could not take), too_old (ended over a year ago, not stored by a full "
    "read), too_large (a link passed 20,000 events), full_read (an expired token), "
    "copy (a copy of ours, never an event), precondition_failed, new_generation; "
    "CalDAV: href_on_another_host and href_outside (members passed over), "
    "skipped_unreadable_remote (a resource that reads as no series), member_not_asked "
    "(a member the multiget answered unasked), member_unreadable (no 404/410, no ETag "
    "and data), etag_invalid, page_unreadable (the page's parse gave up), "
    "listing_too_large (the listing passed the byte cap: the link turns too_large).",
    ["kind"],
    registry=REGISTRY,
)
