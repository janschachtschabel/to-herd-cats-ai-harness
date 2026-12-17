"""The installation's one setup row (plan Einrichtungsassistent, decisions 2 to 4).

`nonce`: what the setup code is derived from with `HERD_SECRET_KEY`
(`setup/code.py`); the code itself is stored nowhere. `completed_at`: once set, the
wizard is closed for good; nothing clears it. The row belongs to the installation
before any organisation exists, so it carries no `org_id` (like `rate_limit_hit`)."""

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, LargeBinary, SmallInteger
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models_base import Base

NONCE_BYTES = 16
ROW_ID = 1


class InstallationSetup(Base):
    __tablename__ = "installation_setup"
    __table_args__ = (
        CheckConstraint("id = 1", name="one_row"),
        CheckConstraint("octet_length(nonce) = 16", name="nonce_length"),
    )

    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True, autoincrement=False)
    nonce: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
