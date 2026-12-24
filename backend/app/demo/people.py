"""How the demo's people present themselves to the team: each writes their own position
and introduction, as a person does in the profile."""

import httpx

from app.demo.api import Locale, call

PROFILES: dict[Locale, dict[str, tuple[str, str]]] = {
    "de": {
        "anna": (
            "Leitung Team Nord",
            "Ich leite das Team Nord und plane die Sprints.\n"
            "Frag mich, wenn du nicht weißt, wer etwas entscheidet.",
        ),
        "ben": (
            "Projektarbeit und Technik",
            "Ich kümmere mich um das Projekt Kranich und alles, was dabei klemmt.\n"
            "Am besten erreichst du mich vormittags im Kanal.",
        ),
        "clara": (
            "Zahlen und Berichte",
            "Ich sammle die Zahlen für die Quartalsberichte und lese im Handbuch mit.",
        ),
    },
    "en": {
        "anna": (
            "Head of Team North",
            "I lead Team North and plan the sprints.\n"
            "Ask me when you do not know who decides something.",
        ),
        "ben": (
            "Projects and technology",
            "I look after Project Crane and whatever gets stuck there.\n"
            "You reach me best in the channel, in the morning.",
        ),
        "clara": (
            "Figures and reports",
            "I collect the figures for the quarterly reports and follow the handbook.",
        ),
    },
}


async def introduce(people: dict[str, httpx.AsyncClient], *, locale: Locale) -> None:
    for key, (position, introduction) in PROFILES[locale].items():
        user = (await call(people[key], "GET", "/api/auth/me"))["user"]
        body = {"position": position, "introduction": introduction, "version": user["version"]}
        await call(people[key], "PATCH", "/api/auth/me", body)
