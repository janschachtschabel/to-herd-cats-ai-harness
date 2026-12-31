import uuid
from datetime import datetime

from pydantic import BaseModel

from app.modules.wiki.conversion_models import AttachmentConversion, ConversionState
from app.modules.wiki.models import Attachment
from app.modules.wiki.schemas import PrincipalRef


class ConversionOut(BaseModel):
    """A file's conversion to Markdown (plan M5 rest, decision 8), never its text:
    `queued`, `done` (`truncated`: cut at the page's length) or `failed` (`error_code`:
    `conversion.too_large|too_costly|empty|protected|unavailable|error`);
    `converted_at`: when it was done or failed. `version` guards "Neu umwandeln"."""

    state: ConversionState
    error_code: str | None
    truncated: bool
    converted_at: datetime | None
    version: int

    @classmethod
    def of(cls, row: AttachmentConversion) -> "ConversionOut":
        return cls(
            state=row.state,
            error_code=row.error_code,
            truncated=row.truncated,
            converted_at=row.converted_at,
            version=row.version,
        )


class AttachmentOut(BaseModel):
    """`url` downloads it (`?inline=1` shows raster images in the page). `mime` is what
    the content is, whatever the upload declared. `no_ai`: locked for AI (spec 11);
    `version` guards that lock."""

    id: uuid.UUID
    page_id: uuid.UUID
    filename: str
    mime: str
    size: int
    sha256: str
    uploaded_by: PrincipalRef
    created_at: datetime
    url: str
    no_ai: bool
    version: int
    conversion: ConversionOut | None

    @classmethod
    def of(
        cls, attachment: Attachment, conversion: AttachmentConversion | None = None
    ) -> "AttachmentOut":
        return cls(
            id=attachment.id,
            page_id=attachment.page_id,
            filename=attachment.filename,
            mime=attachment.mime,
            size=attachment.size,
            sha256=attachment.sha256,
            uploaded_by=PrincipalRef(
                type=attachment.uploaded_by_type, id=attachment.uploaded_by_id
            ),
            created_at=attachment.created_at,
            url=f"/api/attachments/{attachment.id}",
            no_ai=attachment.no_ai,
            version=attachment.version,
            conversion=None if conversion is None else ConversionOut.of(conversion),
        )
