"""An address field is parsed one address at a time (review RC8-2,
`mime/address_chunks.py`): the pieces are proved by their counts and sizes, the work
by counted calls (`tests/test_mail_hostile.py` reads the shapes whole)."""

import pytest

from app.modules.mail.mime import address_chunks, headers
from app.modules.mail.mime.address_chunks import MAX_CHUNK, MAX_CHUNKS, chunks
from tests.test_mail_hostile import _counted


@pytest.mark.parametrize(
    ("field", "pieces"),
    [
        ("a@b.example", ["a@b.example"]),
        ('"Doe, Jane" <j@x.example>, b@y.example', ['"Doe, Jane" <j@x.example>', "b@y.example"]),
        ("Anna (Büro, Köln) <a@x.example>", ["Anna (Büro, Köln) <a@x.example>"]),
        ("<a,b@x.example>, c@y.example", ["<a,b@x.example>", "c@y.example"]),
        ('"a\\",b" <a@x.example>', ['"a\\",b" <a@x.example>']),
        ("(a \\) , b) c@x.example", ["(a \\) , b) c@x.example"]),
        (
            "team: a@x.example, b@x.example;, c@y.example",
            ["a@x.example", "b@x.example", "c@y.example"],
        ),
        ("undisclosed-recipients:;", []),
        ("a@x.example,, b@x.example,", ["a@x.example", "b@x.example"]),
    ],
)
def test_a_field_is_cut_at_its_top_level_commas(field: str, pieces: list[str]) -> None:
    assert list(chunks(field).pieces) == pieces


def test_a_group_reads_as_its_addresses() -> None:
    found = headers.listed("Team: Anna <a@x.example>, b@x.example; c@y.example")
    assert found.readable and not found.limited
    assert [(p.name, p.address) for p in found.addresses] == [
        ("Anna", "a@x.example"),
        ("", "b@x.example"),
        ("", "c@y.example"),
    ]
    assert headers.listed("undisclosed-recipients:;") == headers.Listed((), True, False)


def test_at_most_max_chunks_pieces_of_at_most_max_chunk_characters() -> None:
    many = chunks("g:" + "a@b.c," * 20_000)
    assert len(many.pieces) == MAX_CHUNKS and many.more and not many.oversized
    long = chunks("a@b.c, " + "x" * (MAX_CHUNK + 1) + ", d@e.f")
    assert long.pieces == ("a@b.c",) and long.oversized and not long.more
    assert not headers.listed("a@b.c, " + "x" * (MAX_CHUNK + 1)).readable
    assert headers.listed("a@b.c," * 600).limited


@pytest.mark.parametrize("unit", ["@", "a,", "a@b.c,", "<>", '"\\",', "(),;:"])
def test_a_field_at_the_cap_is_read_in_few_calls(unit: str) -> None:
    """Every piece through `getaddresses` alone: about a hundred calls a piece, at most
    `MAX_CHUNKS` pieces; the pass itself makes a call only per piece."""
    field = ("g:" + unit * headers.MAX_LIST_FIELD)[: headers.MAX_LIST_FIELD]
    _, calls = _counted(
        lambda data: headers.listed(data.decode(), limit=headers.MAX_LIST_FIELD), field.encode()
    )
    assert calls < 200 * address_chunks.MAX_CHUNKS, calls
