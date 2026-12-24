"""A made-up stock for the search's measurement (`measure_search.py`) and its plan tests
(plan M5 rest, task 12), written straight into a database of its own.

**The vectors are made up**: no model runs here. They are laid out as a text model lays
texts out: every text shares a direction (0.6), the texts of a topic share another
(0.55), and each has its own part (0.6); a query is a text of its topic. So nearness,
clusters and what a filter does to an index scan are real, what the model makes of a
language is not (that is `embedding_eval/`'s, with the real model, in the workflow
„Models“).

- 50 team spaces, few large and many small (weight 1/rank), each with 8 topics of its
  own among 200; 80 % of its pages are about one of them. One to seven chunks a page.
- 15 % drafts and 2 % of the pages with chunks of an older text: neither may be found.
- Every page's text has words of its topic and of a common vocabulary, so the full text
  has work to do too.
- People by how much they see (`PEOPLE`): `all` every space, `half` the most chunks at
  or below the exact way's bound, `few` 5 to 10 % of the organisation's.
"""

import math
import random
import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from sqlalchemy import ClauseElement, Executable, Select, func, insert, select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.ext.compiler import compiles

from app.core.permissions import SpaceRole
from app.core.principal import Principal, SystemRole
from app.modules.orgs.models import Organization
from app.modules.search import model
from app.modules.search.chunk_models import EmbeddingIndex, IndexState, SearchChunk, SourceType
from app.modules.search.hybrid_repository import EXACT_MAX
from app.modules.spaces.models import Space, SpaceKind
from app.modules.spaces.repository import SpaceRepository
from app.modules.users.models import User
from app.modules.wiki.models import Page, PageStatus

NAME = "Messung Suche"
SPACES, TOPICS, TOPICS_PER_SPACE = 50, 200, 8
PAGES = 5_000  # about 20,000 chunks
PEOPLE = ("all", "half", "few")
FEW = (0.05, 0.10)
WORDS_PER_TOPIC, COMMON_WORDS = 30, 2_000
BATCH = 200

Vector = list[float]


@dataclass(frozen=True)
class Stock:
    org_id: uuid.UUID
    index_id: uuid.UUID
    people: dict[str, uuid.UUID]


def unit(values: Sequence[float]) -> Vector:
    length = math.sqrt(sum(v * v for v in values))
    return [v / length for v in values]


class Texts:
    """The made-up model and the made-up language, the same every time."""

    def __init__(self, seed: int = 7) -> None:
        self.rng = random.Random(seed)  # noqa: S311 - a stock, no secret
        self.common = unit(self._noise())
        self.topics = [unit(self._noise()) for _ in range(TOPICS)]

    def _noise(self) -> Vector:
        gauss = self.rng.gauss
        return [gauss(0.0, 1.0) for _ in range(model.DIMENSION)]

    def vector(self, topic: int) -> Vector:
        own = 0.6 / math.sqrt(model.DIMENSION)
        parts = zip(self.common, self.topics[topic], self._noise(), strict=True)
        return [round(v, 5) for v in unit([0.6 * a + 0.55 * b + own * c for a, b, c in parts])]

    def words(self, topic: int, count: int) -> str:
        rng = self.rng
        return " ".join(
            f"thema{topic}w{rng.randrange(WORDS_PER_TOPIC)}"
            if rng.random() < 0.3
            else f"wort{int(COMMON_WORDS ** rng.random())}"
            for _ in range(count)
        )

    def query(self) -> tuple[str, Vector]:
        """Two words of a topic, and the vector of a text about it."""
        topic = self.rng.randrange(TOPICS)
        first, second = self.rng.sample(range(WORDS_PER_TOPIC), 2)
        return f"thema{topic}w{first} thema{topic}w{second}", self.vector(topic)


async def find(session: AsyncSession) -> Stock | None:
    org_id = await session.scalar(select(Organization.id).where(Organization.name == NAME))
    if org_id is None:
        return None
    index_id = await session.scalar(
        select(EmbeddingIndex.id).where(EmbeddingIndex.org_id == org_id)
    )
    users = await session.execute(select(User.name, User.id).where(User.org_id == org_id))
    assert index_id is not None
    return Stock(org_id, index_id, {name: id_ for name, id_ in users})


async def seed(session: AsyncSession, *, pages: int = PAGES, exact_max: int = EXACT_MAX) -> Stock:
    texts = Texts()
    org = Organization(name=NAME)
    session.add(org)
    await session.flush()
    people = {}
    for name in PEOPLE:
        user = User(
            org_id=org.id,
            email=f"{name}@suche.messung.example",
            name=name,
            password_hash="!",  # noqa: S106 - nobody signs in
            system_role=SystemRole.MEMBER,
            is_active=True,
        )
        session.add(user)
        people[name] = user
    spaces = [Space(org_id=org.id, kind=SpaceKind.TEAM, name=f"Raum {n}") for n in range(SPACES)]
    session.add_all(spaces)
    await session.flush()
    rows = _pages(texts, org.id, [s.id for s in spaces], people["all"].id, pages)
    for start in range(0, len(rows), BATCH):  # before the generation: no jobs are queued
        await session.execute(insert(Page), [row for row, _ in rows[start : start + BATCH]])
    index = EmbeddingIndex(
        org_id=org.id, generation=1, model=model.NAME, state=IndexState.READY, ready_at=func.now()
    )
    session.add(index)
    await session.flush()
    seen = await _chunks(session, texts, org.id, index.id, rows)
    await _memberships(session, [s.id for s in spaces], people, seen, exact_max)
    await session.flush()
    return Stock(org.id, index.id, {name: user.id for name, user in people.items()})


def _pages(
    texts: Texts, org_id: uuid.UUID, spaces: list[uuid.UUID], author: uuid.UUID, count: int
) -> list[tuple[dict[str, object], int]]:
    """The rows, each with its topic."""
    rng = texts.rng
    of_space = [rng.sample(range(TOPICS), TOPICS_PER_SPACE) for _ in spaces]
    where = rng.choices(range(len(spaces)), [1 / (n + 1) for n in range(len(spaces))], k=count)
    rows: list[tuple[dict[str, object], int]] = []
    for n, space in enumerate(where):
        topic = rng.choice(of_space[space]) if rng.random() < 0.8 else rng.randrange(TOPICS)
        draft = rng.random() < 0.15
        slug = f"seite-{n}"
        row: dict[str, object] = {
            "id": uuid.UUID(int=rng.getrandbits(128), version=4),
            "org_id": org_id,
            "space_id": spaces[space],
            "title": f"Seite {n} {texts.words(topic, 2)}",
            "slug": slug,
            "path": slug,
            "sort_order": n,
            "content_md": texts.words(topic, 250),
            "status": PageStatus.DRAFT if draft else PageStatus.PUBLISHED,
            "created_by_type": "user",
            "created_by_id": author,
            "updated_by_type": "user",
            "updated_by_id": author,
        }
        rows.append((row, topic))
    return rows


async def _chunks(
    session: AsyncSession,
    texts: Texts,
    org_id: uuid.UUID,
    index_id: uuid.UUID,
    rows: list[tuple[dict[str, object], int]],
) -> dict[uuid.UUID, int]:
    """Writes them; how many a reader of each space sees."""
    rng = texts.rng
    seen: dict[uuid.UUID, int] = {}
    batch: list[dict[str, object]] = []
    for row, topic in rows:
        count, stale = rng.randint(1, 7), rng.random() < 0.02
        batch += [
            {
                "org_id": org_id,
                "index_id": index_id,
                "source_type": SourceType.PAGE,
                "source_id": row["id"],
                "source_version": 0 if stale else 1,
                "ordinal": ordinal,
                "text": texts.words(topic, 80),
                "embedding": texts.vector(topic),
            }
            for ordinal in range(count)
        ]
        if not stale and row["status"] == PageStatus.PUBLISHED:
            space = uuid.UUID(str(row["space_id"]))
            seen[space] = seen.get(space, 0) + count
        if len(batch) >= BATCH:
            await session.execute(insert(SearchChunk), batch)
            batch = []
    if batch:
        await session.execute(insert(SearchChunk), batch)
    return seen


async def _memberships(
    session: AsyncSession,
    spaces: list[uuid.UUID],
    people: dict[str, User],
    seen: dict[uuid.UUID, int],
    exact_max: int,
) -> None:
    most = {"all": math.inf, "half": exact_max, "few": sum(seen.values()) * FEW[1]}
    repository = SpaceRepository(session)
    for name, user in people.items():
        total = 0
        # `few` starts with small spaces: many small ones, as most people have
        for space in reversed(spaces) if name == "few" else spaces:
            if total + seen.get(space, 0) > most[name]:
                continue
            total += seen.get(space, 0)
            await repository.set_member(space, Principal.user(user.id), SpaceRole.VIEWER)


class Explain(Executable, ClauseElement):
    """`EXPLAIN` of a statement with its parameters bound as in the statement itself."""

    inherit_cache = False

    def __init__(self, stmt: Select[*tuple[Any, ...]]) -> None:
        self.stmt = stmt


@compiles(Explain)
def _explain(element: Explain, compiler: Any, **kw: Any) -> str:
    return f"EXPLAIN {compiler.process(element.stmt, **kw)}"


async def plan_of(session: AsyncSession, stmt: Select[*tuple[Any, ...]]) -> str:
    return "\n".join((await session.execute(Explain(stmt))).scalars().all())


async def analysed(session: AsyncSession) -> None:
    """As autovacuum would have done by the time anyone searches."""
    for table in ("page", "search_chunk", "space_member"):
        await session.execute(text(f"ANALYZE {table}"))
