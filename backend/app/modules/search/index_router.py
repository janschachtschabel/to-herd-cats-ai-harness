"""`GET|POST /api/ai/embedding-index` (plan M5 rest task 11): the semantic index's state
and a new generation, for `ai.manage` (else 404)."""

from fastapi import APIRouter

from app.modules.auth.deps import ActorDep, SessionDep
from app.modules.search.index_schemas import EmbeddingIndexOut
from app.modules.search.index_service import IndexService

embedding_index = APIRouter(prefix="/ai/embedding-index", tags=["ai"])


@embedding_index.get("", response_model=EmbeddingIndexOut)
async def index_state(actor: ActorDep, session: SessionDep) -> EmbeddingIndexOut:
    return await IndexService(session).state(actor)


@embedding_index.post("", response_model=EmbeddingIndexOut, status_code=202)
async def reindex(actor: ActorDep, session: SessionDep) -> EmbeddingIndexOut:
    """A new generation beside the ready one; the worker builds it, then it replaces
    the old one (409 `embedding_index.building`, `embedding_index.busy`,
    `embedding_index.model_missing`)."""
    return await IndexService(session).start(actor)
