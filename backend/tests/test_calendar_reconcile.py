"""The decision per event (plan M10 decision 14, task 13b): every combination of
absent, unchanged, changed and deleted on both sides, with and without a reconciled
base, has one fixed action."""

import pytest

from app.modules.calendars.sync.reconcile import Action, Base, Local, Remote, decide

H0, H1, H2 = b"0" * 32, b"1" * 32, b"2" * 32
E0, E1 = "e0", "e1"

LOCAL = {
    "absent": None,
    "same": Local(H0),
    "changed": Local(H1),
    "deleted": Local(None, deleted=True),
}
REMOTE = {
    "absent": None,
    "same": Remote(E0, H0),
    "rewritten": Remote(E1, H0),  # a new ETag over the same content
    "changed": Remote(E1, H2),
    "as_local": Remote(E1, H1),  # changed to what the local side holds too
    "deleted": Remote(None, None, deleted=True),
}
COLUMNS = ("absent", "same", "rewritten", "changed", "as_local", "deleted")

P, U, DL, DR, C, N = (
    Action.PULL,
    Action.PUSH,
    Action.DELETE_LOCAL,
    Action.DELETE_REMOTE,
    Action.CONFLICT_REMOTE_WINS,
    Action.NOTHING,
)

# rows: local; columns: remote, in COLUMNS' order
WITH_BASE = {
    "absent": (DR, DR, DR, DR, DR, N),
    "same": (N, N, N, P, P, DL),
    "changed": (U, U, U, C, N, C),
    "deleted": (DR, DR, DR, DR, DR, N),
}
WITHOUT_BASE = {
    "absent": (N, P, P, P, P, N),
    "same": (U, N, N, C, C, U),
    "changed": (U, C, C, C, N, U),
    "deleted": (N, DR, DR, DR, DR, N),
}

CASES = [
    (based, local, remote, table[local][i])
    for based, table in ((True, WITH_BASE), (False, WITHOUT_BASE))
    for local in LOCAL
    for i, remote in enumerate(COLUMNS)
]


@pytest.mark.parametrize(("based", "local", "remote", "expected"), CASES)
def test_reconcile_matrix(based: bool, local: str, remote: str, expected: Action) -> None:
    base = Base(H0, E0) if based else None
    assert decide(base, LOCAL[local], REMOTE[remote]) is expected


def test_a_remote_without_a_hash_is_judged_by_its_etag() -> None:
    base = Base(H0, E0)
    assert decide(base, Local(H0), Remote(E0, None)) is Action.NOTHING
    assert decide(base, Local(H0), Remote(E1, None)) is Action.PULL
    assert decide(base, Local(H1), Remote(E1, None)) is Action.CONFLICT_REMOTE_WINS
    assert decide(None, Local(H0), Remote(E1, None)) is Action.CONFLICT_REMOTE_WINS


def test_the_base_etag_again_is_no_remote_change_whatever_its_hash() -> None:
    """Review R13b-5: the ETag decides first; the hash only where it differs."""
    base = Base(H0, E0)
    assert decide(base, Local(H0), Remote(E0, H2)) is Action.NOTHING
    assert decide(base, Local(H1), Remote(E0, H2)) is Action.PUSH
    assert decide(Base(H0, None), Local(H0), Remote(None, H2)) is Action.PULL
