"""The decision for one event (plan M10 decision 14): pure.

Three states are compared: the one last reconciled (`Base`: the content hash and ETag
kept on its `calendar_event_link`), the local one (`Local`: the hash of the event now,
or deleted) and the remote one (`Remote`: what the provider reported, or None when it
reported nothing about it).

- "Changed locally" means the hash differs, never the `version` (M5): a reminder or
  an answer of someone of the system changes no hash and causes nothing.
- "Changed remotely" is judged by the ETag first (decision 14): the base's ETag
  again is never a change, whatever hash the remote state has (a server that stores
  what it was sent in its own form echoes another hash under the very ETag the send
  got back, review R13b-5). Only when the ETag differs or is missing does the hash
  decide: a new ETag over the same content (a server that rewrote the object) is no
  change; a provider that could not give a hash is judged by its ETag alone.
- Only remote changed: `PULL`; only local changed: `PUSH`; **both changed: the remote
  state wins** (`CONFLICT_REMOTE_WINS`, the local one is kept as a conflict) unless
  both arrived at the same content. Deleted remotely and changed locally is a conflict
  too (the event goes, its version is kept); deleted locally and changed remotely:
  the deletion stands (`DELETE_REMOTE`).
- Never reconciled (`base` None): a remote object alone is pulled, a local event alone
  pushed; both present (a send whose answer was lost, read back) are the same when
  their hashes are, else the remote one wins as a conflict.
"""

from dataclasses import dataclass
from enum import StrEnum


class Action(StrEnum):
    PULL = "pull"
    PUSH = "push"
    DELETE_LOCAL = "delete_local"
    DELETE_REMOTE = "delete_remote"
    CONFLICT_REMOTE_WINS = "conflict_remote_wins"
    NOTHING = "nothing"


@dataclass(frozen=True, slots=True)
class Base:
    content_hash: bytes
    etag: str | None


@dataclass(frozen=True, slots=True)
class Local:
    content_hash: bytes | None  # None once deleted
    deleted: bool = False


@dataclass(frozen=True, slots=True)
class Remote:
    etag: str | None
    content_hash: bytes | None
    deleted: bool = False


def _gone(local: Local | None) -> bool:
    return local is None or local.deleted


def _remote_changed(base: Base, remote: Remote) -> bool:
    if base.etag is not None and remote.etag == base.etag:
        return False
    if remote.content_hash is not None:
        return remote.content_hash != base.content_hash
    return remote.etag != base.etag


def _unseen(local: Local | None, remote: Remote | None) -> Action:
    """Never reconciled."""
    if remote is None or remote.deleted:
        return Action.NOTHING if _gone(local) else Action.PUSH
    if local is None:
        return Action.PULL
    if local.deleted:
        return Action.DELETE_REMOTE
    same = remote.content_hash is not None and remote.content_hash == local.content_hash
    return Action.NOTHING if same else Action.CONFLICT_REMOTE_WINS


def decide(base: Base | None, local: Local | None, remote: Remote | None) -> Action:
    if base is None:
        return _unseen(local, remote)
    gone = _gone(local)
    changed_here = gone or (local is not None and local.content_hash != base.content_hash)
    if remote is not None and remote.deleted:
        if gone:
            return Action.NOTHING
        return Action.CONFLICT_REMOTE_WINS if changed_here else Action.DELETE_LOCAL
    if gone:
        return Action.DELETE_REMOTE
    if remote is None or not _remote_changed(base, remote):
        return Action.PUSH if changed_here else Action.NOTHING
    if not changed_here:
        return Action.PULL
    assert local is not None
    if remote.content_hash is not None and remote.content_hash == local.content_hash:
        return Action.NOTHING
    return Action.CONFLICT_REMOTE_WINS
