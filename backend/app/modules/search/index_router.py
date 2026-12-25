"""`GET|POST /api/ai/embedding-index` (plan M5 rest task 11): the semantic index's state
and a new generation; `POST|DELETE …/model`: the model installed and removed,
`POST …/model/cancel`: a running installation ended; `POST …/model/load`: a model that
did not load tried again. For `ai.manage` (else 404)."""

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


@embedding_index.post("/model", response_model=EmbeddingIndexOut, status_code=202)
async def install_model(actor: ActorDep, session: SessionDep) -> EmbeddingIndexOut:
    """Fetches the model from huggingface.co in the background (409 `embedding_model.*`
    says what keeps it from beginning); `install` of the state tells how far it is."""
    return await IndexService(session).install(actor)


@embedding_index.post("/model/cancel", response_model=EmbeddingIndexOut)
async def cancel_install(actor: ActorDep, session: SessionDep) -> EmbeddingIndexOut:
    """Ends a fetch that runs; one that ended meanwhile stays as it is, and the state
    says so."""
    return await IndexService(session).cancel(actor)


@embedding_index.post("/model/load", response_model=EmbeddingIndexOut)
async def load_model(actor: ActorDep, session: SessionDep) -> EmbeddingIndexOut:
    """Has the installed model loaded again after it failed or took the app down
    (`install.load_problem`); the worker does it within seconds, `install.loading` until
    then."""
    return await IndexService(session).load(actor)


@embedding_index.delete("/model", response_model=EmbeddingIndexOut)
async def remove_model(actor: ActorDep, session: SessionDep) -> EmbeddingIndexOut:
    """Deletes the installed model (409 `embedding_model.running` while one is fetched);
    the index stays and is brought up to date once a model is there again."""
    return await IndexService(session).remove(actor)
