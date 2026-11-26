"""Plan M10 task 18 after review R18-3: `read_event` names each attendee with kind,
role and answer; an address is never shown, an unnamed one is "external attendee
<n>", so the model can tell two apart."""

from tests.factories_agent_calendar import ctx_in, event_in, read_event, team
from tests.factories_agents import Bench
from tests.factories_invitations import invite, person
from tests.factories_spaces import MakeSpace


async def test_attendees_carry_kind_role_and_answer_never_an_address(
    bench: Bench, make_space: MakeSpace
) -> None:
    s = await team(bench, make_space, name="S")
    made = await event_in(bench, s.calendar, title="Planung")
    await invite(
        bench.people.alice,
        {"id": made},
        person(bench.people.users["bob"], "optional"),
        {"type": "email", "email": "erste@example.org"},
        {"type": "email", "email": "zweite@example.org"},
        {"type": "email", "email": "eva@example.org", "name": "Eva Extern"},
    )
    text = (await read_event(await ctx_in(bench), made)).text
    (line,) = [line for line in text.splitlines() if line.startswith("attendees: ")]
    assert "(user, optional, needs_action)" in line
    assert "external attendee 1 (external, required, needs_action)" in line
    assert "external attendee 2 (external, required, needs_action)" in line
    assert "Eva Extern (external, required, needs_action)" in line
    assert "@example.org" not in text
