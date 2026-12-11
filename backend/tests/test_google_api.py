"""Calls to Google with an access (plan M11 task 2, `core/google_api.py`): the token
renewed once, a revoked grant, waiting when Google asks (never "no access"), answers
bounded after unpacking, no redirect followed, Google's hosts only, no token in a
repr."""

import uuid

import pytest

from app.core import google_api
from app.core.google_api import (
    NotAuthorized,
    Throttled,
    TooLarge,
    Unavailable,
    access_for,
    call,
)
from app.modules.connectors.models import Connector, Purpose
from tests.factories_drive import (
    REFRESH,
    TOKEN,
    _drive_stub,
    _oauth_stub,
    drive_connected,
    drive_egress,
    drive_stub,
    fixed_access,
    oauth_stub,
)
from tests.factories_google import real_units
from tests.real_db import RealDb
from tests.support.google_drive_stub import DriveStub
from tests.support.oauth_stub import OAuthStub

__all__ = ["_drive_stub", "_oauth_stub", "drive_egress", "drive_stub", "oauth_stub"]

OLD = "ya29.expired-drive-token-0"
LIMIT = 64 * 1024


def _file(stub: DriveStub, file_id: str = "abc123") -> str:
    stub.state.add(file_id, "Notizen.txt", content=b"hallo")
    return f"{stub.base}/files/{file_id}"


async def _access_of(real_db: RealDb, connector_id: uuid.UUID) -> google_api.GoogleAccess:
    async with real_db.database.session_factory() as session:
        connector = await session.get(Connector, connector_id)
        assert connector is not None
        access = await access_for(session, connector, Purpose.DRIVE)
        await session.commit()
    return access


async def test_a_401_renews_once_and_retries(
    real_db: RealDb,
    drive_egress: DriveStub,
    oauth_stub: OAuthStub,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    real_units(real_db, monkeypatch)
    connector_id = await drive_connected(real_db, oauth_stub, token=OLD)
    url = _file(drive_egress)
    drive_egress.state.refused = {OLD}
    access = await _access_of(real_db, connector_id)
    access = google_api.GoogleAccess(
        access.connector_id, access.purpose, access.headers, access.renew, (drive_egress.origin,)
    )
    answer = await call(access, "GET", url, params={"supportsAllDrives": "true"}, max_bytes=LIMIT)
    assert answer.status == 200
    assert len(oauth_stub.state.token_requests("refresh_token")) == 1
    (fresh,) = oauth_stub.state.issued
    sent = [r.headers["authorization"] for r in drive_egress.state.requests()]
    assert sent == [f"Bearer {OLD}", f"Bearer {fresh}"]
    # Refused again after the renewal: not authorized, renewed only once.
    access, renewals = fixed_access(drive_egress, OLD)
    with pytest.raises(NotAuthorized):
        await call(access, "GET", url, params={"supportsAllDrives": "true"}, max_bytes=LIMIT)
    assert renewals.count == 1


async def test_a_revoked_grant_is_not_authorized(
    real_db: RealDb,
    drive_egress: DriveStub,
    oauth_stub: OAuthStub,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    real_units(real_db, monkeypatch)
    connector_id = await drive_connected(real_db, oauth_stub, token=OLD)
    url = _file(drive_egress)
    drive_egress.state.refused = {OLD}
    oauth_stub.state.refresh.pop(REFRESH)  # she revoked the grant at Google
    access = await _access_of(real_db, connector_id)
    access = google_api.GoogleAccess(
        access.connector_id, access.purpose, access.headers, access.renew, (drive_egress.origin,)
    )
    with pytest.raises(NotAuthorized) as refused:
        await call(access, "GET", url, params={"supportsAllDrives": "true"}, max_bytes=LIMIT)
    assert refused.value.code == "google.not_authorized"
    # Forgotten since: no access is built from it at all.
    async with real_db.database.session_factory() as session:
        connector = await session.get(Connector, connector_id)
        assert connector is not None
        with pytest.raises(NotAuthorized):
            await access_for(session, connector, Purpose.DRIVE)
        with pytest.raises(NotAuthorized):  # never for another purpose
            await access_for(session, connector, Purpose.MAIL)


async def test_throttling_carries_the_wait(drive_egress: DriveStub) -> None:
    url = _file(drive_egress)
    access, _ = fixed_access(drive_egress)
    params = {"supportsAllDrives": "true"}
    drive_egress.state.fail(429, "rateLimitExceeded", retry_after="7")
    with pytest.raises(Throttled) as waited:
        await call(access, "GET", url, params=params, max_bytes=LIMIT)
    assert waited.value.retry_after.total_seconds() == 7
    assert waited.value.code == "google.throttled"
    drive_egress.state.fail(403, "dailyLimitExceeded")
    with pytest.raises(Throttled) as waited:
        await call(access, "GET", url, params=params, max_bytes=LIMIT)
    assert waited.value.retry_after.total_seconds() == 3600
    drive_egress.state.fail(429, retry_after="9" * 20)  # never a huge timedelta
    with pytest.raises(Throttled) as waited:
        await call(access, "GET", url, params=params, max_bytes=LIMIT)
    assert waited.value.retry_after.total_seconds() == 3600


async def test_a_403_rate_limit_is_throttled_not_missing(drive_egress: DriveStub) -> None:
    url = _file(drive_egress)
    access, _ = fixed_access(drive_egress)
    for reason in ("rateLimitExceeded", "userRateLimitExceeded"):
        drive_egress.state.fail(403, reason)
        with pytest.raises(Throttled):  # even where 403 would mean "no such file"
            await call(
                access,
                "GET",
                url,
                params={"supportsAllDrives": "true"},
                max_bytes=LIMIT,
                allow=(403, 404),
            )
    drive_egress.state.fail(403, "forbidden")
    answer = await call(
        access, "GET", url, params={"supportsAllDrives": "true"}, max_bytes=LIMIT, allow=(403,)
    )
    assert answer.status == 403
    drive_egress.state.fail(403, "insufficientPermissions")  # the grant lacks the scope
    with pytest.raises(NotAuthorized):
        await call(
            access, "GET", url, params={"supportsAllDrives": "true"}, max_bytes=LIMIT, allow=(403,)
        )
    drive_egress.state.fail(500)
    with pytest.raises(Unavailable) as failed:
        await call(access, "GET", url, params={"supportsAllDrives": "true"}, max_bytes=LIMIT)
    assert failed.value.code == "google.http_500"


async def test_an_answer_over_the_cap_is_cut_and_refused(drive_egress: DriveStub) -> None:
    url = _file(drive_egress)
    access, _ = fixed_access(drive_egress)
    params = {"supportsAllDrives": "true"}
    drive_egress.state.huge = 5000
    with pytest.raises(TooLarge) as refused:
        await call(access, "GET", url, params=params, max_bytes=4096)
    assert refused.value.code == "google.too_large"
    # Packed, the same answer is small as sent and large once unpacked.
    drive_egress.state.packed, drive_egress.state.huge = True, 2_000_000
    with pytest.raises(TooLarge):
        await call(access, "GET", url, params=params, max_bytes=4096)
    # Packed and within the cap: read unpacked.
    drive_egress.state.huge = 10
    answer = await call(access, "GET", url, params=params, max_bytes=4096)
    assert answer.body.startswith(b'{"id": "abc123"')
    sent = drive_egress.state.requests()[-1].headers
    assert sent["accept-encoding"] == "gzip, deflate"
    assert sent["user-agent"].startswith("to-herd-cats-ai/")


async def test_a_slow_answer_ends_within_the_calls_time(drive_egress: DriveStub) -> None:
    url = _file(drive_egress)
    access, _ = fixed_access(drive_egress)
    drive_egress.state.huge, drive_egress.state.drip, drive_egress.state.chunk = 4000, 0.2, 100
    with pytest.raises(Unavailable) as failed:
        await call(
            access, "GET", url, params={"supportsAllDrives": "true"}, max_bytes=LIMIT, seconds=0.5
        )
    assert failed.value.code == "google.timeout"


async def test_no_redirect_is_followed(drive_egress: DriveStub) -> None:
    url = _file(drive_egress)
    access, _ = fixed_access(drive_egress)
    drive_egress.state.fail(302, location=f"{drive_egress.elsewhere}/files/abc123")
    with pytest.raises(Unavailable) as failed:
        await call(access, "GET", url, params={"supportsAllDrives": "true"}, max_bytes=LIMIT)
    assert failed.value.code == "google.http_302"
    assert [r.host for r in drive_egress.state.log] == ["drive.test"]


async def test_only_googles_hosts_are_called(drive_egress: DriveStub) -> None:
    _file(drive_egress)
    access, _ = fixed_access(drive_egress)
    with pytest.raises(Unavailable) as refused:
        await call(access, "GET", f"{drive_egress.elsewhere}/files/abc123", max_bytes=LIMIT)
    assert refused.value.code == "google.origin_refused"
    assert drive_egress.state.log == []
    # An access as `access_for` builds it reaches Google's API alone.
    assert google_api.GOOGLE_ORIGINS == ("https://www.googleapis.com",)
    plain = google_api.GoogleAccess(access.connector_id, "drive", access.headers, access.renew)
    with pytest.raises(Unavailable):
        await call(plain, "GET", f"{drive_egress.base}/files/abc123", max_bytes=LIMIT)
    assert drive_egress.state.log == []


async def test_the_access_shows_no_token_in_its_repr(
    real_db: RealDb, oauth_stub: OAuthStub, drive_egress: DriveStub
) -> None:
    connector_id = await drive_connected(real_db, oauth_stub)
    access = await _access_of(real_db, connector_id)
    # Built from the stored token alone: nothing asked while a transaction was open (I5).
    assert drive_egress.state.log == [] and oauth_stub.state.log == []
    assert TOKEN not in repr(access) and "Bearer" not in repr(access)
    assert TOKEN in (await access.headers())["Authorization"]
    answer = google_api.Answer(200, f'{{"token": "{TOKEN}"}}'.encode())
    assert TOKEN not in repr(answer)
