"""What the company's tickets say: title and text by key (`tickets.py`), per language."""

from app.demo.api import Locale

TICKETS: dict[Locale, dict[str, tuple[str, str]]] = {
    "de": {
        "handbook": (
            "Handbuch auffrischen",
            "Wer neu anfängt, soll im Handbuch alles Wichtige finden.\n\n"
            "**Fertig, wenn** Farid nach seiner ersten Woche keine Frage mehr hat, die im "
            "Handbuch stehen müsste.",
        ),
        "week": ("Seite „Die erste Woche“ schreiben", "Checkliste und Ansprechpersonen."),
        "rules": (
            "Regeln zur IT-Sicherheit abstimmen",
            "Fünf Regeln, verständlich für alle. Anna und Ben lesen gegen.",
        ),
        "outdated": (
            "Veraltete Seiten finden",
            "Alles durchsehen, was seit einem halben Jahr niemand geändert hat.",
        ),
        "plans": (
            "Schichtpläne der letzten sechs Monate prüfen",
            "Stichprobe mit 20 Schichten aus sieben Tabellen.\n\n"
            "- [x] Terminal 2, Frühschicht\n- [x] Terminal 2, Spätschicht\n"
            "- [ ] Terminal 2, Nachtschicht\n- [ ] Vertretungen\n",
        ),
        "import": (
            "Übernahme der Tabellen ausprobieren",
            "Erst mit einer Woche, dann mit einem Monat. Ergebnis hier festhalten.",
        ),
        "privacy": (
            "Datenschutz: Welche Spalten brauchen wir wirklich?",
            "Name, Schicht und Qualifikation ja. Krankmeldungen und Geburtsdaten nein.",
        ),
        "phones": (
            "Leihgeräte für den Piloten anfragen",
            "Vier Telefone für die Schichtleitungen, falls private Geräte nicht erlaubt werden.",
        ),
        "access": ("Testzugang für Kerstin einrichten", "Nur lesen, nur Terminal 2."),
        "training": (
            "Schulung der Schichtleitungen vorbereiten",
            "Zwei Vormittage im Hafen, je vier Personen. Übungen mit echten Schichten.",
        ),
        "night": (
            "Nachtschicht wird auf zwei Tage verteilt",
            "**Schritte:** Schicht von 22 bis 6 Uhr anlegen, Wochenplan öffnen.\n\n"
            "**Erwartet:** eine Schicht am Starttag. **Tatsächlich:** zwei halbe Schichten.",
        ),
        "app": (
            "Eigene App für das Telefon",
            "Verworfen: Die Ansicht im Browser reicht für den Piloten.",
        ),
        "report": (
            "Bericht zeigt falsche Kalenderwoche",
            "Reederei Albers: Der Export vom Montag trägt noch die alte Wochennummer.",
        ),
        "login": (
            "Anmeldung nach Passwortwechsel nicht möglich",
            "Betrifft die ganze Frühschicht der Reederei Albers (12 Personen).",
        ),
        "double": (
            "Schicht wird doppelt angezeigt",
            "Der Plan wurde zweimal übernommen. Die jüngere Übernahme ist zurückgenommen.",
        ),
        "print": (
            "Wochenplan im Hochformat drucken",
            "Wunsch von zwei Kunden, die den Plan ans Schwarze Brett hängen.",
        ),
        "export": (
            "Stunden je Person als Tabelle ausgeben",
            "Für die Lohnabrechnung. Heute wird alles abgetippt.",
        ),
        "faq": (
            "Häufige Fragen um „Alte Pläne“ ergänzen",
            "Diese Frage kam im letzten Monat fünfmal.",
        ),
    },
    "en": {
        "handbook": (
            "Refresh the handbook",
            "Whoever starts here should find everything important in the handbook.\n\n"
            "**Done when** Farid has no question left after the first week that the handbook "
            "should have answered.",
        ),
        "week": ("Write the page “The first week”", "A checklist and who to ask."),
        "rules": (
            "Agree on the rules for IT security",
            "Five rules everyone understands. Anna and Ben proofread.",
        ),
        "outdated": (
            "Find outdated pages",
            "Go through everything nobody has changed for half a year.",
        ),
        "plans": (
            "Check the shift plans of the last six months",
            "A sample of 20 shifts from seven spreadsheets.\n\n"
            "- [x] Terminal 2, early shift\n- [x] Terminal 2, late shift\n"
            "- [ ] Terminal 2, night shift\n- [ ] Substitutes\n",
        ),
        "import": (
            "Try out importing the spreadsheets",
            "One week first, then a month. Note the result here.",
        ),
        "privacy": (
            "Data protection: which columns do we really need?",
            "Name, shift and qualification yes. Sick notes and dates of birth no.",
        ),
        "phones": (
            "Ask for loan devices for the pilot",
            "Four phones for the shift leads, in case private devices are not allowed.",
        ),
        "access": ("Set up test access for Kerstin", "Read only, terminal 2 only."),
        "training": (
            "Prepare the training of the shift leads",
            "Two mornings at the port, four people each. Exercises with real shifts.",
        ),
        "night": (
            "Night shift is split across two days",
            "**Steps:** create a shift from 10pm to 6am, open the weekly plan.\n\n"
            "**Expected:** one shift on the day it starts. **Actual:** two half shifts.",
        ),
        "app": (
            "An app of our own for the phone",
            "Rejected: the view in the browser is enough for the pilot.",
        ),
        "report": (
            "Report shows the wrong calendar week",
            "Albers Shipping: Monday's export still carries the old week number.",
        ),
        "login": (
            "Cannot sign in after a password change",
            "Affects the whole early shift at Albers Shipping (12 people).",
        ),
        "double": (
            "Shift is shown twice",
            "The plan was imported twice. The newer import has been undone.",
        ),
        "print": (
            "Print the weekly plan in portrait format",
            "Wished for by two customers who pin the plan to the notice board.",
        ),
        "export": (
            "Export hours per person as a table",
            "For payroll. Today everything is typed in again.",
        ),
        "faq": (
            "Add “Old plans” to the frequent questions",
            "This question came up five times last month.",
        ),
    },
}

# What people write below the tickets: ticket, person, text (`>`: an answer to the one
# before it).
COMMENTS: dict[Locale, tuple[tuple[str, str, str], ...]] = {
    "de": (
        ("plans", "farid", "In Tabelle 4 fehlen zwei Wochen im Oktober. {@ben}, ist das bekannt?"),
        ("plans", "ben", "> Ja, da war Streik. Bitte als Lücke notieren, nicht auffüllen."),
        ("import", "ben", "Eine Woche geht in vier Minuten durch. Als Nächstes der ganze Monat."),
        ("privacy", "eva", "Vorschlag steht in der Beschreibung. {@anna}, gibst du das frei?"),
        ("privacy", "anna", "> Einverstanden. Bitte noch unter „Risiken“ vermerken."),
        ("phones", "ben", "Wartet auf den Betriebsrat, Antwort bis {d+3}."),
        ("night", "farid", "Lässt sich nachstellen. Nur Schichten über Mitternacht betroffen."),
        ("login", "david", "Kunde ist informiert. {@eva}, wie weit bist du?"),
        ("login", "eva", "> Behoben, die Frühschicht kann wieder rein. Bitte einmal gegenprüfen."),
        ("export", "david", "Dritter Kunde mit diesem Wunsch. Ich spreche es mit Anna an."),
    ),
    "en": (
        ("plans", "farid", "Two weeks in October are missing in sheet 4. {@ben}, is that known?"),
        ("plans", "ben", "> Yes, there was a strike. Please note it as a gap, don't fill it in."),
        ("import", "ben", "A week goes through in four minutes. The whole month is next."),
        ("privacy", "eva", "My proposal is in the description. {@anna}, do you approve?"),
        ("privacy", "anna", "> Agreed. Please add it to “Risks” as well."),
        ("phones", "ben", "Waiting for the works council, answer due by {d+3}."),
        ("night", "farid", "I can reproduce it. Only shifts across midnight are affected."),
        ("login", "david", "The customer knows. {@eva}, how far are you?"),
        ("login", "eva", "> Fixed, the early shift can get in again. Please double-check."),
        ("export", "david", "The third customer with this wish. I'll raise it with Anna."),
    ),
}
