# Google Drive

[English](../DRIVE.md) · **Deutsch**

Mit Google Drive verbinden Personen ihre eigene Ablage oder die eines Bereichs, damit
Dateien an Seiten, Aufgaben und Bereichen verwiesen und gelesen werden können. Gebaut
mit M11 (abgeschlossen am 17.12.2026, gegen echtes Google noch nicht geprüft, Frage J1):
die Grundlagen (Task 1: Zugänge, Rechte, Schalter), der nur lesende Drive-Client
(Task 2), die **Verbindungen** (Task 3), die **Verweise** an Seiten, Aufgaben und
Bereichen (Task 4), das **Blättern in Ordnern und die Suche** (Task 5), die
**Übernahme als Seite** (Task 6), die **Oberfläche** dafür (Task 7), **Agenten, die
Drive lesen** (Task 17), und der Betrieb (Task 21). Vorgeführt in
[`demo/m11.md`](../demo/m11.md). Mit M5 Rest (Task 9) kam die **Kopie als Anhang** dazu.

![Ein Ticket mit einem angehängten Drive-Ordner, dazu Status, Zuweisung, Fälligkeit, Sprint und Tags](../images/tour/de/19-ticket.webp)

![Verwaltung → Integrationen: die Schalter für Google Drive und E-Mail, die Google-Apps und alle Drive-Verbindungen](../images/tour/de/35-integrations.webp)

## Für Personen

- **Wo man was findet**: Die eigenen Verbindungen stehen im **Profil** unter „Google
  Drive“ (verbinden, neu verbinden, umbenennen, trennen). Die Verbindung eines Bereichs
  und die Dateien am Bereich selbst stehen auf der **Seite des Bereichs**; dort steht
  auch, wer über die Bereichsverbindung was sieht. Unter einer **Seite** und in einer
  **Aufgabe** stehen „Drive-Dateien“ mit „Drive-Datei anhängen“. Die **Drive-Suche**
  ist eine eigene Seite, erreichbar über die Befehlspalette („In Drive nach … suchen“,
  angeboten, wer Drive verbinden darf oder schon einen verwiesenen Ordner gesehen hat);
  sie fragt Google erst, wenn man „Suchen“ drückt. Nach der Zustimmung bei Google
  kommt man auf eine Seite, die sagt, wie es ausging, und zurück zu der Seite führt, von
  der man aufgebrochen ist.
- **Was die Oberfläche Google fragen lässt**: Die Liste der Verweise fragt Google nie.
  Erst „Details“, „Inhalt“ eines Ordners, das Durchblättern beim Anhängen, die Suche,
  „Als Seite übernehmen“ und „Als Anhang kopieren“ fragen Google, jeweils auf
  ausdrücklichen Druck; jede dieser Anfragen zählt gegen die 60 je Person in 10 Minuten,
  und keine wird von selbst wiederholt: weder nach einer Ablehnung oder einem Fehler
  (auch nicht nach einem Fehler bei Google), noch wenn sich Rechte ändern oder das Netz
  zurückkommt. Nur eine Anfrage, die das Netz gar nicht erreicht hat, wird einmal
  wiederholt.
- **Eine eigene Verbindung**: Wer im Unternehmen Drive nutzen darf (alle aktiven
  Personen außer Gästen, solange die Verwaltung Drive eingeschaltet hat), verbindet bis
  zu **drei** eigene Google-Konten. Beim Verbinden fragt Google nach der Zustimmung;
  erst danach ist die Verbindung **aktiv**. Den Namen („Google Drive“, wenn keiner
  gewählt ist) kann man jederzeit ändern.
- **Die Verbindung eines Bereichs**: Wer einen Team- oder offenen Bereich moderiert,
  verbindet ihn mit **einem** Google-Konto. Alle, die den Bereich lesen, sehen die
  Verbindung und lesen später über sie; ändern, neu verbinden und trennen kann nur die
  Moderation. Ein persönlicher Bereich hat keine Bereichsverbindung (dafür gibt es die
  eigene).
- **Was eine Liste zeigt**: die eigenen Verbindungen und die der eigenen Bereiche, mit
  Name, Art (eigene oder Bereich) und Zustand; nie ein Token oder das Google-Konto
  selbst. Andere sehen die eigene Verbindung einer Person nicht, auch die Verwaltung
  nicht über die Liste.
- **Zustände**: *aktiv*; *neu verbinden* (die Zustimmung fehlt noch, Google nimmt den
  Zugang nicht mehr an, oder die Verwaltung hat die Google-App umgestellt);
  *pausiert* (die Verwaltung hat Drive ausgeschaltet, oder das Konto der Person ist
  deaktiviert).
- **Neu verbinden** behält die Verbindung und alles, was an ihr hängt. Die Zustimmung
  muss vom **selben Google-Konto** kommen wie beim ersten Mal; kommt sie von einem
  anderen, ändert sich nichts und die Seite sagt es.
- **Trennen** widerruft den Zugang bei Google und entfernt die Verbindung; Verweise, die
  sie nutzten, bleiben mit ihrem Titel stehen. Trennen geht auch, wenn Drive
  ausgeschaltet ist. Google widerruft dabei die ganze Zustimmung dieses Google-Kontos
  für diese App: Hängt eine zweite Verbindung (eine eigene oder die eines Bereichs) am
  selben Google-Konto und an derselben App, muss sie danach neu verbunden werden.
- **Eine misslungene Zustimmung** (Google antwortet nicht, ein anderes Konto) ändert
  nichts und widerruft nichts: Die neuen Tokens werden nur vergessen, damit eine
  laufende Verbindung desselben Kontos weiterarbeitet. (Gegen das echte Google ist das
  noch zu bestätigen, Frage J1.)
- **Benachrichtigung**: Muss eine Verbindung neu verbunden werden, erfährt es ihre
  Person, bei einem Bereich alle, die ihn gerade moderieren, einmal in der Aktivität;
  ging der Zugang verloren, während die Verbindung pausiert war, kommt die Meldung, wenn
  sie fortgesetzt wird.
  Die Meldung nennt den Namen der Verbindung und ihren Zustand jetzt.
- **Verweise**: An eine Seite, eine Aufgabe oder den Bereich selbst lässt sich eine
  Datei oder ein Ordner aus Drive hängen (höchstens 50 je Seite oder Aufgabe, 200 am
  Bereich). Wer das Ziel lesen kann, sieht den Verweis mit dem Titel, den die Datei beim
  Anhängen hatte, ihrer Art und dem Link zu Google, mehr nicht. Größe, Datum und
  Inhalt zeigt nur das Öffnen der Einzelheiten, und nur wer die Datei bei Google
  selbst öffnen kann: über die eigene Verbindung, oder über die des Bereichs, wenn der
  Verweis über sie entstand. Wer das nicht kann, und wer eine Datei öffnet, die es
  nicht mehr gibt, bekommt dieselbe Antwort.
- **Anhängen** darf, wer das Ziel bearbeiten darf (beim Bereich selbst: die
  Moderation), über die eigene Verbindung jede Datei, die sie öffnet. Über die
  Verbindung des Bereichs hängt die Moderation jede Datei an; alle anderen nur, was in
  einem Ordner liegt, der im Bereich schon über diese Verbindung verwiesen ist. Den
  Titel frischt auf, wer das Ziel bearbeiten darf und die Datei öffnen kann.
- **Für KI sperren** kann die Moderation einen Verweis; einen gesperrten Verweis
  lösen kann auch nur sie (sonst höbe Lösen und neu Anhängen die Sperre auf). Ein
  Verweis zeigt an, wenn dieselbe Datei anderswo gesperrt ist, aber nicht wo. Gesperrtes sieht kein Agent,
  ebenso nichts aus einem Bereich, der KI nicht zulässt.
- **Ordner**: Ein verwiesener Ordner lässt sich öffnen und in ihm abwärts blättern, über
  dieselbe Verbindung wie seine Einzelheiten, höchstens fünf Ordner tief; Ordner der
  tiefsten Ebene sind keine Knöpfe mehr, sondern führen nur „Bei Google öffnen“, und die
  Liste sagt es. Über die
  Verbindung eines Bereichs erreicht man so nur, was wirklich in dem Ordner liegt;
  alles andere desselben Google-Kontos bleibt verborgen. Beim Anhängen eines Ordners
  liest das System einmal, welche Unterordner er hat (bis 200 Ordner, fünf Ebenen);
  „Ordner neu einlesen“ wiederholt das, wenn sich der Ordner verändert hat.
- **Das ganze Konto durchblättern** (um eine Datei zum Anhängen zu wählen) kann nur, wer
  die Verbindung verwaltet: die eigene ihre Person, solange sie Drive verbinden darf
  (als Gast oder bei ausgeschaltetem Drive nicht), die eines Bereichs die Moderation.
  Der Anfang heißt bei der eigenen „Meine Ablage“, bei der eines Bereichs „Ablage der
  Bereichsverbindung“. Im Profil steht „Drive ist ausgeschaltet“ nur, wenn eine eigene
  Verbindung wirklich deshalb ruht; sonst (etwa als Gast) steht dort, dass man keine
  neue anlegen, die bestehenden aber lösen kann.
![Die Drive-Suche mit einem Treffer in einem verwiesenen Ordner, mit „Bei Google öffnen“ und „Als Seite übernehmen“](../images/tour/de/44-drive-search.webp)

- **Suche**: Die Drive-Suche findet Dateien nach ihrem Text in allen verwiesenen
  Ordnern (und deren eingelesenen Unterordnern), deren Verweise man lesen kann, jeweils
  über die Verbindung, über die man auch die Einzelheiten öffnen würde. Sie fragt
  Google bei jeder Suche neu, nichts wird gespeichert. Welche Unterordner sie
  durchsucht, weiß sie vom letzten Einlesen; ein Treffer über die Verbindung eines
  Bereichs zählt aber nur, wenn sein Ordner bei Google noch unter dem verwiesenen
  Ordner liegt (bei jeder Suche nachgesehen). Ein Ordner, der woandershin verschoben
  wurde, liefert so nichts mehr; neue Unterordner findet die Suche erst nach „Ordner
  neu einlesen“. Sind es sehr viele Ordner, wird nur ein Teil durchsucht und die
  Antwort sagt es. Hat sich zwischen zwei Seiten der
  Antwort etwas an den Ordnern geändert, muss man neu suchen. Einzeln verwiesene
  Dateien durchsucht die Drive-Suche nicht (Google kann eine Suche nicht auf einzelne
  Dateien beschränken), nur Ordner.
- **Als Seite übernehmen**: Wer in einem Bereich Seiten anlegen darf und eine Datei
  öffnen kann, macht aus ihr einen Seitenentwurf, eine Kopie zu diesem Zeitpunkt; die
  neue Seite trägt einen Verweis auf ihre Quelle. Das geht mit der verwiesenen Datei
  selbst oder mit einer Datei in einem verwiesenen Ordner (ob sie dort noch liegt, wird
  bei Google nachgesehen). Google Docs kommen als formatierter Text, Google Sheets als
  Tabelle (das erste Blatt, höchstens 500 Zeilen), Google Slides als Text, dazu Text-,
  Markdown- und HTML-Dateien (HTML nur als Text: Skripte, Formulare und Bilder fallen
  weg) und CSV-Dateien als Tabelle (wie ein Sheet; getrennt durch Komma, Semikolon oder
  Tabulator, je nachdem, was die erste Zeile außerhalb von Anführungszeichen am
  häufigsten enthält; eine Zelle über 1.000 Zeichen wird gekürzt und die Seite als
  gekürzt gemeldet). Ob eine Datei sich übernehmen lässt, sagt der Server bei jedem
  Verweis und jedem Eintrag einer Liste; geht es nicht, sagt der Dialog es, bevor Google
  gefragt wird. PDF und Office-Dateien lassen sich nicht übernehmen; man kopiert sie als
  Anhang an eine Seite (nächster Punkt). Höchstens 5 MiB je Datei (auch Googles eigene
  Grenze für den Export gilt als „zu groß“). Ist die Datei für KI gesperrt (ihr Verweis,
  dessen Seite, dieselbe Datei anderswo oder ein gesperrter Ordner über ihr, gleich über
  welchen Verweis man übernimmt), wird auch die Seite gesperrt angelegt; ebenso, wenn der
  Bereich des Verweises, über den man übernimmt, die KI-Richtlinie „Keine KI“ hat, gleich
  in welchen Bereich die Seite kommt. Der Verweis der neuen Seite auf die Datei ist
  mitgesperrt, und ein gesperrter Verweis zählt für die ganze Organisation: Agenten lesen
  diese Datei dann auch über keinen anderen Verweis mehr, auch nicht in Bereichen, die KI
  zulassen, bis die Seite und ihr Verweis entsperrt oder weg sind. Personen merken davon
  nichts. Der Dialog sagt es vorher. Eine spätere Sperre oder
  eine später geänderte Richtlinie erreicht die Kopie nicht mehr. Welche Ordner über der Datei liegen, sieht dabei
  die Verbindung, über die man übernimmt: Eine Datei, die einer Person direkt
  freigegeben wurde und bei Google in einem gesperrten Ordner liegt, den diese
  Verbindung nicht sieht, wird über die eigene Verbindung als ungesperrte Seite
  übernommen. Reiner Text wird nicht als Formatierung gelesen: aus `- Punkt` oder `---`
  wird keine Liste und keine Überschrift; bloße Adressen (`https://…`, `mailto:`) werden
  aber wie überall im Wiki zu Links (nur diese drei Arten). Über die Verbindung eines
  Bereichs entsteht eine Seite nur in diesem Bereich; in einen anderen Bereich übernimmt
  man nur über die eigene Verbindung.
- **Als Anhang kopieren** (M5 Rest Task 9): Wer eine Seite bearbeiten darf und eine
  Datei öffnen kann, hängt sie als Kopie an diese Seite, so wie sie jetzt ist; spätere
  Änderungen bei Google kommen nicht nach, und nichts führt von der Kopie zu Drive
  zurück. Angeboten bei jeder Datei mit eigenem Inhalt (PDF, Office, Bilder, Text, ZIP
  …), am Verweis, im Inhalt eines verwiesenen Ordners und bei einem Treffer der
  Drive-Suche; Google Docs, Sheets und Slides haben keine Datei, die man kopieren
  könnte, sie übernimmt man als Seite. Vorgewählt ist die Seite, an der der Verweis
  hängt. Von da an ist die Kopie ein Anhang wie ein hochgeladener: Wer die Seite liest,
  lädt sie herunter, auch ohne Zugang bei Google; es gelten dieselben Dateitypen,
  dieselbe Größe (25 MiB) und derselbe Virenscan, und Text, Markdown, CSV und HTML
  werden umgewandelt ([`WIKI.md`](WIKI.md#anhänge-als-markdown-seit-m5-rest)), PDF und
  Office-Dateien ebenso, wo die Rolle `convert` läuft
  ([`WIKI.md`](WIKI.md#pdf--und-office-dateien-die-rolle-convert)). Fehlt dem
  Namen die Endung, bekommt die Kopie die ihres Typs. Ist die Datei irgendwo für KI
  gesperrt oder hat der Bereich des Verweises die KI-Richtlinie „Keine KI“, wird es auch
  der Anhang; dafür gilt dasselbe wie bei der Übernahme als
  Seite, ebenso dafür, dass die Verbindung eines Bereichs nur an Seiten dieses Bereichs
  kopiert. Eine Sperre, die gesetzt wird, während die Kopie noch läuft, erreicht sie.
  Bei einer großen Datei kann das Kopieren eine Minute oder länger dauern; der Dialog
  sagt, dass es läuft, und lässt sich schließen. Die Kopie läuft dann weiter, und die
  Seite zeigt, ob die Datei dort hängt.
- **Trennen** einer Verbindung lässt ihre Verweise mit ihrem Titel stehen. Verbindet
  die Moderation den Bereich neu, übernimmt die neue Verbindung die Verweise, die über
  die alte Bereichsverbindung entstanden waren; wer eine solche Datei erneut anhängt,
  bindet den alten Verweis neu, statt einen zweiten zu machen.

- **Agenten** (Task 17) lesen Drive wie man selbst, nur weniger: Sie sehen die
  Verweise eines Tickets, einer Seite oder eines Bereichs, suchen in verknüpften
  Ordnern und lesen den Text einer verknüpften Datei, nie mehr. Ein Verweis in einem
  Bereich, dessen KI-Richtlinie es nicht zulässt, oder ein für KI gesperrter (auch nur
  dieselbe Datei anderswo, ihre Seite oder ein Ordner über ihr) ist für Agenten nicht
  da. Über die Verbindung eines Bereichs liest ein Agent, was über sie angehängt wurde;
  über die eigene Verbindung nur, wenn er allein für einen arbeitet (in der
  Direktnachricht mit ihm oder in einer eigenen Aufgabe), und was er so liest, gibt er
  ohne Freigabe nirgendwo anders hin weiter. Was das im Einzelnen heißt:
  [`AGENTEN.md`](AGENTEN.md#drive-lesen-seit-m11).

## Für die Verwaltung

Wie man die Google-App bei Google anlegt, Schritt für Schritt und gemeinsam mit
Anmeldung, Kalender und Gmail: [Google einrichten](GOOGLE.md).

- **Drive-Apps**: Die Verwaltung trägt eine Google-App für Drive ein (Name, Client-ID,
  Geheimnis; Endpunkte und der Umfang „Drive lesen“ kommen aus der Vorlage) und meldet
  die angezeigte Rückruf-Adresse bei Google an. Personen wählen beim Verbinden unter
  diesen Apps; sie sehen nur deren Namen.
- Die Seite **Verwaltung → Integrationen** (`/admin/integrations`, für wer Drive oder
  Mail verwaltet) hält die Schalter, die Drive-Apps (anlegen aus der Vorlage, Rückruf
  kopieren, entfernen; ändern bleibt der Schnittstelle) und die Übersicht der
  Drive-Verbindungen mit „Trennen“. Gesendet werden nur die Schalter, die man berührt
  hat; wer nur Mail verwaltet, sieht den Drive-Schalter, ändert ihn aber nicht.
- Den Schalter für Drive gibt es unter den Integrationen; er ist anfangs **aus**.
  Ausschalten pausiert jede Verbindung, Einschalten setzt genau die fort, die der
  Schalter pausiert hat (die einer deaktivierten Person bleibt pausiert, bis sie wieder
  aktiv ist).
- Wer Drive verwaltet, sieht in der Übersicht **alle** Verbindungen mit Person oder
  Bereich, Name und Zustand, nie Inhalte, und kann jede trennen (protokolliert als
  durch die Verwaltung getrennt). Über eine fremde Verbindung lesen kann die Verwaltung
  nicht; liest eine Administratorin über die Verbindung eines Bereichs, in dem sie
  nicht Mitglied ist, wird das protokolliert.
- Die Verbindung eines Bereichs läuft über das Google-Konto der Moderatorin, die
  zugestimmt hat, und **bleibt in Betrieb**, wenn diese Person deaktiviert wird oder den
  Bereich verlässt (pausiert werden nur persönliche Verbindungen). Soll das Konto nicht
  mehr lesen, trennt die Moderation des Bereichs die Verbindung (auch bei
  ausgeschaltetem Schalter) oder die Verwaltung in der Übersicht; danach verbindet die
  Moderation den Bereich mit einem anderen Konto neu.
- Ändert die Verwaltung die Endpunkte einer Drive-App, gehen deren Zugänge verloren:
  Die Verbindungen bleiben, stehen auf *neu verbinden* und ihre Personen bzw.
  Moderationen werden benachrichtigt. Neu verbinden geht dann über eine Drive-App.

- Verwaltungsmacht öffnet keinen Verweis über die Verbindung einer anderen Person;
  Listen über mehrere Ziele zeigen nur Verweise aus Bereichen, in denen man Mitglied
  ist. Wer ein Ziel nicht lesen kann, erfährt nichts über seine Verweise.

Für Entwickler: `backend/app/modules/drive/` (`accounts.py`, `ending.py`,
`notifications.py`, `consent.py`; Verweise: `links.py`, `details.py`, `link_store.py`,
`attaching.py`, `sight.py`; Ordner und Suche: `walk.py`, `browse.py`, `search.py`,
`search_plan.py`, `search_check.py`, `search_cursor.py`; Übernahme: `takeover.py`,
`taking_over.py`, `locks.py`; Kopie als Anhang: `copying.py`, mit der Übernahme geteilt
`fetching.py`; die Umwandler in `backend/app/modules/conversion/`),
`oauth/purpose_hooks.py`; Oberfläche `frontend/src/features/drive/` und
`features/admin/integrations/`; Abschnitt „Nachschlagen“.

## Betrieb

- Eine Einstellung: `HERD_DRIVE_READ_MAX_BYTES` (API, Standard 5 MiB, 64 KiB bis 25
  MiB), das meiste einer Datei, das eine Übernahme als Seite liest (Googles Export oder
  die Datei, entpackt gezählt; eine Größe, die Google nennt, wird vorher verglichen);
  seit Task 17 liest sie auch der Worker für `read_drive_file`. Eine Kopie als Anhang
  hat statt dessen die Grenze jedes Anhangs (`HERD_ATTACHMENT_MAX_BYTES`, 25 MiB) und 60
  Sekunden für den Download, der stückweise in eine Datei unter `HERD_DATA_DIR/tmp`
  geht, nie ganz in den Speicher. Dazu `HERD_DRIVE_MAX_READS_PER_RUN` (Worker, Standard
  30, 1 bis 1.000): so viele Aufrufe von `search_drive` und `read_drive_file`, die
  Google gefragt haben, macht ein Lauf eines Agenten höchstens; gezählt werden
  Werkzeugaufrufe, nicht Anfragen an Google (eine Suche stellt mehrere, Prüfung M11
  R17-4). Beide stehen in den Compose-Dateien (API und Worker bzw. nur Worker) und im
  Chart (`drive.readMaxBytes`, `drive.maxReadsPerRun`); im Docker-Server-Stack gelten die
  Standards. Der Worker erreicht Google wie die API über den Egress-Schutz
  (`HERD_AI_EGRESS_PROXY`, mit `networkPolicy.enabled` über `networkPolicy.aiEgress`).
- Rückruf-Adressen: Jede Google-App hat ihre eigene
  (`https://<Domain>/api/ai/oauth/<App-ID>/callback`). Wer Kalender, Drive und Gmail
  anbindet, trägt bei Google alle drei ein (die der Kalender-, der Drive- und der
  Mail-App); siehe [`MAIL.md`](MAIL.md#für-die-verwaltung). Ob Google die App vorher
  prüfen muss, ist mit echtem Google noch zu bestätigen (J1).
- Metriken: `herd_drive_calls_total{op,outcome}` (API und Worker; `op` `about`, `get`,
  `list`, `export`, `download`; `outcome` `ok`, `missing` (403/404: die Datei ist für
  diese Verbindung nicht da), `http_4xx`, `http_5xx` oder Googles Code ohne `google.`,
  etwa `timeout`, `throttled`, `not_authorized`, `too_large`) und der Messwert
  `herd_drive_accounts{state}` (Worker, aus der Datenbank: `active`,
  `needs_reconnect`, auch eine Verbindung ohne Zugang, `paused`). Nie eine Datei-ID,
  ein Name oder ein Konto in einem Label.
- Alarm `HerdDriveAccountsFailing` (Chart, `metrics.prometheusRule.enabled`): mehr als
  die Hälfte der Anfragen an Google in 30 Minuten scheiterte (mindestens 10; `missing`,
  `too_large` und `throttled` zählen nicht) oder mindestens die Hälfte der Verbindungen
  steht auf *neu verbinden* (mindestens 3, eine halbe Stunde lang); 15 Minuten lang.
- Die Identität eines Google-Kontos wird nur als HMAC unter
  `HERD_SECRET_KEY` gespeichert (mit dem Fingerabdruck des Schlüssels; nach einem
  Schlüsselwechsel gilt auch `HERD_SECRET_KEY_PREVIOUS`, ein unbekannter Schlüssel lernt
  das Konto beim nächsten Verbinden neu). Ohne Schlüssel scheitert das Verbinden
  (`failed`).
- Beim Verbinden fragt der Server einmal `GET https://www.googleapis.com/drive/v3/about`
  (`fields=user(permissionId)`) über den Egress-Schutz, ohne offene Transaktion.
- Aufbewahrung: Eine Verbindung bleibt, bis sie getrennt wird oder ihre Person bzw. ihr
  Bereich geht (dann vorher bei Google widerrufen). Ein Verweis bleibt, bis er gelöst
  wird oder sein Ziel geht (eine Seite erst, wenn sie aus dem Papierkorb gelöscht ist).
- Verweise fragen Google nur beim Anhängen (`files.get`, über die Verbindung des
  Bereichs für Nicht-Moderierende dazu höchstens 5 Schritte die Ordner hinauf), beim
  Öffnen der Einzelheiten und beim Auffrischen des Titels, jeweils ohne offene
  Transaktion; eine Liste fragt Google nie. Einzelheiten zählen 60 je Person in 10
  Minuten (429 `drive.limited` mit `Retry-After`). Anhängen und Auffrischen des Titels
  zählen nur gegen die allgemeine Schreibgrenze (120 je Minute), nicht gegen diese 60
  (Review M11 R4-4: so entschieden); über die Verbindung eines Bereichs kann eine
  Autorin also mehr Anfragen an dessen Google-Kontingent stellen als beim Öffnen: je
  Anhängen bis zu 6, ein Ordner, den sie anhängen darf, dazu das Einlesen. Ein
  abgelehntes Anhängen liest keinen Ordner ein (Review M11 R5-2).
- Ordner und Suche (Task 5): Das Einlesen eines Ordners (beim Anhängen und auf „Ordner
  neu einlesen“) fragt Google höchstens 20-mal in höchstens 20 Sekunden (`files.list`
  nach Unterordnern, je Anfrage bis zu 40 Ordner). Blättern (ein Ordner, ein Konto) ist
  eine Seite von `files.list` und für jeden Schritt eines Pfades ein `files.get`; die
  Suche höchstens 8 Anfragen `fullText contains` je Suche, je Antwortseite höchstens 8,
  dazu für Treffer über die Verbindung eines Bereichs je Antwortseite höchstens 40
  `files.get`, um ihre Ordner aufwärts zu prüfen (was danach ungeprüft bleibt, fehlt
  und die Antwort sagt `truncated`; Review M11 R5-4).
  Blättern, Suche und „Ordner neu einlesen“ zählen mit den Einzelheiten unter
  denselben 60 je Person in 10 Minuten. Die Zeiger der Seiten sind mit einem aus
  `HERD_SECRET_KEY` abgeleiteten Schlüssel versiegelt; nach einem Schlüsselwechsel
  sind laufende Zeiger ungültig (422, neu beginnen).

## Nachschlagen: die Regeln im Einzelnen

- Tabelle `drive_account` (Migration `c7e2a4f9d1b3`): `owner_id` oder `space_id`,
  `connector_id` (beim Löschen des Zugangs `NULL`, angezeigt als `needs_reconnect`),
  `label` (1–120), `google_sub_hash`, `state` (`active`, `needs_reconnect`, `paused`),
  `pause_code` (`switch_off`, `user_deactivated`), `last_code`, `version`. Höchstens 3
  je Person und 1 je Bereich, gezählt unter der Advisory-Sperre `drive-accounts:<id>`
  (409 `drive.account_limit`, `details.limit`).
- Routen (alle `COUNTED`):
  - `GET|POST /api/drive/accounts`: die eigenen und die der eigenen Bereiche (nie per
    Verwaltungsmacht); verbinden braucht `drive.connect` (der Schalter wird dabei
    `FOR SHARE` gehalten), Antwort 201 mit `account` und `authorization_url`.
  - `PATCH /api/drive/accounts/{id}` (`label`, `version`), `DELETE …?version=` (204),
    `POST …/{id}/reconnect` (`version`, `oauth_client_id` nur, wenn der Zugang
    verloren ging: sonst 422 `drive.app_required`). Eine fremde eigene Verbindung, auch
    für die Verwaltung, und die eines Bereichs, den man nicht liest: 404
    `drive.account_not_found`; die eines Bereichs ändern braucht `drive.moderate`
    (403); falsche `version`: 409 `drive.account_version_conflict` mit
    `details.current_version`.
  - `GET|POST /api/spaces/{id}/drive-account`: lesen mit `drive.read`, verbinden mit
    `drive.moderate` und `drive.connect`; ein persönlicher Bereich 422
    `connector.space_invalid`.
  - `GET /api/admin/drive-accounts`, `POST /api/admin/drive-accounts/{id}/disconnect`
    (`drive.manage`).
  - Drive-Apps (OAuth-Clients mit Zweck `drive`, `drive.manage`, auditiert
    `oauth_client.*`, nie ein Geheimnis in der Antwort): `GET
    /api/admin/drive/oauth-clients`, `POST …/google` (`name`, `client_id`,
    `client_secret`; Googles Endpunkte, Aussteller und der Umfang
    `https://www.googleapis.com/auth/drive.readonly`, dazu `access_type=offline` und
    `prompt=consent`), `GET|PATCH|DELETE …/{id}` (`version`; neue Endpunkte trennen die
    Zugänge, eine App in Gebrauch löschen 409 `oauth_client.in_use`). Für Personen `GET
    /api/drive/apps` (`drive.connect`, nur `id` und `name`).
- Rückkehr von Google: `/drive/connected?status=connected|denied|failed|invalid|issuer_mismatch|other_account`.
  `other_account`: die Zustimmung kam von einem anderen Google-Konto; nichts wird
  gespeichert. Bei `failed`, `other_account` und `invalid` werden die neuen Tokens nur
  vergessen, nie widerrufen (ein Widerruf nähme bei Google die ganze Zustimmung von
  Konto und App, auch die Tokens einer laufenden Verbindung; Review M11 R3-2; gegen das
  echte Google bei J1 zu bestätigen).
- Audit (nur IDs, Gründe, Zahlen): `drive.connected` (`ownership`, `first`,
  `space_id`), `drive.account_identity_relearned` (`ownership`, `space_id`: ein Konto,
  dessen Kennung unter einem unbekannten Schlüssel lag, neu gelernt), `drive.renamed`, `drive.disconnected` (`reason`: `disconnected`,
  `by_admin`, `user_deleted`, `space_deleted`), `drive.paused`/`drive.resumed`
  (`reason`, `count`, `ids`).
- Benachrichtigung `drive_reconnect` (Ziel `notification.drive_account_id`, eine je
  Person und Verbindung, erneuert): bei einer verweigerten Zustimmung von Google
  (`last_code` ein `google.*`-Code) und bei verlorenem Zugang (`drive.access_lost`),
  nur beim Wechsel aus *aktiv*, und beim Fortsetzen einer pausierten Verbindung, die
  einmal verbunden war und dabei ihren Zugang verloren hat (Schalter, Reaktivierung). Die Aktivität zeigt sie der Person der Verbindung bzw.
  denen, die den Bereich jetzt moderieren (`drive_account`: `id`, `label`,
  `space_id`, `state`).
- Sperrreihenfolge: Schalter → `drive_account` → Zugang. Auch Deaktivieren und
  Reaktivieren halten den Schalter `FOR SHARE`, bevor sie Verbindungen pausieren oder
  fortsetzen; gesammelte Änderungen sperren die Zeilen nach `id`.
- Tabelle `drive_link` (Migration `d8f3b1a6c4e9`): immer `space_id`, genau eines von
  `page_id`, `ticket_id` (beide `ON DELETE CASCADE`) und `space_target`;
  `account_id` (`ON DELETE SET NULL`: der Verweis bleibt mit seinem Titel), `via_space`
  (über eine Bereichsverbindung entstanden), `file_id` (Googles Zeichen, ≤ 128),
  `title` (≤ 255, beim Anhängen), `mime`, `is_folder`, `no_ai`, `added_by_type`/
  `added_by_id`, `version`; eindeutig je Ziel und `file_id`; Index `(org_id, file_id)
  WHERE no_ai`.
- Routen (alle `COUNTED`): `GET|POST /api/pages/{id}/drive-links`,
  `/api/tickets/{number}/drive-links`, `/api/spaces/{id}/drive-links` (das Ziel wie
  seine eigene Route gelesen: ungesehen dessen 404; anhängen mit `account_id`,
  `file_id`, `no_ai`, 201; Listen seitenweise, nur gespeicherte Felder, `web_link` aus
  der geprüften Kennung, `locked_elsewhere`). `GET /api/drive/links/{id}`
  (Einzelheiten: `link`, `access`, `file` mit Name, Art, Größe, Änderung; `access:
  false` und `file: null` gleich für fehlenden Zugang und verschwundene Datei; gezählt
  unter `long:drive:<principal>`), `PATCH …/{id}` (`no_ai`, `version`;
  `drive.moderate`), `DELETE …/{id}` (das Ziel bearbeiten; ein für KI gesperrter
  Verweis dazu `drive.moderate`, sonst 403, Review M11 R4-1), `POST …/{id}/title`
  (`version`). Ein Verweis, dessen Ziel man nicht liest: 404 `drive.link_not_found`.
  Codes: 404 `drive.file_not_found` (jede Ablehnung einer Verbindung oder Datei
  gleich), 409 `drive.link_exists`, `drive.link_limit` (`details.limit`),
  `drive.link_version_conflict` (`details.current_version`), 502 mit Googles Code.
- Sperrreihenfolge der Verweise: Ziel (Seite, Aufgabe; der Bereich unter der
  Advisory-Sperre `drive-links:<id>`) → `drive_account` (`FOR SHARE`, beim Schreiben
  frisch gelesen: eine inzwischen pausierte, neu zu verbindende oder getrennte
  Verbindung ist 404 `drive.file_not_found`, Review M11 R4-2) → `drive_link`; gezählt
  wird unter der Sperre des Ziels
  (`test_two_sessions_cannot_both_add_the_fifty_first_link`). Verbindungen, die Google
  beim Öffnen ablehnt, werden nach `id` gesperrt (R4-3).
- Outbox `drive_link.created|updated|deleted` (nur `link_id`), live `drive.changed`
  (nur `space_id`, an die Mitglieder mit `drive.read`, nie per Verwaltungsmacht); die
  Zeitleiste einer Aufgabe `ticket.drive_linked`/`ticket.drive_unlinked` (nur die
  Kennung des Verweises). Audit `drive.link_locked` (`no_ai`, `space_id`). Kein Titel in
  Outbox, Live, Audit, Log oder Metrik (`tests/test_private_path_drive.py`).
- Die eine Regel, wer Verweise sieht: `drive/sight.py` (`readable_links_sql`,
  `for_agents_sql`: Bereich in `ai_space_ids`, keine Sperre am Verweis, an seiner Seite
  oder an derselben Datei irgendwo; `locked_elsewhere_sql`).
- Ordner (Task 5, Migration `f2a6c8e4b1d7`): `drive_link.folder_ids` (JSONB, der
  Ordner und die Ordner darunter, die das letzte Einlesen fand, 1–200, der Ordner
  zuerst), `walked_at`, `walk_truncated` (das Einlesen hörte mit mehr zu finden auf:
  20 Anfragen, 20 s, 200 Ordner, 5 Ebenen, ein Fehler bei Google); nur an Ordnern
  (Check `ck_drive_link_walk`). `DriveLinkOut` zeigt `walked_at` und `walk_truncated`,
  nie die Ordner. `POST /api/drive/links/{id}/walk` (`version`; das Ziel bearbeiten,
  eine Verbindung, die den Ordner öffnet; ein Verweis auf eine Datei 422
  `drive.not_a_folder`; 409 `drive.link_version_conflict`), `drive_link.updated`.
  Beim Anhängen wird ein Ordner erst eingelesen, wenn das Anhängen zugelassen ist und
  das Ziel Platz hat (sonst 404 bzw. 409 ohne weitere Anfrage, Review M11 R5-2).
  Lehnt Google beim Öffnen eine Verbindung ab, wird das in einer eigenen kurzen
  Transaktion vermerkt, bevor weiter gefragt wird (Review M11 R5-1).
- `GET /api/drive/links/{id}/children?path=…&limit=&cursor=`: der Inhalt des Ordners,
  oder des Ordners, zu dem `path` (höchstens 5 Kennungen) unter ihm führt; jeder
  Schritt muss ein Ordner sein, dessen `parents` den vorigen nennen, sonst 404
  `drive.file_not_found` (auch für einen Ordner, den keine Verbindung der Person
  öffnet). Verbindung wie bei den Einzelheiten (die des Bereichs nur für einen über sie
  entstandenen Verweis, Admin außerhalb des Bereichs auditiert).
- `GET /api/drive/accounts/{id}/browse?folder=&q=&limit=&cursor=`: Wurzel, ein Ordner
  oder Dateien, deren Name `q` enthält, im ganzen Konto; nur die eigene Verbindung
  (mit `drive.connect`, sonst 404 `drive.account_not_found`, Review M11 R5-3) oder
  die eines Bereichs mit `drive.moderate` (eine fremde: 404 `drive.account_not_found`,
  ein Bereich, den man liest, ohne Moderation: 403); nicht aktiv: 409
  `drive.account_unavailable` mit `details.state`.
- `GET /api/drive/search?q=&limit=&cursor=`: Antwort `items` (je `link`, ein
  `DriveLinkOut`, und `file`: `id`, `name`, `mime`, `kind`, `size`, `modified`,
  `web_link`, `convertible`, `copyable`), `next_cursor`, `truncated`. `convertible` (an
  `DriveLinkOut` und jedem Eintrag der Listen, Review M11 R7-4) sagt nach
  `takeover.convertible_type`, ob „Als Seite übernehmen“ den Typ umwandeln kann,
  `copyable` ebenda nach `fetching.copyable_type`, ob die Datei eigene Bytes hat (alles
  außer Googles eigenen Typen `application/vnd.google-apps.*`); die Oberfläche führt
  keine eigene Liste der Typen. Die Ordnerverweise, die man liest (`readable_links_sql`,
  höchstens 500, älteste zuerst), je über eine Verbindung: die des Bereichs, wenn der
  Verweis über sie entstand und man dort `drive.read` hat; sonst die eigene, über die
  angehängt wurde, sonst die eigene älteste aktive; nie die einer anderen Person. Je
  Verbindung ihre Ordner (`folder_ids`, sonst der Ordner) in Anfragen zu höchstens 40,
  höchstens 8 Anfragen; mehr, eine abgelehnte Verbindung oder Googles
  `incompleteSearch`: `truncated`. Eine Antwortseite ist eine Seite von Googles Antwort
  auf eine Anfrage. Ein Treffer nennt den ältesten Verweis, dessen Ordner ihn enthält,
  nach Googles Antwort neu gelesen. Über die Verbindung eines Bereichs zählt ein Treffer
  nur, wenn sein Ordner noch unter dem verwiesenen liegt: nach der Suche aufwärts
  geprüft (`search_check.still_below`: höchstens 5 Schritte, höchstens 40 `files.get` je
  Antwortseite, jeder Ordner einmal; der Rest fehlt, `truncated`; Review M11 R5-4). Ohne
  diese Prüfung arbeitet die Suche auf dem letzten Einlesen (`folder_ids`); die
  Übernahme als Seite (Task 6) prüft die Kette ebenfalls bei Google, nie über
  `folder_ids`, und so müssen es die Agenten (Task 17). Der Zeiger trägt Nummer der
  Anfrage, Googles Seitenzeichen, die als verschwunden gemeldeten Ordner und eine
  Prüfsumme der Anfragen; sind die Anfragen inzwischen anders: 409
  `drive.search_changed`.
- Alle drei Listen und „neu einlesen“ zählen unter `long:drive:<principal>` (429
  `drive.limited`); ein Zeiger, der nicht zu Liste, Person, Verweis, Pfad, Konto oder
  Text passt oder verändert wurde, ist 422 `validation_failed`, bevor gezählt oder
  gefragt wird. Lehnt Google eine Verbindung ab, steht sie auf *neu verbinden* (wie
  beim Öffnen, nach `id` gesperrt).
- Übernahme als Seite (Task 6): `POST /api/drive/links/{id}/page` mit `space_id`,
  optional `parent_id` und `file_id` (eine Datei unter dem verwiesenen Ordner; sonst
  die verwiesene Datei), Antwort 201 `page` (ein `PageOut`, Entwurf, Version mit Quelle
  `import`, ohne Ereignisse der Seite), `link` (der Verweis der neuen Seite auf die
  Quelle, über die Verbindung, die die Datei öffnete) und `truncated` (die Seite hält
  weniger als die Datei: mehr als 500 Zeilen einer Tabelle, mehr als 200.000 Zeichen).
  Reihenfolge: gezählt unter `long:drive:<principal>` (429 `drive.limited`), der
  Verweis wie jede Route (404 `drive.link_not_found`), `page.create` im Bereich (403
  oder 404 des Bereichs), eine `file_id` an einem Verweis auf eine Datei 422
  `drive.not_a_folder`, ein Ordner oder ein beim Anhängen nicht umwandelbarer Typ 422
  `drive.conversion_unavailable` (alles, bevor Google gefragt wird); dann geöffnet wie
  die Einzelheiten, in einen anderen Bereich als den des Verweises nur über eigene
  Verbindungen; eine genannte Datei per `files.get` und ihre `parents` bis zu 5 Schritte
  hinauf (sonst 404 `drive.file_not_found`; auch eine verwiesene Datei: ihre Ordner
  zählen für die Sperre); dann Googles Export (Docs `text/markdown`, Sheets
  `text/csv`, Slides `text/plain`) oder die Datei (`alt=media`), höchstens
  `HERD_DRIVE_READ_MAX_BYTES` (413 `drive.file_too_large`; Googles 403
  `exportSizeLimitExceeded` ebenso, R6-3, bei J1 zu bestätigen).
  Umgewandelt in einem Thread (`takeover.CONVERTERS`, dasselbe Register wie für
  Anhänge: `conversion/registry.py`, M5 Rest Entscheidung 1; Googles drei Typen meldet
  `takeover.py` mit `register` an, nur im Prozess, nie im begrenzten Kindprozess;
  Sheets als Tabelle mit Komma (`tables.from_sheet`), eine Datei `text/csv` mit dem
  Trennzeichen ihrer ersten Zeile (`tables.from_csv`); `takeover.text_of` nutzt
  auch Task 17); Text und Zellen maskiert, HTML nur über
  `core/html_text.to_markdown`, nie rohes HTML. Gesperrt (`page.no_ai`, der neue
  Verweis `no_ai`) nach `drive/locks.py` (R6-1; dieselbe Regel nutzt Task 17): ein
  Verweis der Datei oder eines Ordners der Kette über ihr (die bis zu 5 Schritte, der
  verwiesene Ordner eingeschlossen) ist irgendwo in der Organisation gesperrt (selbst
  oder über seine Seite), oder der letzte Durchlauf eines gesperrten Ordner-Verweises
  (`folder_ids`) hält einen Ordner der Kette; oder der Bereich des benutzten Verweises
  hat die Richtlinie `none` (`locks.locked_as_copy`, Prüfung M5 MB5-4, Stand dieses
  Augenblicks; nur dieser Bereich und nur für das, was hier entsteht: Agenten lesen einen
  Verweis nach ihrer eigenen Regel, und die zählt den neuen, gesperrten Verweis für die
  Datei überall, Audit AU1-3: so belassen, die Sperre folgt dem Inhalt). Eine Sperre weiter oben, als beide
  reichen, sieht die Übernahme nicht; ebenso nichts, was die öffnende Verbindung nicht
  sieht (Kette über eine eigene Verbindung, Prüfung M11 Task 7). Reiner Text: auch Zeichen, die nur am
  Zeilenanfang wirken (`-`, `+`, `=`, `1.`), sind maskiert (R6-2). Audit
  `drive.taken_over` (am Verweis: `page_id`, `space_id`, `link_id`, `no_ai`; nie Name
  oder Text). Der Name der Datei wird der Titel der Seite; deren eigenes
  `page.created` nennt wie bei jeder Seite ihren Pfad.
- Kopie als Anhang (M5 Rest Task 9): `POST /api/drive/links/{id}/attachment` mit
  `page_id` und optional `file_id` (eine Datei unter dem verwiesenen Ordner), Antwort
  201 `AttachmentOut`. Zählt gegen die Schreibgrenze, auch die der Uploads, und unter
  `long:drive:<principal>` (429 `drive.limited`). Reihenfolge, alles bevor Google
  gefragt wird: der Verweis wie jede Route (404 `drive.link_not_found`), `page.edit` an
  der Seite (deren eigenes 404 oder 403), eine `file_id` an einem Verweis auf eine Datei
  422 `drive.not_a_folder`, ein Typ ohne eigene Bytes 422 `drive.copy_unavailable` (an
  Googles Antwort noch einmal geprüft). Dann geöffnet wie die Übernahme, an die Seite
  eines anderen Bereichs nur über eigene Verbindungen; die Kette der Datei jetzt bei
  Google gelesen (404 `drive.file_not_found`), nie über `folder_ids`; eine Größe über
  `HERD_ATTACHMENT_MAX_BYTES`, die Google nennt, 413 `attachment.too_large` vor dem
  Laden, sonst beim Lesen gezählt. Gespeichert wird über `AttachmentService.upload`: Typ
  am Inhalt (415 `attachment.type_not_allowed`, `attachment.type_mismatch`), Virenscan
  (422 `attachment.rejected_by_scan`), Umwandlung, Ereignis und Audit wie bei jedem
  Upload. Verweis, Seite und Verbindung werden vor dem Speichern der Datei noch einmal
  angesehen (eine Ablehnung speichert nichts) und danach geprüft, in der Transaktion,
  die den Anhang anlegt; `attachment.no_ai`, wenn `locks.locked_as_copy` es dann
  sagt. Diese Transaktion hält die Verbindung, die Verweise, die für die
  Datei zählen, und deren Seiten `FOR SHARE`: Auf eine Sperre, die gerade gesetzt wird,
  wartet sie, eine spätere wartet auf die Kopie. Während Google, der Scanner oder die
  Ablage antwortet, ist keine Transaktion offen. Der Grabstein der Datei steht fest,
  bevor sie gespeichert wird: Die Datei einer danach abgelehnten Kopie geht wie die
  eines gelöschten Anhangs nach 48 Stunden. Audit
  `drive.copied` (am Verweis: `attachment_id`, `page_id`, `space_id`, `no_ai`; nie Name
  oder Inhalt; den Dateinamen nennt wie bei jedem Upload `attachment.uploaded`).
- Agenten (Task 17, `drive/agent_access.py`, `drive/agent_reading.py`; die Werkzeuge in
  `agents/toolbox/drive_*.py`): Ein Lauf kennt einen Verweis nach
  `sight.readable_links_sql` (sein Akteur) und `sight.for_agents_sql` (Richtlinie für
  seinen Datenort, keine Sperre) zugleich, sonst `No Drive links found (or not
  readable).`, dieselben Worte wie für eine unbekannte ID. Über die Verbindung eines
  Bereichs nur bei `via_space`, aktiver Verbindung und `drive.read` des Laufs; sonst
  die eigene der fragenden Person nur in ihrer Direktnachricht allein mit dem Agenten
  oder ihrer eigenen Aufgabe (`agents/own_things.py`), mit persönlicher Marke. Eine
  Datei unter einem Ordner nur, wenn der Ordner in ihrer Kette bei Google liegt
  (`locks.chain_of`), und nicht, wenn die Kette irgendwo gesperrt ist
  (`locks.locked_chain`); ein Suchtreffer ebenso nicht, wenn seine Kette bei Google bis
  zum verwiesenen Ordner gesperrt ist (`search_check.chain_to`, höchstens 40
  `files.get` je Verbindung und Suche; ein Treffer, dessen Kette das nicht klärt, fällt
  weg und die Antwort sagt, dass nicht alles durchsucht wurde; Prüfung M11 R17-3: nie
  nur nach den gespeicherten Durchläufen). Was ein Lauf über einen Verweis liest,
  vermerkt dessen Ziel wie das Lesen des Ziels selbst: eine Seite wie `read_page` (ein
  Entwurf als Entwurf, der dann bei seinen Bearbeitenden bleibt), ein Ticket wie
  `read_ticket` (R17-1). Text nach `takeover.text_of` bis `HERD_DRIVE_READ_MAX_BYTES`,
  dem Modell höchstens 200.000 Zeichen in Teilen, die mit ihrer Kopfzeile (Name auf
  200 Zeichen gekürzt) in den Schnitt der Schleife passen; Listen enden eine Seite vor
  diesem Schnitt (R17-2). Google wird zwischen zwei Transaktionen gefragt
  (`agents/outside_step.py`); höchstens `HERD_DRIVE_MAX_READS_PER_RUN`
  Werkzeugaufrufe je Lauf, die Google gefragt haben (nicht Anfragen an Google).
  Nicht über `/mcp`.
