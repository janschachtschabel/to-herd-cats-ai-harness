"""The demo's load from the administration (plan Schlusspaket Task 3, decisions 4 to 8):
one `demo_load` row per organisation (`uq_demo_load_org`), written by the request that
starts it and by the API process's task that builds it (`runner.py`). It says whether
the demo is there or under way, how far it came (`step`), how it ended (`error_code`,
a code only), the archive of the backup made before it (`archive`, a file name) and
whether agents were made (`agents`). Never a password, a token or a cookie (S1)."""

import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models_base import Base, OrgScoped, UuidPk

MAX_STEP_CHARS = 32
MAX_CODE_CHARS = 64
MAX_ARCHIVE_CHARS = 120  # as `backup_run.archive`


class DemoState(StrEnum):
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"


class DemoAgents(StrEnum):
    MADE = "made"
    SKIPPED = "skipped"


def _one_of(column: str, values: type[StrEnum]) -> CheckConstraint:
    return CheckConstraint(f"{column} IN ({', '.join(repr(v.value) for v in values)})", column)


class DemoLoad(UuidPk, OrgScoped, Base):
    __tablename__ = "demo_load"
    __table_args__ = (
        UniqueConstraint("org_id", name="uq_demo_load_org"),
        _one_of("state", DemoState),
        _one_of("agents", DemoAgents),
    )

    state: Mapped[DemoState] = mapped_column(String(16), nullable=False)
    step: Mapped[str] = mapped_column(String(MAX_STEP_CHARS), nullable=False)
    requested_by: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("app_user.id"), nullable=False
    )
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error_code: Mapped[str | None] = mapped_column(String(MAX_CODE_CHARS))
    archive: Mapped[str | None] = mapped_column(String(MAX_ARCHIVE_CHARS))
    agents: Mapped[DemoAgents | None] = mapped_column(String(16))
