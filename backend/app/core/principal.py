"""Who acts and in which system role.

A principal is whoever can act or be granted something: a person, an AI agent (M5)
or a group. Authorship and memberships store `(type, id)`; ACL logic never
special-cases agents.
"""

import uuid
from dataclasses import dataclass
from enum import StrEnum


class PrincipalType(StrEnum):
    USER = "user"
    AGENT = "agent"
    GROUP = "group"
    # The installation itself, where nobody acts (plan M10 task 8b: a calendar
    # subscription's fetch writes its events): never a member, never granted anything,
    # never passes `can()`; an event it writes is organised by it (`Principal.system`).
    SYSTEM = "system"


# The one system principal's id (as the audit's system actor, `audit/recorder.py`).
SYSTEM_ID = uuid.UUID(int=0)


class SystemRole(StrEnum):
    """A person's organisation-wide role. There is always at least one active owner."""

    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"
    GUEST = "guest"


@dataclass(frozen=True, slots=True)
class Principal:
    type: PrincipalType
    id: uuid.UUID

    @classmethod
    def user(cls, user_id: uuid.UUID) -> "Principal":
        return cls(PrincipalType.USER, user_id)

    @classmethod
    def group(cls, group_id: uuid.UUID) -> "Principal":
        return cls(PrincipalType.GROUP, group_id)

    @classmethod
    def agent(cls, agent_id: uuid.UUID) -> "Principal":
        return cls(PrincipalType.AGENT, agent_id)

    @classmethod
    def system(cls) -> "Principal":
        return cls(PrincipalType.SYSTEM, SYSTEM_ID)

    def __str__(self) -> str:
        """`user:<id>`: the form of the `actor` log field."""
        return f"{self.type}:{self.id}"
