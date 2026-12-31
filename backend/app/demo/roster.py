"""The demo's people and the team space „Team Nord“ („Team North“): `PEOPLE` always,
`COLLEAGUES` with the part `company`. Each: name, address, role in the space."""

from typing import TYPE_CHECKING

import httpx

from app.demo.api import DemoFailed, call
from app.demo.parts import SPACE

if TYPE_CHECKING:
    from app.demo.build import Seeded

Roster = dict[str, tuple[str, str, str]]

PEOPLE: Roster = {
    "anna": ("Anna Nord", "anna.nord@demo.example", "moderator"),
    "ben": ("Ben Berg", "ben.berg@demo.example", "editor"),
    "clara": ("Clara Klein", "clara.klein@demo.example", "viewer"),
}
COLLEAGUES: Roster = {
    "david": ("David Demir", "david.demir@demo.example", "viewer"),
    "eva": ("Eva Engel", "eva.engel@demo.example", "editor"),
    "farid": ("Farid Faris", "farid.faris@demo.example", "editor"),
}
EVERYONE: Roster = PEOPLE | COLLEAGUES


class DemoExists(Exception):
    """The demo people exist already: the demo ran on this installation before."""


def roster(built: frozenset[str]) -> Roster:
    return EVERYONE if "company" in built else PEOPLE


async def make_people(
    admin: httpx.AsyncClient, people: Roster, password: str, seeded: "Seeded"
) -> None:
    for key, (name, email, _role) in people.items():
        body = {
            "name": name,
            "email": email,
            "password": password,
            "system_role": "member",
            "locale": seeded.locale,
        }
        response = await admin.post("/api/admin/users", json=body)
        if response.status_code == 409:
            raise DemoExists(email)
        if response.status_code != 201:
            raise DemoFailed(f"POST /api/admin/users: {response.status_code}")
        seeded.ids[key], seeded.emails[key] = str(response.json()["id"]), email


async def make_space(admin: httpx.AsyncClient, people: Roster, seeded: "Seeded") -> None:
    body = {"name": SPACE[seeded.locale], "kind": "team"}
    space = await call(admin, "POST", "/api/spaces", body)
    seeded.space_id = str(space["id"])
    for key, (_name, _email, role) in people.items():
        member = {"member_type": "user", "member_id": seeded.ids[key], "role": role}
        await call(admin, "PUT", f"/api/spaces/{seeded.space_id}/members", member)
