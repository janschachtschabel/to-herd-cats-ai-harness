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
        "david": (
            "Leitung Kundenservice",
            "Bei mir landen Fragen und Störungen unserer Kundinnen und Kunden.\n"
            "Dringendes bitte anrufen, alles andere in den Kanal.",
        ),
        "eva": (
            "IT und Kundenservice",
            "Ich richte Rechner und Zugänge ein und löse Störungen.\n"
            "Verdächtige E-Mails bitte sofort an mich.",
        ),
        "farid": (
            "Projektarbeit",
            "Neu im Team. Ich prüfe die Daten für das Projekt Kranich.\n"
            "Vorher habe ich in einem Lager Schichten geplant.",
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
        "david": (
            "Head of customer service",
            "Our customers' questions and faults end up with me.\n"
            "Please call if it is urgent, everything else goes into the channel.",
        ),
        "eva": (
            "IT and customer service",
            "I set up computers and access and fix faults.\n"
            "Please send me suspicious e-mails at once.",
        ),
        "farid": (
            "Project work",
            "New to the team. I check the data for Project Crane.\n"
            "Before that I planned shifts in a warehouse.",
        ),
    },
}


async def introduce(people: dict[str, httpx.AsyncClient], *, locale: Locale) -> None:
    for key, client in people.items():
        position, introduction = PROFILES[locale][key]
        user = (await call(client, "GET", "/api/auth/me"))["user"]
        body = {"position": position, "introduction": introduction, "version": user["version"]}
        await call(client, "PATCH", "/api/auth/me", body)
