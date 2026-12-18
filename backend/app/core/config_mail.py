"""Mail settings (plan M11 decision 26): `HERD_MAIL_*`, each with a default and none
required (never `HERD_AI_`). A part of `Settings` (`config.py` inherits it);
`get_settings()` stays the one source. Task 8 brings the two its reader takes, Task 9a
the allowance of the TCP egress, Task 12 the budget a mail is shown from; the others of
decision 26 come with the tasks that read them.
"""

from typing import Self

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings

MIB = 1024 * 1024


class MailSettings(BaseSettings):
    # The largest mail fetched whole (to download an attachment, spooled to a file);
    # a larger one shows its head alone (`mail.too_large`). Also the cap on one
    # attachment the reader writes (`mail/mime_bounded.attachment_bounded`). At most
    # 30 MiB: a mail of that size, of the shortest lines nested three deep, ASCII or
    # not, fits the child's default CPU limit by counted calls and its 1 GiB address
    # space in a real run (re-check RC8-3/RC8-4, `tests/test_mail_size.py`).
    mail_max_bytes: int = Field(default=25 * MIB, ge=MIB, le=30 * MIB)
    # The most of one mail fetched to show it (task 12): its first bytes up to this; a
    # larger mail is shown cut (`truncated`, its attachments maybe not all listed).
    # At most 8 MiB (the child reads a whole mail of 30 MiB within its limits, above).
    mail_text_fetch_bytes: int = Field(default=2 * MIB, ge=64 * 1024, le=8 * MIB)
    # CPU seconds the reader of one mail may take in its child process
    # (`mail/mime_bounded.py`, besides the prepass's counted caps); beyond it the
    # mail is `mail.too_costly` (API and worker).
    mail_parse_cpu_seconds: int = Field(default=10, ge=1, le=300)
    # Mails one mailbox may send in 24 hours (task 13, decision 15), counted from the
    # moment each send began (`mail_send_attempt`: unknown outcomes and resends count
    # too), beside the fixed 10 in 10 minutes; beyond either 429 `mail.send_limited`
    # (API; since task 19 the worker too, for an agent's `send_mail`).
    mail_send_per_day: int = Field(default=200, ge=1, le=10_000)
    # Task 15b (worker): how often a team mailbox with the intake on is asked for news.
    mail_poll_minutes: int = Field(default=5, ge=1, le=1_440)
    # Task 18 (worker): how often one agent's run may ask a mailbox (`search_mail`,
    # `read_mail` together); then the run reads no more mail.
    mail_max_reads_per_run: int = Field(default=50, ge=1, le=1_000)
    # Task 19 (worker): how many mails one agent's run may send (`send_mail`, each
    # after the person's release); then it sends no more.
    mail_max_sends_per_run: int = Field(default=5, ge=1, le=100)
    # Mail servers inside the company network, or on a port other than 993, 143, 465
    # and 587: host names or private networks (CIDR), comma separated, that an IMAP or
    # SMTP host may be or resolve to (`core/egress_tcp.py`, `core/egress_allowance.py`);
    # empty: public addresses on the mail ports only. Set in the environment alone,
    # never through the API (API and worker).
    mail_allowed_hosts: str = ""

    @model_validator(mode="after")
    def _mail_allowed_hosts_parse(self) -> Self:
        from app.core.egress_allowance import parse_allowance  # noqa: PLC0415 (light start)

        parse_allowance(self.mail_allowed_hosts, "HERD_MAIL_ALLOWED_HOSTS")
        return self
