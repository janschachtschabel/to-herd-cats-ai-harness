"""What a person changes about themselves: their language, their time zone (an IANA
name from `calendars/zones.py`, or none), their password and how the team sees them:
name, position, introduction and picture. The audit log keeps the name before and after
(people are called by it); of the others only that they changed, never what they say.

No right is needed beyond acting at all (a deactivated person does not act). The
person's row is locked like an administrator's change of it, so the version check
holds against both. A password change needs the current password (failed attempts
are limited like logins), may not be easy to guess (`core/password_check.py`) and
ends every other session of the person; its hashing
runs with no connection and no lock held (checked again under the lock afterwards).
"""

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor
from app.core.errors import Conflict, NotFound, RateLimited, ValidationFailed
from app.core.password_check import context_words, refuse_guessable
from app.core.ratelimit import RateLimiter
from app.core.security import hash_password_async, verify_password_async
from app.modules.audit.recorder import changes, record, snapshot
from app.modules.auth.repository import SessionRepository
from app.modules.calendars import zones
from app.modules.orgs.repository import OrganizationRepository
from app.modules.spaces.service import SpaceService
from app.modules.users import photo
from app.modules.users.models import User
from app.modules.users.photo_repository import PhotoRepository
from app.modules.users.repository import UserRepository
from app.modules.users.schemas import ProfileUpdate

PRESENTATION = ("position", "introduction")


class ProfileService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.users = UserRepository(session)

    async def update(self, actor: Actor, data: ProfileUpdate, version: int) -> User:
        user = await self._me_at(actor, version)
        before = snapshot(user, ("locale", "time_zone", "name"))
        said = snapshot(user, PRESENTATION)
        for field in ("locale", "name", *PRESENTATION):
            if (value := getattr(data, field)) is not None:
                setattr(user, field, value)
        await SpaceService(self.session).renamed_person(user, before["name"])
        if "time_zone" in data.model_fields_set:
            if data.time_zone is not None and data.time_zone not in zones.names():
                raise ValidationFailed(code="users.invalid_time_zone")
            user.time_zone = data.time_zone
        await self._changed(actor, user, changes(before, user), sorted(changes(said, user)))
        return user

    async def set_photo(self, actor: Actor, data: bytes | None, version: int) -> User:
        """The picture, a JPEG `users/photo.clean` returned; None takes it away."""
        user = await self._me_at(actor, version)
        tag = photo.tag_of(data) if data is not None else None
        if tag != user.photo_tag:
            await PhotoRepository(self.session).put(actor.org_id, user.id, data)
            user.photo_tag = tag
            await self._changed(actor, user, {}, ["photo"])
        return user

    async def _changed(
        self, actor: Actor, user: User, changed: dict[str, Any], fields: list[str]
    ) -> None:
        if not changed and not fields:
            return
        user.version += 1
        await self.session.flush()
        details: dict[str, Any] = {"changes": changed} if changed else {}
        if fields:
            details["fields"] = fields
        await record(self.session, actor, "user.updated", "user", user.id, details)

    async def change_password(
        self,
        actor: Actor,
        current: str,
        new: str,
        *,
        keep_session: uuid.UUID | None,
        failures_per_minute: int,
    ) -> None:
        limiter = RateLimiter(self.session, limit=failures_per_minute)
        attempt = await limiter.acquire(f"password-fail:{actor.principal.id}")  # commits
        if attempt is None:
            raise RateLimited(code="auth.too_many_attempts")
        user = await self.users.get_current(actor.org_id, actor.principal.id)
        if user is None:  # an agent, or a person deleted meanwhile
            raise NotFound(code="users.not_found")
        checked = user.password_hash
        # Hash with no connection and no lock held; take the lock afterwards.
        await self.session.commit()
        if checked is None or not await verify_password_async(checked, current):
            raise ValidationFailed(code="auth.wrong_password")
        org = await OrganizationRepository(self.session).get(actor.org_id)
        words = context_words(org_name=org.name, email=user.email, name=user.name)
        await refuse_guessable(new, words)
        new_hash = await hash_password_async(new)
        user = await self._me(actor)
        if user.password_hash != checked:  # changed meanwhile (another tab, an admin)
            raise Conflict(code="users.version_conflict")
        await limiter.release(attempt)
        user.password_hash = new_hash
        user.version += 1
        await self.session.flush()
        await SessionRepository(self.session).delete_for_user(
            actor.org_id, user.id, keep=keep_session
        )
        await record(self.session, actor, "user.password_changed", "user", user.id)

    async def _me_at(self, actor: Actor, version: int) -> User:
        user = await self._me(actor)
        if user.version != version:
            raise Conflict(code="users.version_conflict")
        return user

    async def _me(self, actor: Actor) -> User:
        await self.users.lock_admin_writes(actor.org_id)
        user = await self.users.hold(actor.org_id, actor.principal.id)
        if user is None:  # an agent, or a person deleted meanwhile
            raise NotFound(code="users.not_found")
        return user
