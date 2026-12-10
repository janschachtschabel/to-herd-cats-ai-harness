"""What `writing.compose` refuses with a code (plan M11 Task 8, its second re-check
RC2-8-3 and RC2-8-4): an address that would be read as an encoded word, and any text
UTF-8 cannot write; never another exception."""

from datetime import UTC, datetime

import pytest

from app.modules.mail.mime import problems
from app.modules.mail.mime.headers import Address
from app.modules.mail.mime.writing import InvalidOutgoing, Outgoing, compose

NOW = datetime(2026, 12, 10, 9, tzinfo=UTC)
ME = Address("Jan", "jan@example.org")
BEN = Address("Ben", "ben@example.net")


def _compose(*, to: Address = BEN, sender: Address = ME, **changes: str) -> bytes:
    values = {"subject": "Angebot", "text": "Hallo"} | changes
    draft = Outgoing(
        to=(to,),
        cc=(),
        subject=values["subject"],
        text=values["text"],
        in_reply_to=None,
        references=(),
    )
    return compose(draft, sender=sender, message_id="<1@example.org>", now=NOW)


@pytest.mark.parametrize(
    "address", ["=?utf-8?q?a?=@example.net", "a=?b@example.net", "a@=?x.example"]
)
def test_an_address_holding_an_encoded_word_start_is_unsupported(address: str) -> None:
    for people in ({"to": Address("", address)}, {"sender": Address("Jan", address)}):
        with pytest.raises(InvalidOutgoing) as refused:
            _compose(**people)  # type: ignore[arg-type]
        assert refused.value.code == problems.ADDRESS_UNSUPPORTED


def test_an_equals_sign_alone_in_an_address_passes() -> None:
    assert b"a=b@example.net" in _compose(to=Address("", "a=b@example.net"))


@pytest.mark.parametrize("bad", ["\udc80", "a\ud800b", "=?x \udfff"])
def test_text_utf_8_cannot_write_is_a_header_problem(bad: str) -> None:
    for changes in ({"subject": bad}, {"text": "Hallo " + bad}):
        with pytest.raises(InvalidOutgoing) as refused:
            _compose(**changes)
        assert refused.value.code == problems.HEADER_INVALID
    with pytest.raises(InvalidOutgoing) as refused:
        _compose(to=Address("Ben " + bad, "ben@example.net"))
    assert refused.value.code == problems.HEADER_INVALID


def test_a_name_in_unicode_goes_out_as_utf_8_words() -> None:
    wire = _compose(to=Address("Bärbel 🐝", "b@example.net"))
    assert b"unknown-8bit" not in wire and b"utf-8" in wire.lower()
