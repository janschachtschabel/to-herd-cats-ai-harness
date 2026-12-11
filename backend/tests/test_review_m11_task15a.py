"""Review of M11 task 15a: proofs of its findings (each fails at c750f22)."""

import json
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.messaging.activity_mail import LABEL_CUT, shown_label

from tests.factories_dms import People
from tests.factories_mail import USER, MailStubs
from tests.factories_mailboxes import (
    _mail_stubs,
    connect_imap,
    mail_egress,
    mail_stubs,
    mailing,
    secret_key,
)
from tests.test_private_path_mail_activity import entries, refuse

__all__ = ["_mail_stubs", "mail_egress", "mail_stubs", "mailing", "secret_key"]


async def test_r15a_2_the_activity_names_no_address_of_a_mailbox_without_a_label(
    people: People, mailing: MailStubs, session: AsyncSession
) -> None:
    """`ActivityMailbox`, `docs/MAIL.md` and the private path say the entry never
    carries the address; a mailbox connected without a label has its address as its
    label (review R11-3), and the entry shows it."""
    made = await connect_imap(people.alice, mailing)  # no label
    assert uuid.UUID(made["id"])
    await refuse(session, made["id"])
    (entry,) = await entries(people.alice)
    assert USER not in json.dumps(entry), entry["mailbox"]


def test_r15a_2_a_label_that_is_the_address_is_left_out_whatever_its_case_or_cut() -> None:
    assert shown_label("Team@Example.org", "team@example.org") is None
    long = "a" * 130 + "@example.org"
    assert shown_label(long[:LABEL_CUT].upper(), long) is None
    assert shown_label("Support", "team@example.org") == "Support"
    assert shown_label("team", "team@example.org") == "team"
    assert shown_label("Support", None) == "Support"
