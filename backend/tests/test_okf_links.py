"""Paths and links of an OKF bundle (`wiki/okf/{paths,links}.py`, spec 2026-12-30-okf)."""

import uuid

import pytest

from app.modules.wiki.models import PageStatus
from app.modules.wiki.okf.links import Targets, address, from_okf, resolved, to_okf
from app.modules.wiki.okf.paths import FileRow, PageRow, Paths
from app.modules.wiki.vault.links import FileRef

A, B, C, D, F, G, X = (uuid.UUID(int=n) for n in range(1, 8))


def row(id_: uuid.UUID, slug: str, title: str, parent: uuid.UUID | None = None) -> PageRow:
    return PageRow(id_, parent, slug, title, PageStatus.PUBLISHED, id_.int)


@pytest.fixture
def paths() -> Paths:
    return Paths.of(
        [
            row(A, "team", "Team [Nord]"),
            row(B, "index", "Index", A),
            row(C, "index-page", "Zweite", A),
            row(D, "tief", "Über uns", B),
        ],
        [FileRow(F, A, "Plan (1).png"), FileRow(G, B, "Lies.md"), FileRow(X, B, ".env")],
    )


def test_a_page_never_takes_a_name_of_the_format(paths: Paths) -> None:
    assert paths.page == {
        A: "team",
        B: "team/index-page-2",
        C: "team/index-page",
        D: "team/index-page-2/tief",
    }
    assert paths.file == {
        F: "_attachments/team/Plan (1).png",
        G: "_attachments/team/index-page-2/Lies.md.txt",
        X: "_attachments/team/index-page-2/_.env",
    }


def test_a_file_name_is_there_once() -> None:
    files = [FileRow(uuid.UUID(int=9 + n), A, name) for n, name in enumerate(["a.png", "A.png"])]
    assert list(Paths.of([row(A, "s", "S")], files).file.values()) == [
        "_attachments/s/a.png",
        "_attachments/s/A (2).png",
    ]


@pytest.mark.parametrize(
    ("written", "out"),
    [
        (f"[Text](/go/page/{D}#teil)", "[Text](index-page-2/tief.md#teil)"),
        ("[[Über uns]]", "[Über uns](index-page-2/tief.md)"),
        ("[[über uns#Größe & Maß|so]]", "[so](index-page-2/tief.md#groesse-mass)"),
        ("[[Über uns#Teil]]", "[Über uns > Teil](index-page-2/tief.md#teil)".replace(">", "\\>")),
        ("[[#Teil]] [[ ]]", "[Teil](#teil) [[ ]]"),
        ("[[Team [Nord\\]]]", "[[Team [Nord\\]]]"),
        ("![[Zweite]]", '[Zweite](index-page.md "embed")'),
        (
            f"![Plan](/api/attachments/{F})",
            "![Plan](../_attachments/team/Plan%20%281%29.png)",
        ),
        (
            f'[b](/api/attachments/{F}#page=3 "embed")',
            '[b](../_attachments/team/Plan%20%281%29.png#page=3 "embed")',
        ),
        ("`[[Zweite]]` [[Fehlt]]", "`[[Zweite]]` [[Fehlt]]"),
        (f"[weg](/go/page/{F})", f"[weg](/go/page/{F})"),
    ],
)
def test_links_go_out_as_relative_paths(paths: Paths, written: str, out: str) -> None:
    assert to_okf(written, "team/zweite.md", paths) == out


TARGETS = Targets(
    {"tables": A, "tables/orders": B, "tables/über uns": C, "log": D},
    {"img/a b.png": FileRef(F, "a b.png", True), "x.pdf": FileRef(G, "x.pdf", False)},
)


@pytest.mark.parametrize(
    ("written", "read"),
    [
        ("[o](./orders.md)", f"[o](/go/page/{B})"),
        ("[o](/tables/orders.md#Größe)", f"[o](/go/page/{B}#groesse)"),
        ("[u](%C3%BCber%20uns.md)", f"[u](/go/page/{C})"),
        ("[f](/tables/)", f"[f](/go/page/{A})"),
        ("[f](index.md)", f"[f](/go/page/{A})"),
        ("![b](../img/a%20b.png)", f"![b](/api/attachments/{F})"),
        ("![p](</x.pdf>)", f'[p](/api/attachments/{G} "embed")'),
        ("[o][1]\n\n[1]: /tables/orders.md 'T'", f"[o][1]\n\n[1]: /go/page/{B} 'T'"),
        ("[a](https://x.y/orders.md)", "[a](https://x.y/orders.md)"),
        ("[a](../../orders.md)", "[a](../../orders.md)"),
        ("[a](Orders.md)", "[a](Orders.md)"),
        ("[^1]: orders.md", "[^1]: orders.md"),
        ("`[o](orders.md)`", "`[o](orders.md)`"),
        ("[t](#teil)", "[t](#teil)"),
        ("[r](/)", "[r](/)"),
    ],
)
def test_links_come_in_by_file_and_by_root(written: str, read: str) -> None:
    assert from_okf(written, "tables/list.md", TARGETS) == read


def test_addresses() -> None:
    assert address("a/b/", "") == "a/b/"
    assert address("a/b.md", "a") == "b.md"
    assert address("b.md", "a/c") == "../../b.md"
    assert resolved("//host/x.md", "") is None
    assert resolved("a/../../x", "") is None
