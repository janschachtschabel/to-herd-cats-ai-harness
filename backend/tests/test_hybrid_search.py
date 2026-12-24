"""Words and meaning in one search (plan M5 rest decision 18, task 12, invariant U2,
review focus 8): what the vectors find is seen by the rules the full text applies, in
the same statement; without a vector the answer is today's. Each filter of the vector
search is taken out once, and the check of it must then fail (the mutation probes).

The stand-in model gives texts that share words a like vector; `NEAR` shares words with
`QUESTION`, none of which the full text can match (every one of the question's words is
needed there), so a source with `NEAR` is found by its vector alone."""

import base64
import uuid
from collections.abc import Callable
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import insert, select, text, true, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.ai.models import DataLocation
from app.modules.search import hybrid as hybrid_module
from app.modules.search import hybrid_repository, near
from app.modules.search import repository as page_repository
from app.modules.search import service as service_module
from app.modules.search.chunk_models import EmbeddingIndex, SearchChunk
from app.modules.search.cursor import MAX_SHOWN, Shown, decode, encode
from app.modules.search.generation_repository import GenerationRepository
from app.modules.search.hybrid import AGENT_SIMILARITY, MIN_SIMILARITY
from app.modules.search.kinds import kinds
from app.modules.search.service import SearchService
from app.modules.spaces.models import Space
from app.modules.tickets.repository import TicketRepository
from app.modules.wiki import file_search_repository
from tests.factories_calendar import actor_of
from tests.factories_conversion import converted, uploaded
from tests.factories_index import Indexing
from tests.factories_near import hybrid, indexing, model_dir, model_loaded, unit_of
from tests.factories_spaces import MakeSpace
from tests.factories_tickets import new_ticket
from tests.factories_wiki import Wiki, new_page, publish

__all__ = ["hybrid", "indexing", "model_dir", "model_loaded"]
pytestmark = pytest.mark.usefixtures("hybrid")

QUESTION = "wieviel urlaub steht neuen kolleginnen zu"
NEAR = "Neuen Kolleginnen steht Erholung zu."


async def _search(client: AsyncClient, q: str = QUESTION, **params: Any) -> dict[str, Any]:
    r = await client.get("/api/search", params={"q": q, **params})
    assert r.status_code == 200, r.text
    body: dict[str, Any] = r.json()
    return body


async def _ids(client: AsyncClient, q: str = QUESTION, **params: Any) -> list[str]:
    return [hit["id"] for hit in (await _search(client, q, **params))["items"]]


async def _page(wiki: Wiki, title: str = "Seite", content: str = NEAR) -> dict[str, Any]:
    page = await new_page(wiki.editor, wiki.space_id, title, content_md=content)
    return await publish(wiki.editor, page)


async def _file(
    client: AsyncClient, session: AsyncSession, page: dict[str, Any], content: str = NEAR
) -> dict[str, Any]:
    body = await uploaded(client, page, "a.txt", b"x\n")
    await converted(session, body["id"], content)
    return body


async def test_another_wording_finds_what_the_words_do_not(
    wiki: Wiki, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    page = await _page(wiki)
    ticket = await new_ticket(wiki.editor, wiki.space_id, "Frage", description_md=NEAR)
    file = await _file(wiki.editor, session, page)
    await _page(wiki, "Kantine", "Heute gibt es Suppe.")
    found = await _search(wiki.viewer)
    assert {h["id"] for h in found["items"]} == {page["id"], ticket["id"], file["id"]}
    assert all(h["score"] > 0 for h in found["items"])

    async def none(*a: Any, **kw: Any) -> None:
        return None

    monkeypatch.setattr(near, "prepare", none)
    assert await _ids(wiki.viewer) == []


async def test_a_hit_by_meaning_quotes_the_chunk_where_the_words_stand(wiki: Wiki) -> None:
    before = " ".join(f"wort{n}" for n in range(20))
    await _page(wiki, "Lang", f"{before} ⟦Marke⟧.\n\n{NEAR} <b>Fett</b>")
    (hit,) = (await _search(wiki.viewer))["items"]
    assert "⟦Kolleginnen⟧" in hit["snippet"] and "⟦Marke⟧" not in hit["snippet"]
    assert "wort0 " not in hit["snippet"] and "\n" not in hit["snippet"]


async def test_a_hit_by_words_keeps_its_marked_snippet(wiki: Wiki) -> None:
    await _page(wiki, "Urlaub", "Der Urlaub wird beantragt.")
    (hit,) = (await _search(wiki.viewer, "Urlaub"))["items"]
    assert "⟦Urlaub⟧" in hit["snippet"]


async def test_nothing_alike_is_nothing_found(wiki: Wiki) -> None:
    await _page(wiki)
    assert await _search(wiki.viewer, "Quantenchromodynamik") == {"items": [], "next_cursor": None}


async def test_what_ai_may_not_read_is_still_found_by_its_words(wiki: Wiki) -> None:
    page = await _page(wiki)
    r = await wiki.moderator.put(
        f"/api/pages/{page['id']}/ai-lock", json={"no_ai": True, "version": page["version"]}
    )
    assert r.status_code == 200, r.text
    assert await _ids(wiki.viewer) == []  # no chunk, so its meaning is not known
    assert await _ids(wiki.viewer, "Erholung Kolleginnen") == [page["id"]]


# The filters, each with its mutation probe: (what is taken out, the check).


async def _sight(wiki: Wiki, session: AsyncSession, make_space: MakeSpace) -> None:
    """A page, a ticket and a file in a space she does not read, a draft and its file, a
    page in the trash and its file."""
    secret: Space = await make_space("team", "Geheim", members=[(wiki.users["admin"], "editor")])
    there = await new_page(wiki.admin, secret.id, "Geheim", content_md=NEAR)
    await publish(wiki.admin, there)
    await _file(wiki.admin, session, there)
    await new_ticket(wiki.admin, secret.id, "Geheim", description_md=NEAR)
    draft = await new_page(wiki.editor, wiki.space_id, "Entwurf", content_md=NEAR)
    in_draft = await _file(wiki.editor, session, draft)
    seen = await _page(wiki, "Offen")
    assert await _ids(wiki.viewer) == [seen["id"]]
    assert await _ids(wiki.outsider) == []
    assert set(await _ids(wiki.editor)) == {seen["id"], draft["id"], in_draft["id"]}


async def test_what_is_near_is_seen_by_the_rules_of_the_words(
    wiki: Wiki, session: AsyncSession, make_space: MakeSpace
) -> None:
    await _sight(wiki, session, make_space)


@pytest.mark.parametrize(
    "without",
    [
        lambda m: m.setattr(page_repository, "page_seen", lambda *a: true()),
        lambda m: m.setattr(file_search_repository, "page_seen", lambda *a: true()),
        lambda m: m.setattr(TicketRepository, "_visible", lambda self: true()),
    ],
    ids=["pages", "files", "tickets"],
)
async def test_the_sight_check_fails_without_a_kinds_rule(
    without: Callable[[pytest.MonkeyPatch], None],
    wiki: Wiki,
    session: AsyncSession,
    make_space: MakeSpace,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    without(monkeypatch)
    with pytest.raises(AssertionError):
        await _sight(wiki, session, make_space)


async def _trash(wiki: Wiki, session: AsyncSession, freeze: Callable[[], None]) -> None:
    page = await _page(wiki)
    file = await _file(wiki.editor, session, page)
    assert set(await _ids(wiki.moderator)) == {page["id"], file["id"]}
    freeze()
    names = [c.name for c in SearchChunk.__table__.columns]
    kept = [{n: getattr(c, n) for n in names} for c in await session.scalars(select(SearchChunk))]
    r = await wiki.moderator.post(
        f"/api/pages/{page['id']}/trash", json={"version": page["version"]}
    )
    assert r.status_code == 204, r.text
    # The database's trigger took its chunks with it; the search does not lean on that.
    await session.execute(insert(SearchChunk), kept)
    assert await _ids(wiki.moderator) == []


@pytest.fixture
def freeze(indexing: Indexing, monkeypatch: pytest.MonkeyPatch) -> Callable[[], None]:
    """From here on the index is not brought up to date before a search."""

    async def nothing(rounds: int = 0) -> None:
        return None

    return lambda: monkeypatch.setattr(indexing, "run", nothing)


async def test_a_trashed_page_whose_chunks_still_stand_is_not_found(
    wiki: Wiki, session: AsyncSession, freeze: Callable[[], None]
) -> None:
    await _trash(wiki, session, freeze)


async def test_the_trash_check_fails_without_the_rule(
    wiki: Wiki,
    session: AsyncSession,
    freeze: Callable[[], None],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(page_repository, "page_seen", lambda *a: true())
    with pytest.raises(AssertionError):
        await _trash(wiki, session, freeze)


async def _stale(wiki: Wiki, session: AsyncSession, freeze: Callable[[], None]) -> None:
    page = await _page(wiki)
    ticket = await new_ticket(wiki.editor, wiki.space_id, "Frage", description_md=NEAR)
    file = await _file(wiki.editor, session, page)
    assert len(await _ids(wiki.editor)) == 3
    freeze()
    for sql in (
        "UPDATE page SET content_md = 'Suppe' WHERE id = :page",
        "UPDATE work_item SET description_md = 'Suppe' WHERE id = :ticket",
        "UPDATE attachment_conversion SET markdown = 'Suppe', version = version + 1 "
        "WHERE attachment_id = :file",
    ):
        names = {"page": page["id"], "ticket": ticket["id"], "file": file["id"]}
        await session.execute(text(sql), {k: v for k, v in names.items() if f":{k}" in sql})
    assert await _ids(wiki.editor) == []


async def test_a_chunk_of_an_older_text_is_not_counted(
    wiki: Wiki, session: AsyncSession, freeze: Callable[[], None]
) -> None:
    await _stale(wiki, session, freeze)


async def test_the_version_check_fails_without_the_comparison(
    wiki: Wiki,
    session: AsyncSession,
    freeze: Callable[[], None],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(hybrid_repository, "current", lambda version: true())
    with pytest.raises(AssertionError):
        await _stale(wiki, session, freeze)


async def _generations(wiki: Wiki, session: AsyncSession, freeze: Callable[[], None]) -> None:
    """A generation being built holds other chunks: one more page, found in it alone."""
    page = await _page(wiki)
    other = await _page(wiki, "Andere", "Suppe.")
    assert await _ids(wiki.viewer) == [page["id"]]
    freeze()
    (ready,) = await session.scalars(select(EmbeddingIndex))
    building = EmbeddingIndex(
        org_id=ready.org_id, generation=9, model=ready.model, state="building"
    )
    session.add(building)
    await session.flush()
    chunk = await session.scalar(
        select(SearchChunk).where(SearchChunk.source_id == page["id"], SearchChunk.ordinal == 0)
    )
    version = await session.scalar(
        select(SearchChunk.source_version).where(SearchChunk.source_id == other["id"])
    )
    assert chunk is not None and version is not None
    session.add(
        SearchChunk(
            org_id=ready.org_id,
            index_id=building.id,
            source_type="page",
            source_id=other["id"],
            source_version=version,
            ordinal=0,
            text=chunk.text,
            embedding=chunk.embedding,
        )
    )
    await session.flush()
    assert await _ids(wiki.viewer) == [page["id"]]


async def test_only_the_ready_generation_is_read(
    wiki: Wiki, session: AsyncSession, freeze: Callable[[], None]
) -> None:
    await _generations(wiki, session, freeze)


async def test_the_generation_check_fails_without_the_filter(
    wiki: Wiki,
    session: AsyncSession,
    freeze: Callable[[], None],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(hybrid_repository, "of_index", lambda index_id: true())
    with pytest.raises(AssertionError):
        await _generations(wiki, session, freeze)


async def test_a_space_and_tags_narrow_what_is_near(wiki: Wiki, make_space: MakeSpace) -> None:
    other: Space = await make_space("team", "Anders", members=[(wiki.users["editor"], "editor")])
    here = await _page(wiki)
    there = await new_page(wiki.editor, other.id, "Dort", content_md=NEAR)
    assert set(await _ids(wiki.editor)) == {here["id"], there["id"]}
    assert await _ids(wiki.editor, space_id=wiki.space_id) == [here["id"]]
    assert await _ids(wiki.editor, types="ticket,file") == []
    tag = (await wiki.admin.post("/api/tags", json={"name": "A"})).json()
    fresh = (await wiki.editor.get(f"/api/pages/{here['id']}")).json()
    r = await wiki.editor.put(
        f"/api/pages/{here['id']}/tags", json={"tag_ids": [tag["id"]], "version": fresh["version"]}
    )
    assert r.status_code == 200, r.text
    assert await _ids(wiki.editor, tag=tag["id"]) == [here["id"]]


# Paging


async def _walk(client: AsyncClient, limit: int, **params: Any) -> list[str]:
    seen: list[str] = []
    cursor: dict[str, str] = {}
    while True:
        body = await _search(client, limit=limit, **params, **cursor)
        seen += [h["id"] for h in body["items"]]
        if body["next_cursor"] is None:
            return seen
        cursor = {"cursor": body["next_cursor"]}


async def test_the_pages_of_a_combined_list_are_the_whole_list(
    wiki: Wiki, session: AsyncSession
) -> None:
    for n in range(4):
        page = await _page(wiki, f"Seite {n}", NEAR + " Suppe." * n)
        await new_ticket(wiki.editor, wiki.space_id, f"Frage {n}", description_md=NEAR)
        await _file(wiki.editor, session, page, NEAR + f" Datei {n}")
        await _page(wiki, f"Beides {n}", QUESTION)
    whole = (await _search(wiki.viewer, limit=100))["items"]
    assert len(whole) == 16 == len({h["id"] for h in whole})
    assert await _walk(wiki.viewer, 3) == [h["id"] for h in whole]


async def test_a_page_after_the_model_went_away_is_refused_not_mixed(
    wiki: Wiki, monkeypatch: pytest.MonkeyPatch
) -> None:
    for n in range(3):
        await _page(wiki, f"Seite {n}")
    cursor = (await _search(wiki.viewer, limit=2))["next_cursor"]

    async def none(*a: Any, **kw: Any) -> None:
        return None

    with monkeypatch.context() as gone:
        gone.setattr(near, "prepare", none)
        r = await wiki.viewer.get("/api/search", params={"q": QUESTION, "cursor": cursor})
        assert r.status_code == 409 and r.json()["error"]["code"] == "search.list_expired"
    assert len((await _search(wiki.viewer, limit=2, cursor=cursor))["items"]) == 1


async def test_a_page_after_a_new_generation_is_refused(wiki: Wiki, session: AsyncSession) -> None:
    for n in range(3):
        await _page(wiki, f"Seite {n}")
    cursor = (await _search(wiki.viewer, limit=2))["next_cursor"]
    r = await wiki.admin.post("/api/ai/embedding-index")
    assert r.status_code == 202, r.text
    r = await wiki.viewer.get("/api/search", params={"q": QUESTION, "cursor": cursor})
    assert r.status_code == 409 and r.json()["error"]["code"] == "search.list_expired"


async def test_a_combined_cursor_somebody_made_up_is_refused(
    wiki: Wiki, session: AsyncSession
) -> None:
    here = await _page(wiki, "Seite")
    assert await _ids(wiki.viewer) == [here["id"]]
    index_id = await session.scalar(select(EmbeddingIndex.id))
    assert index_id is not None

    def made(raw: bytes) -> str:
        return "m." + base64.urlsafe_b64encode(raw).decode().rstrip("=")

    hostile = [
        "m.",
        "m.ä",
        "m.a",
        "m.!!!!",
        "n." + made(index_id.bytes + b"abcd")[2:],
        made(index_id.bytes),  # nothing shown
        made(index_id.bytes[:9]),
        made(index_id.bytes + b"abc"),
        made(index_id.bytes + b"abcd" * (MAX_SHOWN + 1)),
    ]
    for cursor in hostile:
        r = await wiki.viewer.get("/api/search", params={"q": QUESTION, "cursor": cursor})
        assert r.status_code == 422, cursor
        assert r.json()["error"]["code"] == "validation_failed"
    other = made(uuid.uuid4().bytes + b"abcd")
    r = await wiki.viewer.get("/api/search", params={"q": QUESTION, "cursor": other})
    assert r.status_code == 409 and r.json()["error"]["code"] == "search.list_expired"
    # one that names what she may not see tells nothing: it only leaves things out
    whatever = made(index_id.bytes + b"abcd")
    assert await _ids(wiki.viewer, cursor=whatever) == [here["id"]]


async def test_a_combined_list_ends_after_the_most_a_cursor_holds(
    wiki: Wiki, monkeypatch: pytest.MonkeyPatch
) -> None:
    for n in range(5):
        await _page(wiki, f"Seite {n}", NEAR + " Suppe" * n)
    monkeypatch.setattr(hybrid_module, "MAX_SHOWN", 4)
    assert len(await _walk(wiki.viewer, 3)) == 4


def test_the_longest_cursor_fits_a_url() -> None:
    marks = frozenset(n.to_bytes(4) for n in range(MAX_SHOWN))
    shown = Shown(uuid.uuid4(), marks)
    assert len(encode(shown)) < 4400 and decode(encode(shown)) == shown


async def test_the_agents_floor_is_the_stricter_one(
    wiki: Wiki, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert MIN_SIMILARITY < AGENT_SIMILARITY
    page = await _page(wiki)
    actor = await actor_of(session, wiki.users["viewer"])
    monkeypatch.setattr(service_module, "AGENT_SIMILARITY", 0.99)
    found = await near.prepare(unit_of(session), actor.org_id, QUESTION)
    assert found is not None
    hits = await SearchService(session).for_ai(
        actor, QUESTION, location=DataLocation.LOCAL, limit=8, near=found
    )
    assert hits == [] and await _ids(wiki.viewer) == [page["id"]]


async def test_a_quote_is_judged_like_the_hit(wiki: Wiki, session: AsyncSession) -> None:
    """RA12-6: a page out of sight or rewritten after it was ranked is not quoted."""
    page = await _page(wiki)
    assert (await _search(wiki.viewer, types="page"))["items"][0]["snippet"]
    actor = await actor_of(session, wiki.users["viewer"])
    index_id = await session.scalar(select(EmbeddingIndex.id))
    assert index_id is not None
    repository = hybrid_repository.HybridRepository(session, actor.org_id, index_id)
    page_id = uuid.UUID(page["id"])

    async def quoted() -> bool:
        (kind,) = kinds(session, actor, QUESTION, ("page",))
        assert kind.seen is not None
        return bool(await repository.quotes("page", kind.seen, QUESTION, {page_id: 0}))

    assert await quoted()
    for change in ("text_version = text_version + 1", "status = 'draft'"):
        async with session.begin_nested() as undone:
            await session.execute(text(f"UPDATE page SET {change} WHERE id = :id"), {"id": page_id})
            assert not await quoted(), change
            await undone.rollback()


async def test_a_lookup_that_fails_is_a_search_by_words(
    wiki: Wiki, hybrid: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """RA12-8: the request's transaction stays usable (a savepoint)."""
    page = await _page(wiki, "Seite", "Urlaub")

    async def broken(self: GenerationRepository, *_: Any) -> None:
        await self.session.execute(text("SELECT 1/0"))

    monkeypatch.setattr(GenerationRepository, "ready", broken)
    assert await _ids(wiki.viewer, "Urlaub") == [page["id"]]
    assert hybrid == ["failed"]
    hybrid.clear()  # the fixture would call it a fall back


async def test_a_list_begun_by_words_goes_on_by_words(
    wiki: Wiki, monkeypatch: pytest.MonkeyPatch, model_loaded: Any
) -> None:
    pages = [await _page(wiki, f"Urlaub {n}", "Urlaub " * (n + 1)) for n in range(3)]

    async def none(*a: Any, **kw: Any) -> None:
        return None

    with monkeypatch.context() as gone:
        gone.setattr(near, "prepare", none)
        whole = await _ids(wiki.viewer, "Urlaub")
        first = await _search(wiki.viewer, "Urlaub", limit=1)
    assert set(whole) == {p["id"] for p in pages}
    asked = len(model_loaded.calls)
    rest = await _search(wiki.viewer, "Urlaub", limit=5, cursor=first["next_cursor"])
    assert [h["id"] for h in first["items"] + rest["items"]] == whole
    assert not any(query for _, query in model_loaded.calls[asked:])


async def test_the_ticket_a_key_names_comes_first_in_a_combined_list(wiki: Wiki) -> None:
    ticket = await new_ticket(wiki.editor, wiki.space_id, "Ziel")
    await _page(wiki, "Seite", f"{ticket['key']} steht auch hier")
    assert (await _ids(wiki.viewer, ticket["key"]))[0] == ticket["id"]


async def test_both_ways_of_asking_the_index_give_the_same_rights(
    wiki: Wiki, session: AsyncSession, make_space: MakeSpace, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With more chunks to see than `EXACT_MAX` the HNSW index is asked, and with fewer
    than wanted from it the exact way again: the rules stand in both statements."""
    monkeypatch.setattr(hybrid_repository, "EXACT_MAX", 0)
    ways: list[str] = []
    monkeypatch.setattr(hybrid_repository, "WANTED", 1)
    from app.modules.search import near_metrics

    monkeypatch.setattr(near_metrics, "nearest", ways.append)
    await _sight(wiki, session, make_space)
    assert "hnsw" in ways


@pytest.mark.parametrize("exact_max", [10_000, 0])
async def test_a_long_text_leaves_places_for_others(
    wiki: Wiki, monkeypatch: pytest.MonkeyPatch, exact_max: int
) -> None:
    """MC5-4: the nearest are chunks; one handbook's may not take every place."""
    from app.modules.search import near_metrics

    ways: list[str] = []
    monkeypatch.setattr(near_metrics, "nearest", ways.append)
    monkeypatch.setattr(hybrid_repository, "EXACT_MAX", exact_max)
    monkeypatch.setattr(hybrid_repository, "CANDIDATES", 4)
    monkeypatch.setattr(hybrid_repository, "WANTED", 1)
    nearer = "Wieviel Urlaub steht neuen Kolleginnen? " * 40
    long = await _page(wiki, "Handbuch", "\n\n".join([nearer] * 8))
    short = await _page(wiki)
    assert await _ids(wiki.viewer, types="page") == [
        long["id"],
        short["id"],
    ]
    assert ways == ["exact" if exact_max else "hnsw"]


async def test_too_few_from_the_index_are_looked_for_exactly(
    wiki: Wiki, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.modules.search import near_metrics

    monkeypatch.setattr(hybrid_repository, "EXACT_MAX", 0)
    ways: list[str] = []
    monkeypatch.setattr(near_metrics, "nearest", ways.append)
    page = await _page(wiki)
    assert await _ids(wiki.viewer, types="page") == [page["id"]]
    assert ways == ["hnsw_exact"]


async def test_a_space_closed_to_ai_has_no_chunk_to_find(wiki: Wiki, session: AsyncSession) -> None:
    page = await _page(wiki)
    await session.execute(update(Space).where(Space.id == wiki.space.id).values(ai_policy="none"))
    await session.commit()
    assert await _ids(wiki.viewer) == []
    assert await _ids(wiki.viewer, "Erholung") == [page["id"]]
