"""iCalendar files for import and export tests (plan M10 task 7b): `ics` wraps VEVENTs
into a calendar, `vevent` writes one, `import_ics` posts a file to a calendar and
`export_ics` reads a calendar's export back."""

from typing import Any

from httpx import AsyncClient, Response


def vevent(uid: str, *lines: str, start: str = "20261123T100000", hours: int = 1) -> str:
    """A VEVENT in Berlin time (start `start`, `hours` long) with extra `lines`."""
    end_hour = int(start[9:11]) + hours
    end = f"{start[:9]}{end_hour:02d}{start[11:]}"
    body = "\r\n".join(
        [
            "BEGIN:VEVENT",
            f"UID:{uid}",
            "DTSTAMP:20261101T000000Z",
            f"DTSTART;TZID=Europe/Berlin:{start}",
            f"DTEND;TZID=Europe/Berlin:{end}",
            *lines,
            "END:VEVENT",
        ]
    )
    return body + "\r\n"


def ics(*events: str) -> bytes:
    head = "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//test//test//EN\r\n"
    return (head + "".join(events) + "END:VCALENDAR\r\n").encode()


async def import_file(client: AsyncClient, calendar_id: object, data: bytes) -> Response:
    return await client.post(
        f"/api/calendars/{calendar_id}/import",
        content=data,
        headers={"Content-Type": "text/calendar"},
    )


async def import_ics(client: AsyncClient, calendar_id: object, data: bytes) -> dict[str, Any]:
    r = await import_file(client, calendar_id, data)
    assert r.status_code == 200, r.text
    result: dict[str, Any] = r.json()
    return result


async def export_ics(client: AsyncClient, calendar_id: object) -> bytes:
    r = await client.get(f"/api/calendars/{calendar_id}/export.ics")
    assert r.status_code == 200, r.text
    assert r.headers["content-type"].startswith("text/calendar")
    return r.content
