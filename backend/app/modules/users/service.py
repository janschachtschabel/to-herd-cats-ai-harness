"""People administration: create, change, deactivate, reactivate, list, and the
decision on a self-registered account awaiting approval (plan M9 task 5b: approve lets
the person in as the member they registered as; reject deletes the account, which was
never active, with what signing up created, so its address is free again (module
review M9a, N4); either needs the version read, 409 otherwise, and an owner for a
waiting account made owner). A waiting account is approved, never reactivated
(`users.awaiting_approval`), so every way in leaves its audit entry.

Every change is audited in the transaction that makes it. Writes for one organisation
are serialised (`lock_admin_writes`), so the version check, the email check and the
last-owner rule hold under concurrent requests. A new password is refused when it is
easy to guess (`core/password_check.py`) and hashed before that lock, with no database
connection held (`_hash`). Only an owner grants or revokes the
owner role, and only an owner changes an owner's password or (de)activates an owner.
"""

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, require
from app.core.access_events import access_changed
from app.core.clock import SYSTEM_CLOCK, Clock
from app.core.errors import Conflict, Forbidden, NotFound
from app.core.pagination import Page, PageParams, decode_id_cursor, id_page
from app.core.password_check import context_words, refuse_guessable
from app.core.principal import SystemRole
from app.core.security import hash_password_async
from app.modules.audit.recorder import changes, record, snapshot
from app.modules.auth.repository import SessionRepository
from app.modules.calendars.feed_ending import ROLE_GUEST, end_feeds_of_person
from app.modules.calendars.sync import standing
from app.modules.drive import ending as drive_ending
from app.modules.drive.models import PauseCode
from app.modules.mail import ending as mail_ending
from app.modules.mail.models import PauseCode as MailPause
from app.modules.obsidian.ending import end_connections_of_person
from app.modules.orgs.repository import OrganizationRepository
from app.modules.spaces.service import SpaceService
from app.modules.totp.repository import ChallengeRepository, TotpRepository
from app.modules.users.models import User
from app.modules.users.removal_repository import AccountRemoval
from app.modules.users.repository import UserRepository
from app.modules.users.schemas import UserCreate, UserUpdate

# What `user.updated` reports; a password change is its own entry, without values.
_AUDITED_FIELDS = ("name", "system_role", "locale")


class UserService:
    def __init__(self, session: AsyncSession, clock: Clock = SYSTEM_CLOCK) -> None:
        self.session = session
        self.clock = clock
        self.users = UserRepository(session)
        self.sessions = SessionRepository(session)

    async def create(self, actor: Actor, data: UserCreate) -> User:
        """The person and, in the same transaction, their personal space."""
        await require(self.session, actor, Action.USER_MANAGE)
        if _is_owner(data.system_role):
            _owner_only(actor)
        password_hash = await self._checked_hash(
            actor, data.password, email=data.email, name=data.name
        )
        await self.users.lock_admin_writes(actor.org_id)
        if await self.users.get_by_email(actor.org_id, data.email):
            raise Conflict(code="users.email_taken")
        user = User(
            org_id=actor.org_id,
            email=data.email.lower(),
            name=data.name,
            locale=data.locale,
            system_role=data.system_role,
            password_hash=password_hash,
        )
        await self.users.add(user)
        await SpaceService(self.session).create_personal(user)
        await self._audit(actor, "user.created", user, {"system_role": user.system_role})
        return user

    async def update(
        self,
        actor: Actor,
        user_id: uuid.UUID,
        data: UserUpdate,
        version: int,
        *,
        current_session: uuid.UUID | None = None,
    ) -> User:
        """A new password ends the person's sessions; someone changing their own keeps
        `current_session`, the one they are making the change with."""
        await require(self.session, actor, Action.USER_MANAGE)
        password_hash = None
        if data.password is not None:
            target = await self.users.get_current(actor.org_id, user_id)
            if target is None:
                raise NotFound(code="users.not_found")
            name = data.name or target.name
            password_hash = await self._checked_hash(
                actor, data.password, email=target.email, name=name
            )
        user = await self._current(actor, user_id)
        role_changes = data.system_role is not None and data.system_role != user.system_role
        if role_changes and (_is_owner(data.system_role) or _is_owner(user.system_role)):
            _owner_only(actor)
        if data.password is not None and _is_owner(user.system_role):
            _owner_only(actor)
        if user.version != version:
            raise Conflict(code="users.version_conflict")
        if data.system_role is not None and not _is_owner(data.system_role):
            await self._keep_an_owner(user)
        before = snapshot(user, _AUDITED_FIELDS)
        if data.name is not None:
            user.name = data.name
            await SpaceService(self.session).renamed_person(user, before["name"])
        if data.system_role is not None:
            user.system_role = data.system_role
        if data.locale is not None:
            user.locale = data.locale
        if password_hash is not None:
            user.password_hash = password_hash
            keep = current_session if actor.principal.id == user.id else None
            await self.sessions.delete_for_user(actor.org_id, user.id, keep=keep)
        user.version += 1
        await self.session.flush()
        if changed := changes(before, user):
            await self._audit(actor, "user.updated", user, {"changes": changed})
        if role_changes:  # rights such as `ai.use` follow the role: open clients reload
            await access_changed(self.session, actor, [user.id], space_id=None)
        if role_changes and user.system_role == SystemRole.GUEST:
            # a guest has no `calendar.feed`: her feeds end for good, after her row is
            # written, as on deactivation (module review M10a, B-4); nor `calendar.sync`
            now = self.clock.now()
            await end_feeds_of_person(self.session, actor, user.id, now, reason=ROLE_GUEST)
            await end_connections_of_person(self.session, actor, user.id, now, reason=ROLE_GUEST)
            await standing.pause_of(self.session, actor, user.id)
        elif role_changes and before["system_role"] == SystemRole.GUEST:
            await standing.resume_of(self.session, actor, user.id, self.clock.now())
        if data.password is not None:
            await self._audit(actor, "user.password_changed", user)
        return user

    async def sign_out(
        self, actor: Actor, user_id: uuid.UUID, *, current_session: uuid.UUID | None
    ) -> None:
        """Every session of the person ends (ASVS 5.0 V7.4.5); an administrator signing
        out themselves keeps `current_session`, the one they act with."""
        user = await self._activity_target(actor, user_id)
        keep = current_session if actor.principal.id == user.id else None
        await self.sessions.delete_for_user(actor.org_id, user.id, keep=keep)
        await self._audit(actor, "user.signed_out", user)

    async def deactivate(self, actor: Actor, user_id: uuid.UUID) -> None:
        """Deactivated people are logged out at once: all their sessions are deleted,
        and their calendar feeds end for good, audited (plan M10 decision 13, I15;
        `calendars/feed_ending.py`)."""
        user = await self._activity_target(actor, user_id)
        await self._keep_an_owner(user)
        await self.sessions.delete_for_user(actor.org_id, user.id)
        if user.is_active:
            user.is_active = False
            user.version += 1
            await self.session.flush()
            await self._audit(actor, "user.deactivated", user)
        # After her row is written: a feed made meanwhile (which holds her row FOR SHARE
        # until it commits) is ended too, or sees her inactive (`feeds.create`).
        await end_feeds_of_person(self.session, actor, user.id, self.clock.now())
        await end_connections_of_person(self.session, actor, user.id, self.clock.now())
        await standing.pause_of(self.session, actor, user.id)  # kept, not synced
        await drive_ending.pause(self.session, actor, PauseCode.USER_DEACTIVATED, owner_id=user.id)
        await mail_ending.pause(self.session, actor, MailPause.USER_DEACTIVATED, owner_id=user.id)

    async def reset_totp(self, actor: Actor, user_id: uuid.UUID) -> None:
        """The person's TOTP and recovery codes are gone (a lost device, ASVS 5.0
        V6.4.4: the admin makes sure who asks, as when the account was made), and so
        are their sign-ins waiting for a code; they sign in with the password alone
        until they set it up again. Audited when there was something to reset."""
        user = await self._activity_target(actor, user_id)
        if await TotpRepository(self.session, actor.org_id).remove(user.id):
            await ChallengeRepository(self.session).delete_for_users(actor.org_id, [user.id])
            await self._audit(actor, "user.totp_reset", user)

    async def reactivate(self, actor: Actor, user_id: uuid.UUID) -> None:
        """The person can log in again; idempotent."""
        user = await self._activity_target(actor, user_id)
        if user.awaiting_approval_since is not None:
            raise Conflict(code="users.awaiting_approval")
        if not user.is_active:
            user.is_active = True
            user.version += 1
            await self.session.flush()
            await self._audit(actor, "user.reactivated", user)
            await standing.resume_of(self.session, actor, user.id, self.clock.now())
            await drive_ending.resume_person(self.session, actor, user.id)
            await mail_ending.resume_person(self.session, actor, user.id)

    async def approve_signup(self, actor: Actor, user_id: uuid.UUID, version: int) -> User:
        """A self-registered account is active from now on, as the role it has
        (signing up gave member)."""
        user = await self._waiting(actor, user_id, version)
        user.awaiting_approval_since = None
        user.is_active = True
        user.version += 1
        await self.session.flush()
        await self._audit(actor, "user.signup_approved", user)
        return user

    async def reject_signup(self, actor: Actor, user_id: uuid.UUID, version: int) -> None:
        """A self-registered account is deleted: it never was active. The audit entry
        `user.signup_rejected` keeps its id only."""
        user = await self._waiting(actor, user_id, version)
        await self._audit(actor, "user.signup_rejected", user)
        await drive_ending.end_person(self.session, actor, user.id)  # revoked first
        await mail_ending.end_person(self.session, actor, user.id)
        await AccountRemoval(self.session).delete_never_active(actor.org_id, user.id)
        self.session.expunge(user)

    async def _waiting(self, actor: Actor, user_id: uuid.UUID, version: int) -> User:
        """The account awaiting approval, at the version read; an owner's to decide
        when it was made owner meanwhile."""
        user = await self._activity_target(actor, user_id)
        if user.version != version:
            raise Conflict(code="users.version_conflict")
        if user.awaiting_approval_since is None:
            raise Conflict(code="users.not_pending")
        return user

    async def list(
        self, actor: Actor, params: PageParams, *, pending: bool = False
    ) -> tuple[Page[User], set[uuid.UUID]]:
        """A page of people, and which of them have TOTP on."""
        await require(self.session, actor, Action.USER_MANAGE)
        after = decode_id_cursor(params.cursor) if params.cursor else None
        rows = await self.users.page(actor.org_id, after, params.limit + 1, pending=pending)
        page = id_page(rows, params.limit, lambda u: u.id)
        totps = TotpRepository(self.session, actor.org_id)
        return page, await totps.enabled_among([u.id for u in page.items])

    async def count_pending(self, actor: Actor) -> int:
        await require(self.session, actor, Action.USER_MANAGE)
        return await self.users.count_pending(actor.org_id)

    async def _checked_hash(
        self, actor: Actor, password: str | None, *, email: str, name: str
    ) -> str | None:
        """The hash of a new password that is not easy to guess (422 otherwise)."""
        if password is None:
            return None
        org = await OrganizationRepository(self.session).get(actor.org_id)
        await refuse_guessable(password, context_words(org_name=org.name, email=email, name=name))
        return await self._hash(password)

    async def _hash(self, password: str | None) -> str | None:
        """Hash before any lock is taken, with no connection held: the transaction so
        far has only read (the permission check), so it is ended first."""
        if password is None:
            return None
        await self.session.commit()
        return await hash_password_async(password)

    async def _audit(
        self, actor: Actor, action: str, user: User, details: dict[str, Any] | None = None
    ) -> None:
        await record(self.session, actor, action, "user", user.id, details)

    async def _current(self, actor: Actor, user_id: uuid.UUID) -> User:
        """The person as committed now, with the organisation's admin writes locked and
        the person's row held (no sign-in opens a session meanwhile)."""
        await self.users.lock_admin_writes(actor.org_id)
        user = await self.users.hold(actor.org_id, user_id)
        if user is None:
            raise NotFound(code="users.not_found")
        return user

    async def _activity_target(self, actor: Actor, user_id: uuid.UUID) -> User:
        await require(self.session, actor, Action.USER_MANAGE)
        user = await self._current(actor, user_id)
        if _is_owner(user.system_role):
            _owner_only(actor)
        return user

    async def _keep_an_owner(self, user: User) -> None:
        """`user` is about to stop being an active owner: there must be another one."""
        if not _is_owner(user.system_role) or not user.is_active:
            return
        if await self.users.count_active_owners(user.org_id) <= 1:
            raise Conflict(code="users.last_owner")


def _is_owner(role: SystemRole | str | None) -> bool:
    """The owner role is a business rule of the people administration, on top of
    `user.manage`: only an owner grants, revokes or touches it."""
    return role == SystemRole.OWNER


def _owner_only(actor: Actor) -> None:
    if not _is_owner(actor.system_role):
        raise Forbidden(code="users.owner_only")
