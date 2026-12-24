import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models_base import Base, OrgScoped, UuidPk
from app.core.principal import SystemRole

TIME_ZONE_MAX = 64
NAME_MAX = 120
POSITION_MAX = 120
INTRODUCTION_MAX = 2000
PHOTO_TAG_CHARS = 16


class User(UuidPk, OrgScoped, Base):
    """A person. `app_user`, because `user` is a reserved word in PostgreSQL."""

    __tablename__ = "app_user"
    __table_args__ = (
        UniqueConstraint("org_id", "email"),
        # Awaiting approval is a kind of inactive: every "active only" filter keeps the
        # person out without knowing about approvals.
        CheckConstraint(
            "awaiting_approval_since IS NULL OR NOT is_active", name="awaiting_inactive"
        ),
        Index(
            "ix_app_user_org_id_awaiting",
            "org_id",
            "id",
            postgresql_where=text("awaiting_approval_since IS NOT NULL"),
        ),
    )

    email: Mapped[str] = mapped_column(String(254), nullable=False)  # stored lower-case
    name: Mapped[str] = mapped_column(String(NAME_MAX), nullable=False)
    password_hash: Mapped[str | None] = mapped_column(String(255))
    system_role: Mapped[SystemRole] = mapped_column(
        String(16), default=SystemRole.MEMBER, nullable=False
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    locale: Mapped[str] = mapped_column(String(8), default="de", nullable=False)
    # The person's own IANA zone, or none (plan M10 decision 9): the free-slot search's
    # working hours and the days of her all-day busy times (`calendars/freebusy.py`).
    time_zone: Mapped[str | None] = mapped_column(String(TIME_ZONE_MAX))
    # How the person presents themselves to the team (`modules/people`); their own to
    # change. `photo_tag`: the picture's tag (`users/photos.py`), none without a picture.
    position: Mapped[str] = mapped_column(
        String(POSITION_MAX), default="", server_default="", nullable=False
    )
    introduction: Mapped[str] = mapped_column(
        String(INTRODUCTION_MAX), default="", server_default="", nullable=False
    )
    photo_tag: Mapped[str | None] = mapped_column(String(PHOTO_TAG_CHARS))
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Self-registered through OIDC and not yet approved or rejected by an admin (Jan's
    # answer J2: nobody gets in without approval); always with `is_active` false.
    awaiting_approval_since: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Bumped by every administrative change; a PATCH names the version it read (409).
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)


class PersonPhoto(OrgScoped, Base):
    """A person's picture: a small JPEG without metadata (`users/photo.py`), apart from
    the person so that reading people never loads it."""

    __tablename__ = "person_photo"

    user_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("app_user.id", ondelete="CASCADE"), primary_key=True
    )
    data: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
