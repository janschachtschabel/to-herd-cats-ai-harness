"""Mail settings (plan M11 decision 26): `HERD_MAIL_*`, each with a default and none
required (never `HERD_AI_`). A part of `Settings` (`config.py` inherits it);
`get_settings()` stays the one source. Task 8 brings the two its reader takes; the
others of decision 26 come with the tasks that read them.
"""

from pydantic import Field
from pydantic_settings import BaseSettings

MIB = 1024 * 1024


class MailSettings(BaseSettings):
    # The largest mail fetched whole (to download an attachment, spooled to a file);
    # a larger one shows its head alone (`mail.too_large`). Also the cap on one
    # attachment the reader writes (`mail/mime_bounded.attachment_bounded`). At most
    # 50 MiB: the largest mail the prepass lets through then fits the child's default
    # CPU limit and its 1 GiB address space (review R8-6, `tests/test_mail_size.py`).
    mail_max_bytes: int = Field(default=25 * MIB, ge=MIB, le=50 * MIB)
    # CPU seconds the reader of one mail may take in its child process
    # (`mail/mime_bounded.py`, besides the prepass's counted caps); beyond it the
    # mail is `mail.too_costly` (API and worker).
    mail_parse_cpu_seconds: int = Field(default=10, ge=1, le=300)
