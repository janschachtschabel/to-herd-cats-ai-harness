"""The skill routers' gate as a dependency (review RM-11): whoever sees nothing of
skills (`base.gate`: no `ai.use`, no `skill.manage`) is answered 404 before the path,
the query or the body is judged, so a bad request names no field to her (as the demo's
routes, review RW2-1). The services keep their own `base.gate` for other callers."""

from fastapi import Depends
from fastapi.params import Depends as DependsParam

from app.core.errors import NotFound
from app.modules.auth.deps import ActorDep, SessionDep
from app.modules.skills import base


async def skill_gate(actor: ActorDep, session: SessionDep) -> None:
    """404 `skill.not_found`."""
    await base.gate(session, actor)


async def proposal_gate(actor: ActorDep, session: SessionDep) -> None:
    """404 `skill_proposal.not_found`, as a proposal by id answers to her anyway."""
    try:
        await base.gate(session, actor)
    except NotFound:
        raise NotFound(code="skill_proposal.not_found") from None


SKILL_GATE: list[DependsParam] = [Depends(skill_gate)]
PROPOSAL_GATE: list[DependsParam] = [Depends(proposal_gate)]
