"""What the demo's tickets say (`tickets.py`, and `sprints.py`, `drive.py` and
`automations.py` by these names), per language. The space's default statuses are made
in German by the database; an English demo renames them (`renames`, by category)."""

from dataclasses import dataclass

from app.demo.api import Locale


@dataclass(frozen=True)
class TicketTexts:
    renames: tuple[tuple[str, str], ...]  # (category, name) of the default statuses
    in_work: str
    done: str
    review: str
    discarded: str
    blocked: str  # the status the demo adds after `in_work`
    crane: str  # the project's tag
    finance: str
    epic: str
    epic_text: str
    kickoff: str
    forecast: str
    figures: str
    figures_text: str
    room: str
    template: str
    cost: str
    bug: str
    bug_text: str
    attendees: str
    card: str  # {key}: a ticket key in the project's channel
    question: str  # {mention}
    answer: str
    note: str


TEXTS: dict[Locale, TicketTexts] = {
    "de": TicketTexts(
        renames=(),
        in_work="In Arbeit",
        done="Erledigt",
        review="Zur Prüfung",
        discarded="Verworfen",
        blocked="Blockiert",
        crane="kranich",
        finance="finanzen",
        epic="Projekt Kranich",
        epic_text="Neues Planungsprojekt: Kick-off, Prognose, Protokolle.",
        kickoff="Kick-off vorbereiten",
        forecast="Prognose erstellen",
        figures="Zahlen für das erste Quartal sammeln",
        figures_text="Umsatz und Kosten je Monat, **Quelle**: Vertrieb und Buchhaltung.",
        room="Raum für den Kick-off buchen",
        template="Protokollvorlage anlegen",
        cost="Kostenstelle klären",
        bug="Urlaubsrechner rundet Teilzeit falsch",
        bug_text="Bei 3 Tagen pro Woche zeigt er 17 statt 18 Tage.",
        attendees="Teilnehmerliste verschicken",
        card="Stand der Zahlen steht in {key}, bitte dort kommentieren.",
        question="{mention}, die Zahlen vom Vertrieb fehlen noch. Hast du sie?",
        answer="Kommen morgen früh per Mail.",
        note="Ich nehme die Vorlage vom letzten Projekt als Grundlage.",
    ),
    "en": TicketTexts(
        renames=(
            ("open", "New"),
            ("active", "In progress"),
            ("review", "In review"),
            ("done", "Done"),
            ("cancelled", "Discarded"),
        ),
        in_work="In progress",
        done="Done",
        review="In review",
        discarded="Discarded",
        blocked="Blocked",
        crane="crane",
        finance="finance",
        epic="Project Crane",
        epic_text="A new planning project: kick-off, forecast, minutes.",
        kickoff="Prepare the kick-off",
        forecast="Draw up the forecast",
        figures="Collect the figures for the first quarter",
        figures_text="Revenue and costs per month, **source**: sales and accounting.",
        room="Book a room for the kick-off",
        template="Create a minutes template",
        cost="Settle the cost centre",
        bug="Leave calculator rounds part-time wrongly",
        bug_text="At 3 days a week it shows 17 days instead of 18.",
        attendees="Send out the attendee list",
        card="The state of the figures is in {key}, please comment there.",
        question="{mention}, the figures from sales are still missing. Do you have them?",
        answer="They'll come by mail tomorrow morning.",
        note="I'll take the template from the last project as a starting point.",
    ),
}
