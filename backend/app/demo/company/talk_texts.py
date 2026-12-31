"""What the company's people write to each other, per language: by conversation, in
order; a text that begins with `> ` answers the last one that does not. The marks:
`words.py`. The channels' names are `CHANNELS`' (`team` and `project` the demo's own)."""

from dataclasses import dataclass

from app.demo.api import Locale


@dataclass(frozen=True)
class Line:
    by: str
    text: str
    reactions: tuple[tuple[str, str], ...] = ()  # person, emoji


# The channels the company adds: name and topic of the one in „Team Nord“, then of the
# customer service's.
CHANNELS: dict[Locale, tuple[tuple[str, str], tuple[str, str]]] = {
    "de": (
        ("it-hilfe", "Rechner, Zugänge, Drucker: Eva hilft"),
        ("service", "Kundenanfragen, Störungen, Übergaben"),
    ),
    "en": (
        ("it-help", "Computers, access, printers: Eva helps"),
        ("service", "Customer questions, faults, handovers"),
    ),
}

TALK: dict[Locale, dict[str, tuple[Line, ...]]] = {
    "de": {
        "team": (
            Line(
                "anna",
                "Willkommen, {@farid}! Farid gehört jetzt fest zum Team und arbeitet "
                "mit Ben am Projekt Kranich.",
                (("ben", "👋"), ("clara", "🎉"), ("eva", "👋")),
            ),
            Line("farid", "> Danke für den herzlichen Empfang. Ich freue mich auf euch."),
            Line("clara", "> Mittags treffen wir uns um 12:15 Uhr in der Küche, komm gern dazu."),
            Line(
                "anna",
                "Das Handbuch hat neue Seiten: „Die erste Woche“, „Besprechungen“ und "
                "„Reisen und Auslagen“. Bitte lest einmal quer und ändert, was nicht stimmt.",
                (("ben", "👍"), ("farid", "🙏")),
            ),
            Line("ben", "> Gelesen. Bei den Auslagen steht jetzt auch die Frist, danke!"),
            Line(
                "clara", "Vom {d+14} bis {d+18} bin ich im Urlaub. Die Zahlen liegen vorher bereit."
            ),
        ),
        "project": (
            Line(
                "ben",
                "Die Schichtpläne der letzten sechs Monate sind da: sieben Tabellen, 4.200 "
                "Zeilen. {@farid}, nimmst du die Stichprobe? Aufgabe: {#plans}",
                (("farid", "✅"),),
            ),
            Line("farid", "> Mache ich. Bis {d+3} habe ich 20 Schichten geprüft."),
            Line(
                "anna", "> Achtet bitte auf die Vertretungen, da hakte es beim Kunden am meisten."
            ),
            Line(
                "farid",
                "Erste Auffälligkeit: Nachtschichten stehen mal am Starttag, mal am Folgetag. "
                "Ich habe {#night} angelegt.",
            ),
            Line("ben", "> Guter Fund. Regel für uns: Es zählt immer der Tag, an dem sie beginnt."),
            Line("anna", "> Steht auch unter „Entscheidungen“, Nummer 4.", (("ben", "👍"),)),
            Line(
                "eva",
                "Zum Datenschutz: Krankmeldungen und Geburtsdaten übernehmen wir nicht. "
                "Details in {#privacy}.",
                (("anna", "👍"),),
            ),
        ),
        "help": (
            Line("clara", "Der Drucker im zweiten Stock druckt nur leere Seiten."),
            Line("eva", "> Toner war leer, ist getauscht. Probier es bitte noch einmal."),
            Line("clara", "> Läuft wieder, danke!", (("eva", "👍"),)),
            Line("farid", "Wie komme ich von zu Hause an das Laufwerk mit den Schichtplänen?"),
            Line("eva", "> Über das VPN, die Anleitung steht auf der Seite „IT-Sicherheit“."),
            Line(
                "eva",
                "Achtung: Es sind E-Mails mit angeblichen Paketrechnungen unterwegs. Nicht "
                "öffnen, bitte mir weiterleiten.",
                (("anna", "👀"), ("ben", "👍"), ("clara", "👍")),
            ),
        ),
        "service": (
            Line("david", "Guten Morgen! Eva hat diese Woche Dienst, ich vertrete ab 14 Uhr."),
            Line(
                "david",
                "Reederei Albers meldet: Seit dem Passwortwechsel kommt die Frühschicht nicht "
                "mehr rein. {@eva}, schaust du bitte sofort? {#login}",
                (("eva", "👀"),),
            ),
            Line("eva", "> Bin dran. Die alten Sitzungen wurden nicht beendet."),
            Line("david", "> Kunde ist informiert, nächster Stand in einer Stunde."),
            Line("eva", "> Behoben. Bitte beim Kunden bestätigen lassen.", (("david", "🎉"),)),
            Line(
                "david",
                "Zum dritten Mal kam der Wunsch, Stunden als Tabelle auszugeben. Ich habe die "
                "Fälle in {#export} gesammelt.",
            ),
            Line("anna", "> Danke, das nehme ich in die nächste Planung mit."),
        ),
        "group": (
            Line("ben", "Wer übernimmt Rückfragen vom Hafen, sobald der Pilot läuft?"),
            Line(
                "david", "Wir im Kundenservice. Dafür brauchen wir vorher zwei Stunden Einführung."
            ),
            Line("anna", "Gut, Ben stimmt den Termin mit euch ab.", (("david", "👍"),)),
        ),
    },
    "en": {
        "team": (
            Line(
                "anna",
                "Welcome, {@farid}! Farid has joined the team for good and works with Ben "
                "on Project Crane.",
                (("ben", "👋"), ("clara", "🎉"), ("eva", "👋")),
            ),
            Line(
                "farid", "> Thanks for the warm welcome. I'm looking forward to working with you."
            ),
            Line("clara", "> We meet for lunch at 12:15 in the kitchen, do come along."),
            Line(
                "anna",
                "The handbook has new pages: “The first week”, “Meetings” and “Travel and "
                "expenses”. Please skim them and change whatever is wrong.",
                (("ben", "👍"), ("farid", "🙏")),
            ),
            Line("ben", "> Read them. The expenses page now names the deadline too, thanks!"),
            Line("clara", "I'm on leave from {d+14} to {d+18}. The figures will be ready before."),
        ),
        "project": (
            Line(
                "ben",
                "The shift plans of the last six months are here: seven spreadsheets, 4,200 "
                "rows. {@farid}, will you take the sample? The task: {#plans}",
                (("farid", "✅"),),
            ),
            Line("farid", "> Will do. I'll have checked 20 shifts by {d+3}."),
            Line(
                "anna", "> Please watch the substitutes, that's where the customer struggled most."
            ),
            Line(
                "farid",
                "First oddity: night shifts are sometimes on the day they start, sometimes on "
                "the next. I've created {#night}.",
            ),
            Line("ben", "> Good find. Our rule: the day a shift starts on always counts."),
            Line("anna", "> It is under “Decisions” too, number 4.", (("ben", "👍"),)),
            Line(
                "eva",
                "On data protection: we don't import sick notes or dates of birth. Details in "
                "{#privacy}.",
                (("anna", "👍"),),
            ),
        ),
        "help": (
            Line("clara", "The printer on the second floor only prints blank pages."),
            Line("eva", "> The toner was empty, I've changed it. Please try again."),
            Line("clara", "> It works again, thanks!", (("eva", "👍"),)),
            Line("farid", "How do I get to the drive with the shift plans from home?"),
            Line("eva", "> Through the VPN, the page “IT security” explains how."),
            Line(
                "eva",
                "Watch out: e-mails with fake parcel invoices are going around. Don't open "
                "them, please forward them to me.",
                (("anna", "👀"), ("ben", "👍"), ("clara", "👍")),
            ),
        ),
        "service": (
            Line("david", "Good morning! Eva is on duty this week, I stand in from 2pm."),
            Line(
                "david",
                "Albers Shipping reports: since the password change the early shift can't get "
                "in. {@eva}, can you look right away? {#login}",
                (("eva", "👀"),),
            ),
            Line("eva", "> On it. The old sessions were not ended."),
            Line("david", "> The customer knows, next update in an hour."),
            Line("eva", "> Fixed. Please have the customer confirm.", (("david", "🎉"),)),
            Line(
                "david",
                "That's the third request for exporting hours as a table. I've collected "
                "the cases in {#export}.",
            ),
            Line("anna", "> Thanks, I'll take that into the next planning."),
        ),
        "group": (
            Line("ben", "Who takes questions from the port once the pilot is running?"),
            Line("david", "We do, in customer service. We need a two-hour introduction first."),
            Line("anna", "Good, Ben will find a date with you.", (("david", "👍"),)),
        ),
    },
}
