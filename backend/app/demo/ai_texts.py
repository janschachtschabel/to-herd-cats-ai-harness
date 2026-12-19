"""What the demo's agents at work say and are asked (`ai.py`), per language. The
agents' intros and instructions are `idle_agents.py`'s."""

from dataclasses import dataclass

from app.demo.api import Locale


@dataclass(frozen=True)
class AiTexts:
    connection: str  # the model connection's name
    skill_name: str
    skill_description: str
    skill: str
    ticket: str
    ticket_text: str
    leave_answer: str
    ticket_answer: str
    memory: str
    handbook_proposal: str
    leave_proposal: str
    ask_leave: str  # Ben asks Hilda
    ask_template: str  # Anna asks Otto
    template_reason: str
    proposed: str
    remember: str  # Anna asks Otto in the handbook's thread (`@Otto` first)
    remembered: str
    ask_expiry: str  # Ben asks Otto
    expiry_reason: str


TEXTS: dict[Locale, AiTexts] = {
    "de": AiTexts(
        connection="Demo-Modell",
        skill_name="protokoll",
        skill_description="Wie ein Protokoll im Team Nord aussieht.",
        skill="""# Protokoll

Protokolle beginnen mit Datum, Anwesenden und Thema. Danach je Punkt: was besprochen
wurde, was entschieden wurde, wer was bis wann tut.
""",
        ticket="Protokoll der Teamrunde schreiben",
        ticket_text="Die Teamrunde vom Montag festhalten.",
        leave_answer=(
            "Es gibt 30 Tage im Jahr, Teilzeit anteilig. Anträge zwei Wochen vorher abstimmen."
        ),
        ticket_answer="Das Protokoll folgt der Vorlage „protokoll“. Bitte prüfen.",
        memory=(
            "- Anna Nord moderiert Team Nord; Fragen zum Urlaub beantwortet die Seite „Urlaub“."
        ),
        handbook_proposal="""# Handbuch

Wie wir im Team Nord arbeiten. Fragen gern in **#team-nord** oder in der Diskussion
einer Seite. Protokolle folgen der Vorlage „protokoll“.

- [[Urlaub]]
""",
        leave_proposal="""# Urlaub

- 30 Tage im Jahr, Teilzeit anteilig.
- Anträge zwei Wochen vorher im Team abstimmen.
- Resturlaub verfällt am 31. März des Folgejahres.
""",
        ask_leave="Wie viele Urlaubstage habe ich?",
        ask_template="Nenne im Handbuch bitte die Protokollvorlage.",
        template_reason="Vorlage nennen",
        proposed="Vorschlag ist gemacht.",
        remember="@Otto merk dir bitte, wer Team Nord moderiert.",
        remembered="Gemerkt.",
        ask_expiry="Ergänze bitte, wann Resturlaub verfällt.",
        expiry_reason="Verfall ergänzen",
    ),
    "en": AiTexts(
        connection="Demo model",
        skill_name="minutes",
        skill_description="What minutes look like in Team North.",
        skill="""# Minutes

Minutes begin with the date, who was there and the topic. Then for each item: what was
discussed, what was decided, who does what by when.
""",
        ticket="Write the minutes of the team meeting",
        ticket_text="Record Monday's team meeting.",
        leave_answer=(
            "There are 30 days a year, part-time pro rata. Agree on requests two weeks ahead."
        ),
        ticket_answer="The minutes follow the template “minutes”. Please review.",
        memory="- Anna Nord moderates Team North; the page “Leave” answers questions on leave.",
        handbook_proposal="""# Handbook

How we work in Team North. Ask in **#team-north** or in a page's discussion. Minutes
follow the template “minutes”.

- [[Leave]]
""",
        leave_proposal="""# Leave

- 30 days a year, part-time pro rata.
- Agree on requests with the team two weeks ahead.
- Unused leave lapses on 31 March of the following year.
""",
        ask_leave="How many days of leave do I have?",
        ask_template="Please name the minutes template in the handbook.",
        template_reason="Name the template",
        proposed="The proposal is made.",
        remember="@Otto please remember who moderates Team North.",
        remembered="Noted.",
        ask_expiry="Please add when unused leave lapses.",
        expiry_reason="Add the lapse",
    ),
}
