"""The picture of an element of kind `image`, apart from it so that reading a board never
loads one. In the database, as people's pictures: what deletes, restores or backs up the
element does the same with its picture."""

import uuid

from sqlalchemy import ForeignKey, LargeBinary
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models_base import Base, OrgScoped


class BoardImage(OrgScoped, Base):
    """A JPEG without metadata (`core/jpeg.py`). It never changes: another picture is another
    element."""

    __tablename__ = "board_image"

    item_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("board_item.id", ondelete="CASCADE"), primary_key=True
    )
    data: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
