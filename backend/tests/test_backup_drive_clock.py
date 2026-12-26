"""The copies in Google Drive go on by themselves once a clock that ran ahead is right
again: neither the row's next look nor the copies made meanwhile hold them up."""

from datetime import timedelta

from tests.factories_backup_drive import (
    DRIVE,
    Bench,
    _copies_stub,
    _oauth_stub,
    bench,
    copies_google,
    copies_stub,
    oauth_stub,
    public_url,
)

__all__ = [
    "_copies_stub",
    "_oauth_stub",
    "bench",
    "copies_google",
    "copies_stub",
    "oauth_stub",
    "public_url",
]


async def test_the_copies_go_on_once_a_clock_that_ran_ahead_is_right_again(bench: Bench) -> None:
    await bench.connect()
    await bench.archive(1)
    right = bench.clock.now()
    bench.clock.set(right + timedelta(days=365))
    assert await bench.loop.round()  # one round with the wrong clock
    bench.clock.set(right)
    name = await bench.archive(30)
    for _ in range(14):  # two weeks with the right clock
        bench.clock.advance(timedelta(days=1))
        await bench.loop.round()
    assert name + ".enc" in [c.name for c in bench.google.state.copies()]


async def test_copies_dated_ahead_do_not_take_the_places_of_the_right_ones(bench: Bench) -> None:
    await bench.connect()
    version = (await bench.copying())["version"]
    r = await bench.owner.put(f"{DRIVE}/settings", json={"keep": 3, "version": version})
    assert r.status_code == 200
    right = bench.clock.now()
    ahead = 24 * 365 * 3
    for day in range(3):  # three backups made and copied while the clock ran ahead
        await bench.archive(ahead + 24 * day)
        bench.clock.set(right + timedelta(days=365 * 3 + day + 30))
        await bench.loop.round()
    bench.clock.set(right)
    assert (await bench.owner.post(f"{DRIVE}/copy")).status_code == 202
    names = []
    for day in range(3):
        names.append(await bench.archive(24 * day))
        await bench.work()
    there = [c.name for c in bench.google.state.copies()]
    assert {n + ".enc" for n in names} <= set(there)
