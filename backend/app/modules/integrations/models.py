"""The organisation's integration switches (plan M11 decision 5): `drive_enabled` gives
`drive.connect`, `mail_enabled` gives `mail.connect` to every active person but guests
(`standing.py`), and so does `obsidian_enabled` with `obsidian.connect` (spec
2026-12-25-obsidian). All are off by default, so an update opens nothing: whether post and
files of others reach the system is the organisation's decision. Without a row: off."""

import uuid
from enum import StrEnum

from sqlalchemy import Boolean, ForeignKey, Integer, text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models_base import Base


class Switch(StrEnum):
    """One switch of `integration_setting`, by the purpose it opens."""

    DRIVE = "drive"
    MAIL = "mail"
    OBSIDIAN = "obsidian"

    @property
    def column(self) -> str:
        return f"{self.value}_enabled"


class IntegrationSetting(Base):
    __tablename__ = "integration_setting"

    org_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("organization.id", ondelete="CASCADE"), primary_key=True
    )
    drive_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    mail_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    obsidian_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
