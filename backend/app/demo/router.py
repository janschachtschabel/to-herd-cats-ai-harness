"""The demo's load in the administration (plan Schlusspaket Task 3): `/api/admin/demo`,
only for `backup.manage` (owners) while HERD_DEMO_ENABLED; anyone else gets 404
`backup.not_found`, as for an unknown backup. The load runs in this process
(`request.app.state.demo`, a `runner.DemoRunner`)."""

from fastapi import APIRouter, Depends, Request, status

from app.demo.models import DemoLoad
from app.demo.schemas import (
    DemoLoadIn,
    DemoLoadOut,
    DemoOut,
    DemoPersonOut,
    PersonRefOut,
    ShownState,
)
from app.demo.service import DemoService, DemoView
from app.modules.auth.deps import ActorDep, SessionDep, SettingsDep

INTERRUPTED = "demo.interrupted"


async def demo_guard(actor: ActorDep, session: SessionDep, settings: SettingsDep) -> None:
    """The switch and `backup.manage`, judged before a body is read (review RW2-1): a
    body that does not validate is answered 404 `backup.not_found` too, never naming
    the route's fields to someone who should learn nothing."""
    await DemoService(session, settings).guard(actor)


router = APIRouter(prefix="/admin/demo", tags=["demo"], dependencies=[Depends(demo_guard)])


def _load_out(load: DemoLoad, shown: ShownState, view: DemoView) -> DemoLoadOut:
    requester = view.requested_by
    interrupted = shown == "interrupted"
    return DemoLoadOut(
        state=shown,
        step=load.step,
        started_at=load.started_at,
        finished_at=load.finished_at,
        error_code=INTERRUPTED if interrupted else load.error_code,
        archive=view.archive,
        agents=load.agents,
        requested_by=PersonRefOut(
            id=load.requested_by, name=requester.name if requester is not None else ""
        ),
    )


def _out(view: DemoView) -> DemoOut:
    load = view.load
    return DemoOut(
        fresh=view.fresh,
        backup_possible=view.backup_possible,
        load=_load_out(load, view.shown or "running", view) if load is not None else None,
        people=[
            DemoPersonOut(id=p.id, name=p.name, email=p.email, active=p.is_active)
            for p in view.people
        ],
    )


@router.get("", response_model=DemoOut)
async def demo_state(actor: ActorDep, session: SessionDep, settings: SettingsDep) -> DemoOut:
    """Whether the demo is there, under way or failed, and whether loading it needs
    the typed word and a backup first (`fresh`)."""
    return _out(await DemoService(session, settings).view(actor))


@router.post("", response_model=DemoLoadOut, status_code=status.HTTP_202_ACCEPTED)
async def load_demo(
    body: DemoLoadIn,
    request: Request,
    actor: ActorDep,
    session: SessionDep,
    settings: SettingsDep,
) -> DemoLoadOut:
    """Load the demo: a backup first where one can be made, then the people, „Team
    Nord“ and its content through the public API; `backup.changed` tells each step.
    409 `demo.running`, `demo.exists`, `demo.backup_required`, `backup.already_running`;
    422 `demo.password_invalid`, `demo.confirm_required`."""
    service = DemoService(session, settings)
    password = body.people_password.get_secret_value()
    await service.load(actor, password, body.confirm, request.app.state.demo, body.language)
    view = await service.view(actor)
    assert view.load is not None
    return _load_out(view.load, view.shown or "running", view)


@router.post("/lock-people", response_model=DemoOut)
async def lock_demo_people(actor: ActorDep, session: SessionDep, settings: SettingsDep) -> DemoOut:
    """Deactivate the demo people (their sessions end); idempotent."""
    return _out(await DemoService(session, settings).lock_people(actor))
