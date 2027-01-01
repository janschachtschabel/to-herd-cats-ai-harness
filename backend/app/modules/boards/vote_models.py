"""Votes and reactions on what lies on a board: one row per person, element and symbol."""

import uuid
from dataclasses import dataclass
from enum import StrEnum

from sqlalchemy import CheckConstraint, ForeignKey, Index, String
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models_base import Base, OrgScoped


class VoteSymbol(StrEnum):
    UP = "up"
    DOWN = "down"
    STAR = "star"
    HEART = "heart"
    SMILE = "smile"
    PARTY = "party"
    THINK = "think"
    SURPRISED = "surprised"


# For and against at once is no vote: the later one takes the other's place.
OPPOSITE = {VoteSymbol.UP: VoteSymbol.DOWN, VoteSymbol.DOWN: VoteSymbol.UP}


class BoardVote(OrgScoped, Base):
    """Goes with its element. A vote raises the element's `revision`, so that everyone sees
    it, never its `version`: whoever is writing in it is not in conflict with a vote."""

    __tablename__ = "board_vote"
    __table_args__ = (
        CheckConstraint(
            "symbol IN (" + ", ".join(f"'{s.value}'" for s in VoteSymbol) + ")", name="symbol"
        ),
        Index("ix_board_vote_user_id", "user_id"),
    )

    item_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("board_item.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("app_user.id", ondelete="CASCADE"), primary_key=True
    )
    symbol: Mapped[VoteSymbol] = mapped_column(String(16), primary_key=True)


@dataclass(frozen=True, slots=True)
class Counted:
    symbol: VoteSymbol
    count: int
    mine: bool
