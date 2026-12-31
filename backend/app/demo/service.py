"""Loading the demo from the administration (plan Schlusspaket Task 3, decisions 1 to 8).

Only an owner (`backup.manage`) and only while HERD_DEMO_ENABLED: anyone else, an
admin too, is answered like an unknown backup (404 `backup.not_found`, S3).

- `view`: the row (a `running` one whose process ended reads `interrupted`: begun
  `STALE` ago, or a backup restored since it began; `restored` when that backup was the
  one made before it, the row still at `backup`), whether the installation is
  fresh, whether a backup can be made, and the demo people that exist.
- `load`: refused while one runs (409 `demo.running`) or once the demo is there (409
  `demo.exists`: a row `done`, or one of the six addresses taken; after `failed` or
  `interrupted` only once the backup before it was restored); then the password by the
  app's rules (422 `demo.password_invalid`, the rule in `details.reason`); an
  installation that is not fresh needs the typed word (422 `demo.confirm_required`) and
  a backup directory (409 `demo.backup_required`). Wherever a backup can be made
  (`backups/place.backup_possible`: the directory there and writable, review RM-3) it is
  requested first (`BackupAdmin.request`, audited as hers). The row is written
  `running` (the unique index decides a race: 409 `demo.running`), audited
  `demo.load_requested`, committed, and only then the runner's task starts.
- `lock_people`: the active demo people deactivated (`UserService.deactivate`: their
  sessions end), audited `demo.people_locked` with the count.

The password lives in this request and the task's memory alone (S1)."""

import uuid
from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor
from app.core.clock import SYSTEM_CLOCK, Clock
from app.core.config import Settings
from app.core.errors import Conflict, NotFound, ValidationFailed
from app.core.password_check import context_words, refuse_guessable
from app.core.password_rule import PASSWORD_MIN_LENGTH
from app.demo.api import Locale
from app.demo.models import DemoLoad, DemoState
from app.demo.repository import DemoRepository
from app.demo.roster import EVERYONE
from app.demo.runner import DemoBusy, DemoRunner
from app.demo.schemas import ShownState
from app.demo.standing import standing
from app.modules.audit.recorder import record
from app.modules.backups.guard import require_backup_manage
from app.modules.backups.live import tell_managers
from app.modules.backups.place import backup_possible
from app.modules.backups.service import BackupAdmin
from app.modules.orgs.repository import OrganizationRepository
from app.modules.users.models import User
from app.modules.users.service import UserService

CLOCK: Clock = SYSTEM_CLOCK  # tests set one of their own
STALE = timedelta(minutes=60)  # beyond the backup's wait and the build (review RW2-3)
CONFIRM = "demo.example"
EMAILS = tuple(email for _name, email, _role in EVERYONE.values())


@dataclass(frozen=True, slots=True)
class DemoView:
    fresh: bool
    backup_possible: bool
    load: DemoLoad | None
    shown: ShownState | None  # the load's state as shown (`interrupted` derived)
    archive: str | None  # the way back, only while its file is there (review G3-1)
    requested_by: User | None
    people: list[User]


class DemoService:
    def __init__(self, session: AsyncSession, settings: Settings) -> None:
        self.session = session
        self.settings = settings
        self.repo = DemoRepository(session)

    async def view(self, actor: Actor) -> DemoView:
        await self.guard(actor)
        load = await self.repo.get(actor.org_id)
        requester = await self.repo.person(actor.org_id, load.requested_by) if load else None
        return DemoView(
            fresh=(await standing(self.session, actor.org_id)).fresh,
            backup_possible=backup_possible(self.settings),
            load=load,
            shown=await self._shown(load) if load else None,
            archive=self._way_back(load),
            requested_by=requester,
            people=await self.repo.people(actor.org_id, EMAILS),
        )

    def _way_back(self, load: DemoLoad | None) -> str | None:
        """The archive before the load, if it is still in the backup directory: one
        removed by hand (or before review G3-1, by retention) is no way back."""
        if load is None or load.archive is None:
            return None
        try:
            return load.archive if (self.settings.backup_dir / load.archive).is_file() else None
        except OSError:
            return None

    async def load(
        self,
        actor: Actor,
        password: str,
        confirm: str | None,
        runner: DemoRunner,
        language: Locale | None = None,
    ) -> DemoLoad:
        await self.guard(actor)
        await self._not_there(actor)
        await self._checked(actor, password)
        fresh = (await standing(self.session, actor.org_id)).fresh
        if not fresh and confirm != CONFIRM:
            raise ValidationFailed(code="demo.confirm_required")
        possible = backup_possible(self.settings)
        if not fresh and not possible:
            raise Conflict(code="demo.backup_required")
        try:  # no await between the look and the claim: one step in this process
            claim = runner.claim()
        except DemoBusy:
            raise Conflict(code="demo.running") from None
        try:
            backup = None
            if possible:
                backup = (await BackupAdmin(self.session, self.settings).request(actor)).id
            load = await self._write(actor, backup)
            details = {"fresh": fresh, "backup_id": str(backup) if backup else None}
            await record(self.session, actor, "demo.load_requested", "demo_load", load.id, details)
            await tell_managers(self.session, actor.org_id, None)
            await self.session.commit()  # the row and its audit before the task runs
        except BaseException:
            claim.release()
            raise
        owner_id = actor.principal.id
        claim.start(actor.org_id, load.id, load.started_at, owner_id, password, backup, language)
        return load

    async def lock_people(self, actor: Actor) -> DemoView:
        await self.guard(actor)
        people = [p for p in await self.repo.people(actor.org_id, EMAILS) if p.is_active]
        users = UserService(self.session, CLOCK)
        for person in people:
            await users.deactivate(actor, person.id)
        if people:
            details = {"count": len(people)}
            await record(
                self.session, actor, "demo.people_locked", "organization", actor.org_id, details
            )
            await tell_managers(self.session, actor.org_id, None)
        return await self.view(actor)

    async def guard(self, actor: Actor) -> None:
        if not self.settings.demo_enabled:
            raise NotFound(code="backup.not_found")
        await require_backup_manage(self.session, actor)

    async def _shown(self, load: DemoLoad) -> ShownState:
        if load.state == DemoState.DONE:
            return "done"
        if load.state == DemoState.FAILED:
            return "failed"
        if await self.repo.restored_since(load.org_id, load.started_at):
            # The archive made before the load holds its row at `backup` (review RM-9).
            return "restored" if load.step == "backup" else "interrupted"
        if load.started_at < CLOCK.now() - STALE:
            return "interrupted"
        return "running"

    async def _not_there(self, actor: Actor) -> None:
        load = await self.repo.get(actor.org_id)
        if load is not None and await self._shown(load) == "running":
            raise Conflict(code="demo.running")
        if load is not None and load.state == DemoState.DONE:
            raise Conflict(code="demo.exists")
        if await self.repo.people(actor.org_id, EMAILS):
            raise Conflict(code="demo.exists")

    async def _checked(self, actor: Actor, password: str) -> None:
        """The app's rules for a new password, against each demo person's context."""
        if len(password) < PASSWORD_MIN_LENGTH:
            raise _invalid("auth.password_too_short")
        org = await OrganizationRepository(self.session).get(actor.org_id)
        words = [
            word
            for name, email, _role in EVERYONE.values()
            for word in context_words(org_name=org.name, email=email, name=name)
        ]
        try:
            await refuse_guessable(password, words)
        except ValidationFailed as refused:
            raise _invalid(refused.code) from None

    async def _write(self, actor: Actor, backup: uuid.UUID | None) -> DemoLoad:
        values = {
            "state": DemoState.RUNNING,
            "step": "backup" if backup else "people",
            "requested_by": actor.principal.id,
            "started_at": CLOCK.now(),
            "finished_at": None,
            "error_code": None,
            "archive": None,
            "agents": None,
        }
        before = await self.repo.get(actor.org_id, lock=True)
        if before is None:
            if await self.repo.add({"org_id": actor.org_id, **values}) is None:
                raise Conflict(code="demo.running")  # another request won the race
        elif before.state == DemoState.RUNNING and await self._shown(before) == "running":
            raise Conflict(code="demo.running")  # it began while this one was checked
        elif before.state == DemoState.DONE:
            raise Conflict(code="demo.exists")
        else:
            await self.repo.reset(actor.org_id, before.id, **values)
        load = await self.repo.get(actor.org_id)
        assert load is not None
        return load


def _invalid(reason: str) -> ValidationFailed:
    return ValidationFailed(code="demo.password_invalid", details={"reason": reason})
