# Kalender: Bedienung, Verwaltung und Betrieb

[English](../CALENDAR.md) · **Deutsch**

Diese Seite beschreibt den Kalender für drei Leserkreise. Jeder Teil steht für sich;
lies den, der zu dir passt.

| Wer du bist | Dein Teil | Was darin steht |
|---|---|---|
| Du benutzt den Kalender | [Für Personen: den Kalender benutzen](#für-personen-den-kalender-benutzen) | Termine, Serien, Einladungen, Erinnerungen, freie Zeit finden, Import und Export, Abos, Feeds, eigene Kalender bei Google oder einem anderen Dienst verbinden |
| Du verwaltest einen Bereich oder die Organisation | [Für die Verwaltung: Einstellungen, Rechte und Audit](#für-die-verwaltung-einstellungen-rechte-und-audit) | wer was darf, Kalender eines Bereichs, die Kalender-Einstellungen, eine Google-App einrichten, was Admins sehen, was im Audit steht |
| Du richtest die Installation ein und überwachst sie | [Betrieb](#betrieb) | Einstellungen, die Arbeit des Workers im Hintergrund, Metriken, Alarme, Grenzen |

Die ersten beiden Teile kommen ohne Fachwörter der Technik aus. Der Teil „Betrieb“
nennt Einstellungen, Metriken und Alarme beim Namen. Danach folgt ein
[Nachschlageteil](#nachschlagen-die-regeln-im-einzelnen) für Betrieb und Entwicklung:
die genauen Regeln mit Schnittstellen, Codes und Grenzen, auf die sich die anderen
Dokumente beziehen.

![Der Kalender als Woche, links die Kalender, Sprints und Fälligkeiten von Tickets eingeblendet](../images/tour/de/22-calendar-week.webp)

![Ein Termin einer Serie mit Eingeladenen, ihren Antworten und einer Erinnerung](../images/tour/de/23-calendar-event.webp)

## Für Personen: den Kalender benutzen

### Den Kalender öffnen und ansehen

- **Öffnen:** In der Seitenleiste steht unter „Arbeit“ der Eintrag „Kalender“. Er zeigt
  die Kalender aller Bereiche, in denen du Mitglied bist, und deinen eigenen.
- **Aus einem Bereich:** Auch jeder Bereich hat oben den Eintrag „Kalender“. Dann
  siehst du nur die Kalender dieses Bereichs, und die Reiter des Bereichs bleiben
  stehen. „Alle meine Kalender“ zeigt wieder alle.
- **Dein eigener Kalender:** Jede Person hat „Mein Kalender“ in ihrem persönlichen
  Bereich. Im Bereich „Allgemein“ gibt es einen gemeinsamen Kalender. Beide entstehen
  von selbst.
- **Vier Ansichten:** Monat, Woche, Tag und Agenda. Die Agenda ist eine Liste der
  nächsten 30 Tage. Mit „Heute“ und den Pfeilen blätterst du.
- **Die Kalenderliste** am Rand zeigt deine Kalender nach Bereich, jeden mit seiner
  Farbe. Mit dem Schalter davor blendest du einen Kalender aus und wieder ein. Das
  merkt sich dein Browser.
- **Was an einem Kalender stehen kann:** „nur lesen“ (du darfst dort keine Termine
  eintragen), „Abo“ (ein Kalender von einer Adresse im Netz, nur zum Lesen) und
  „verknüpft“ (ein Kalender, den du mit einem anderen Dienst verbunden hast).
- **Suchen:** Die Suche oben auf der Seite findet Termine nach ihrem Titel.
- **Mit der Tastatur:** In der Monatsansicht wählst du mit den Pfeiltasten einen Tag.
  Pos1 und Ende springen an den Rand der Woche. Die Eingabetaste öffnet den Tag.
- **Mehr im Kalender zeigen:** Unter der Kalenderliste steht „Im Kalender einblenden“.
  Dort schaltest du ein, ob der Kalender auch Fälligkeiten von Tickets, Sprints und
  die nächsten Termine automatischer Aufgaben zeigt. Sie stehen gestrichelt da. Ein Klick
  führt zum Ticket, zu den Sprints oder zur automatischen Aufgabe.
- **Sehr volle Zeiträume:** Stehen in einem Zeitraum mehr als 2.000 Termine, zeigt die
  Seite ihn nicht ganz. Wähle dann eine kürzere Ansicht (Woche oder Tag) oder nur
  einen Bereich.

### Die eigene Zeitzone

- Der Kalender zeigt alle Zeiten in deiner Zeitzone. Sie steht in deinem Profil.
- Hast du noch keine, übernimmt die App bei der Anmeldung die deines Browsers und
  speichert sie für dich.
- Unter dem Titel der Seite steht, in welcher Zeitzone die Zeiten gezeigt werden.
  Steht dein Browser auf einer anderen (etwa auf einer Reise), sagt die Seite das und
  bietet „Im Profil ändern“ an.
- Ganztägige Termine bleiben in jeder Zeitzone auf ihrem Tag.

### Einen Termin anlegen

1. Drücke oben „Neuer Termin“. Der Knopf steht da, sobald du in einem der gezeigten
   Kalender Termine eintragen darfst.
2. Wähle den Kalender. Angeboten werden nur Kalender, in die du schreiben darfst.
3. Trage Titel, Beginn und Ende ein. Der Termin beginnt zunächst am gewählten Tag um
   9 Uhr. Verschiebst du den Beginn, wandert das Ende mit.
4. Wer will, setzt „Ganztägig“, eine Wiederholung, Ort und Beschreibung.
5. „Als belegt zeigen“ sagt, ob der Termin dich für andere als belegt zeigt.
   Ganztägige Termine sind zunächst frei.
6. „Privat“ verbirgt den Inhalt vor anderen (siehe „Private Termine“).
7. Du kannst gleich Personen einladen (siehe „Einladen und antworten“).

Der Termin erinnert dich von selbst 10 Minuten vorher. Bei ganztägigen Terminen gibt
es keine Erinnerung von selbst.

### Einen Termin ansehen, ändern oder löschen

- **Ansehen:** Ein Klick auf einen Termin öffnet ihn. Du siehst Zeit, Ort, Kalender,
  Beschreibung, die Eingeladenen und ihre Antworten.
- **Ändern und löschen:** „Bearbeiten“ und „Löschen“ stehen da, wenn du in dem Bereich
  Termine schreiben darfst und den Termin ganz siehst. An Terminen aus einem Abo
  stehen sie nie.
- **Verschieben:** Du verschiebst einen Termin, indem du seine Zeiten änderst. Mit der
  Maus ziehen lässt er sich nicht.
- **Als Datei mitnehmen:** Unten im Termin steht „Als .ics-Datei herunterladen“. Die
  Datei lässt sich in jedes andere Kalenderprogramm einlesen oder weitergeben.
- **Wenn zwei zugleich ändern:** Hat jemand den Termin geändert, während du ihn
  bearbeitest, sagt der Kalender das und bietet „Aktuelle Fassung laden“ an. Er
  überschreibt nie still, was die andere Person geändert hat.
- **Wenn es den Termin nicht mehr gibt:** Dann steht dort „Diesen Termin gibt es so
  nicht mehr.“

### Termine, die sich wiederholen

- **Wiederholungen:** täglich, wöchentlich an gewählten Wochentagen, monatlich (am
  selben Tag des Monats oder etwa „am zweiten Dienstag“ oder „am letzten Freitag“) und
  jährlich. Jede auch „alle 2 Wochen“ und so weiter.
- **Ende:** nie, an einem Tag oder nach einer Zahl von Terminen.
- **Ändern oder löschen:** Der Kalender fragt, was du meinst:
  - „Nur dieser Termin“: Nur dieser eine Termin ändert sich.
  - „Dieser und alle folgenden“: Die Serie wird an dieser Stelle geteilt.
  - „Alle Termine der Serie“: Die ganze Serie ändert sich.
- **Vorher gesagt:** Ändert „Dieser und alle folgenden“ oder „Alle“ die Zeiten oder
  die Wiederholung, können einzeln geänderte Termine dabei wegfallen. Der Kalender
  nennt vor dem Speichern, wie viele.
- **„Eigene Regel“:** So heißt eine Wiederholung, die der Kalender nicht in seinem
  Formular darstellen kann, etwa aus einer eingelesenen Datei. Sie bleibt, wie sie
  ist, solange du keine andere Wiederholung wählst.

### Private Termine

- Ein privater Termin zeigt anderen nur „Belegt“ und seine Zeit. Titel, Ort,
  Beschreibung und Eingeladene sehen sie nicht.
- Ganz sehen ihn nur, wer ihn organisiert, und wer eingeladen ist.
- „Privat“ ein- und ausschalten kann nur, wer den Termin organisiert, oder ein Admin.
- Was Admins sehen können, steht unter „Was Admins von deinen Kalendern sehen“.

### Einladen und antworten

- **Einladen:** Im Termin unter „Eingeladene bearbeiten“. Du kannst Personen aus dem
  Verzeichnis einladen, Agenten (wenn du mit Agenten arbeiten darfst) und Adressen
  von außerhalb. Jede Einladung ist „Erforderlich“ oder „Optional“. Höchstens 100 je
  Termin.
- **Was die Eingeladenen sehen:** Der Termin steht in ihrem Kalender, und sie
  bekommen eine Nachricht in ihrer Aktivität. Eingeladene sehen den
  Termin auch dann, wenn sie den Bereich sonst nicht sehen dürfen. Nur diesen einen
  Termin, nichts sonst aus dem Bereich.
- **Antworten:** „Zusagen“, „Vielleicht“ oder „Absagen“, im Termin oder gleich in der
  Aktivität.
- **Was du als Organisatorin erfährst:** Sagt jemand ab oder antwortet „Vielleicht“,
  steht das in deiner Aktivität.
- **Wenn sich die Zeit ändert:** Die Antworten der anderen stehen wieder auf offen, und
  sie werden benachrichtigt. Ein neuer Titel oder Ort ändert keine Antwort.
- **Absagen und Löschen:** Wird ein Termin abgesagt oder gelöscht, erfahren es die
  Eingeladenen.
- **Serien:** Einladungen und Antworten gelten für die ganze Serie. Ein einzeln
  geänderter Termin hat danach seine eigene Liste.
- **Adressen von außerhalb:** Der Kalender verschickt selbst keine E-Mails. An einer
  solchen Adresse steht „nicht zugestellt“. Gib dann die Datei des Termins weiter
  („Als .ics-Datei herunterladen“). Eine Ausnahme: Liegt der Termin in einem
  Kalender, den du in beide Richtungen mit Google verbunden hast, lädt Google die
  Adresse ein. Dann steht dort „wird über Google zugestellt“ und danach „über Google
  zugestellt“.
- **Agenten:** Ein eingeladener Agent gilt sofort als zugesagt. Die Einladung lässt
  ihn nichts tun.
- **Nachrichten zu Terminen** stehen nur in deiner Aktivität, nie in einem Kanal oder
  einer Direktnachricht.

### Sich erinnern lassen

- **Eigene Erinnerungen:** Im geöffneten Termin stehen deine Erinnerungen. Bis zu
  drei je Termin: zu Beginn, 5, 10, 15 oder 30 Minuten, 1 oder 2 Stunden, 1 oder 2
  Tage oder 1 Woche vorher. „Erinnerungen speichern“ übernimmt sie.
- **Nur für dich:** Jede Person hat ihre eigenen Erinnerungen. Niemand sonst sieht
  sie.
- **Wo sie ankommen:** in deiner Aktivität.
- **Von selbst:** Wer einen Termin mit Uhrzeit anlegt oder zusagt, wird 10 Minuten
  vorher erinnert. Wer absagt, verliert seine Erinnerungen an dem Termin.
- **Serien:** Eine Erinnerung an einer Serie gilt für jeden ihrer Termine.
- **Verschobene Termine:** Wird ein Termin verschoben, erinnert er zur neuen Zeit.
- **Private Termine anderer:** Auch an einen Termin, den du nur als „Belegt“ siehst,
  kannst du dich erinnern lassen. Die Erinnerung nennt dann keinen Titel.

### Sehen, wer Zeit hat, und freie Zeit finden

Das geht für alle außer Gästen.

- **Verfügbarkeit:** Beim Anlegen und Ändern eines Termins zeigt der Kalender für
  dich und die Eingeladenen, wann sie an dem Tag belegt sind. Du siehst nur, dass
  jemand belegt ist, nie womit.
- **„Zeit finden“:** sucht Zeiten, zu denen alle frei sind. Du gibst die Dauer, den
  Zeitraum (höchstens 62 Tage) und die Arbeitszeit an (zunächst 9 bis 17 Uhr, ohne
  Wochenende). Ein gewählter Vorschlag wird Beginn und Ende des Termins.
- **Grenzen:** höchstens 50 Personen auf einmal und 60 Abfragen in 10 Minuten. Wer
  mehr fragt, wartet kurz.
- **Was als belegt zählt:** Termine in deinem persönlichen Bereich, Termine, die du
  organisierst, und Termine, zu denen du eingeladen bist und nicht abgesagt hast.
  Jeweils nur, wenn sie als belegt gelten. Abos machen niemanden belegt. Agenten sind
  immer frei.

### Kalender anlegen, ändern und archivieren

Das geht in Bereichen, die du moderierst. Deinen persönlichen Bereich moderierst du
immer selbst.

- **Anlegen:** oben „Kalender verwalten“ → „Neuer Kalender …“. Du wählst Bereich,
  Namen, Farbe und Zeitzone. Ein Bereich fasst höchstens 20 Kalender.
- **Ändern:** in der Kalenderliste das Menü am Kalender → „Bearbeiten …“.
- **Archivieren:** im selben Menü „Archivieren …“. **Achtung: Das löscht alle Termine
  des Kalenders für alle**, auch für Eingeladene, und lässt sich nicht zurücknehmen.
  Der Kalender fragt vorher. „Mein Kalender“ und der gemeinsame Kalender in
  „Allgemein“ lassen sich nicht archivieren.

### Termine aus einer Datei einlesen und als Datei ausgeben

Kalenderprogramme tauschen Termine als Dateien mit der Endung `.ics` aus.

- **Ausgeben:** im Menü am Kalender „Als .ics-Datei exportieren“. Das darf, wer den
  Kalender lesen darf. Private Termine anderer stehen in der Datei nur als belegt.
- **Einlesen:** im Menü am Kalender „Termine importieren …“. Das dürfen Moderatoren
  des Bereichs. Datei wählen, „Importieren“.
- **Das Ergebnis** nennt, wie viele Termine angelegt, aktualisiert und unverändert
  sind, und unter „Nicht übernommen“, was der Kalender ausgelassen hat und warum.
- **Zweimal dieselbe Datei:** Ein Termin, den es aus derselben Quelle schon gibt,
  wird aktualisiert, nicht verdoppelt.
- **Größe:** Eine Datei darf im Standard 5 MiB groß sein. Ist sie zu groß oder zu
  aufwendig, sagt der Kalender das.
- **Eingeladene aus einer Datei** werden als Adressen übernommen. Eine Einladung
  bekommen sie von hier nicht.

### Einen Kalender aus dem Netz abonnieren

Ein Abo zeigt einen Kalender von einer Adresse im Netz, etwa Feiertage oder den
Kalender eines Vereins. Es ist nur zum Lesen.

- **Abonnieren:** „Kalender verwalten“ → „Kalender abonnieren …“, in einem Bereich,
  den du moderierst. Du gibst die Adresse an, dazu Bereich, Namen, Farbe und
  Zeitzone.
- **Aktuell halten:** Der Kalender holt die Adresse von selbst ab, im Standard jede
  Stunde. „Abo verwalten …“ im Menü am Kalender zeigt den Zustand und bietet „Jetzt
  abrufen“, „Pausieren“, „Adresse ändern“ und „Abo beenden …“.
- **Die Adresse bleibt verborgen:** Eine solche Adresse kann ein Geheimnis enthalten.
  Nach dem Abonnieren zeigt der Kalender nur noch den Namen des Servers, nie die
  ganze Adresse.
- **Wenn das Abrufen scheitert:** Nach fünf Fehlschlägen in Folge hält das Abo an.
  Die Moderatoren des Bereichs erfahren es in ihrer Aktivität („Abo pausiert“).
  „Fortsetzen“ startet es wieder.
- **Abo beenden** löscht seine Termine hier, wie Archivieren.
- **Abos machen niemanden belegt.**

### Den Kalender in einem anderen Programm lesen (Feeds)

Ein Feed gibt einen deiner Kalender oder „Meine Termine“ an ein anderes
Kalenderprogramm, etwa Thunderbird, Apple Kalender oder Nextcloud. Das Programm ruft
ihn mit Benutzername und Passwort ab. Feeds gibt es nur, wenn die Verwaltung sie
eingeschaltet hat, und nicht für Gäste.

- **Anlegen:** „Kalender verwalten“ → „Feeds …“ → „Neuer Feed“. Du wählst den Kalender
  oder „Meine Termine“ (alles, was du organisierst oder wozu du eingeladen bist).
- **„Nur belegte Zeiten“:** Dann zeigt der Feed keine Inhalte, nur wann du belegt
  bist.
- **Einmal gezeigt:** Danach zeigt der Kalender Adresse, Benutzername und Passwort
  **genau einmal**. Trage sie gleich in dein Programm ein. Später lassen sie sich
  nicht mehr anzeigen; dann legst du einen neuen Feed an.
- **Mit Authenticator-App:** Hast du für deine Anmeldung eine Authenticator-App
  eingerichtet, fragt der Kalender beim Anlegen nach ihrem Code.
- **Was der Feed zeigt:** bei jedem Abruf das, was du gerade sehen darfst. Private
  Termine anderer nur als belegt.
- **Widerrufen:** In der Liste der Feeds. Das Programm bekommt danach nichts mehr.
- **Grenzen:** höchstens zehn Feeds je Person, je Feed 30 Abrufe in 10 Minuten.
- **Feeds enden von selbst**, wenn die Verwaltung Feeds ausschaltet, wenn dein Konto
  deaktiviert oder zum Gast wird oder wenn der Kalender archiviert wird.

### Was ein Agent mit deinem Kalender tun kann

Das gilt, wenn deine Organisation Agenten nutzt.

- **Lesen:** Ein Agent liest die Kalender der Bereiche, die er lesen darf. Private
  Termine anderer sieht er nur als belegt.
- **Deine eigenen Termine** liest ein Agent nur, wenn du ihn in einer Direktnachricht
  allein mit ihm fragst. In einem Kanal sieht er von dir nur, wann du belegt bist.
- **Freie Zeit finden:** Ein Agent kann für mehrere Personen freie Zeiten suchen. Er
  nennt dabei nie, womit jemand belegt ist.
- **Vorschläge:** Ein Agent kann dir einen Termin vorschlagen. Der Vorschlag steht als
  gestrichelte Karte über der Kalenderansicht und in deiner Aktivität. Nur du siehst
  ihn. „Annehmen“ legt den Termin als deinen an, „Ablehnen“ verwirft ihn. Ein offener
  Vorschlag verfällt nach 14 Tagen.
- **Direkt eintragen:** In die Kalender eines Bereichs trägt ein Agent nur ein, wenn
  der Bereich das erlaubt. In deinen persönlichen Kalender nur in der Direktnachricht
  allein mit dir, und erst, wenn du zugestimmt hast.
- **Adressen von außerhalb einladen** kann ein Agent nur mit deiner Zustimmung zu
  genau dieser Einladung.
- **Kennzeichen:** An einem Termin, den ein Agent angelegt hat, steht „Von einem
  Agenten angelegt“.

### Verbundene Kalender in der Oberfläche

Du kannst eigene Kalender bei Google oder bei einem anderen Kalenderdienst (über
CalDAV) mit dem Kalender hier verbinden. Dann stehen deine Termine von dort hier, und
je nach Wahl gehen Änderungen in beide Richtungen. Das geht, wenn die Verwaltung den
Schalter „Eigene Kalender verbinden“ eingeschaltet hat, und nicht für Gäste. Ist das
Verbinden für dich aus, siehst du deine Konten weiter und kannst sie trennen oder
anhalten, sonst nichts.

#### Wo es steht

- Kalender → „Kalender verwalten“ → **„Verbundene Kalender …“**. Dort stehen deine
  Konten, je mit Zustand, verknüpften Kalendern und Knöpfen; oben „Konto verbinden“
  und „Konflikte“. Höchstens fünf Konten je Person. Mehrere Google-Konten heißen nach
  ihrer Google-App („Google · Firma“), wenn jedes eine andere nutzt, sonst gezählt
  („Google“, „Google 2“).
- Verknüpfte Kalender erscheinen in deinem persönlichen Bereich wie andere Kalender,
  in der Kalenderliste mit „verknüpft“ (in beide Richtungen) oder „nur lesen“.
- Wird einer gerade nicht abgeglichen, steht daneben ein Hinweis, der zu den
  verbundenen Kalendern führt: **„angehalten“**, **„Abgleich scheitert“**, **„neu
  verbinden“**, oder am Kalender selbst **„zu groß“** bzw. **„dort weg“**.
- In einen angehaltenen, scheiternden oder neu zu verbindenden Kalender kannst du
  weiter Termine eintragen; sie gehen hinaus, sobald er wieder abgeglichen wird. Ein
  Kalender „zu groß“ oder „dort weg“ ist hier nur zu lesen.
- Das Menü eines verknüpften Kalenders bietet „Verknüpfung lösen …“ statt
  „Archivieren“. Ein verknüpfter Kalender lässt sich nicht archivieren.
- Deine Aktivität sagt, wenn ein Konto neu verbunden werden muss, der Abgleich immer
  wieder scheitert, ein Kalender zu groß oder dort weg ist oder eine Änderung verloren
  hat. „Öffnen“ führt zu den Konflikten, wenn nur solche warten, sonst zu den
  verbundenen Kalendern.

#### Was Admins sehen (J1)

Vor dem Verbinden und beim Wählen der Kalender steht der Hinweis: Abgeglichene Termine
liegen in deinem persönlichen Bereich. Ein Admin kann deinen persönlichen Bereich
öffnen und sieht dann auch diese Termine; das wird im Audit festgehalten. Mit „Nur
Verfügbarkeit (keine Inhalte)“ liegen keine Inhalte hier, nur die Zeiten, in denen du
belegt bist.

#### Google Kalender verbinden (für Personen)

1. „Konto verbinden“ drücken und **„Google Kalender“** wählen.
2. Gibt es mehrere Google-Apps der Organisation, die gewünschte wählen (sonst steht
   keine Auswahl da). Gibt es keine, steht dort „Die Verwaltung hat noch keine
   Google-App eingerichtet“: dann zuerst die Verwaltung fragen.
3. **„Weiter zu Google“**: Der Browser geht zu Google. Dort mit dem Google-Konto
   anmelden, dessen Kalender verbunden werden sollen, und den Zugriff auf die Kalender
   erlauben. Ein Passwort wird hier nie eingegeben.
4. Google schickt zurück auf „Verbundene Kalender“; oben steht, wie es ausging
   („verbunden“, „abgebrochen“, „abgelaufen“ …). Bricht man bei Google ab, wird nichts
   verbunden; das Konto wartet dann mit „Wartet auf deine Zustimmung bei Google“ und
   dem Knopf **„Bei Google zustimmen“**. Die Meldung steht nur dieses eine Mal; ein
   Neuladen sagt sie nicht noch einmal. Scheitert schon der Weg zu Google, legt ein
   zweites „Weiter zu Google“ kein weiteres Konto an, sondern fragt für das eben
   angelegte noch einmal.
5. **„Kalender wählen …“** und je Kalender den Abgleich wählen (siehe „Kalender
   wählen“), dann „Verknüpfen“.

#### Einen CalDAV-Server verbinden (für Personen)

CalDAV bieten zum Beispiel Nextcloud, iCloud, Fastmail und mailbox.org an. Man braucht
die Adresse des Servers, den Benutzernamen und ein **App-Passwort**: ein eigenes
Passwort nur für diesen Zugang, das man in den Einstellungen des Kalenderdienstes
anlegt (bei iCloud „App-spezifisches Passwort“ unter appleid.apple.com, bei Nextcloud
unter Einstellungen → Sicherheit → „Neues App-Passwort erstellen“, bei Fastmail unter
Einstellungen → Passwörter & Sicherheit → App-Passwörter). Das Hauptpasswort gehört
hier nicht hinein.

1. „Konto verbinden“ drücken und **„CalDAV-Server“** wählen.
2. Unter **„Adresse des Servers“** die Adresse eintragen, wie der Dienst sie nennt,
   etwa `cloud.example.com`, `https://caldav.fastmail.com` oder
   `https://caldav.icloud.com` (ohne `https://` ergänzt der Kalender es), und
   **„Server suchen“** drücken. Dabei geht noch kein Passwort weg.
3. Der Kalender zeigt den Server, den er unter dieser Adresse gefunden hat (auch, wenn
   die Adresse dorthin weiterleitet). Nur an diesen Server geht gleich das Passwort.
   Kennt man ihn, **„Ja, diesen Server verwenden“**; sonst „Andere Adresse“.
4. **Benutzername** und **App-Passwort** eintragen, **„Verbinden“**. Der Kalender
   fragt den Server einmal mit diesem Zugang, bevor er ihn speichert. Das Passwort
   wird verschlüsselt gespeichert und nie wieder angezeigt; das Feld ist beim nächsten
   Öffnen leer.
5. Liegen die Kalender auf einem **zweiten Server** (bei iCloud üblich, etwa
   `p42-caldav.icloud.com`), nennt der Kalender ihn, bevor das Passwort dorthin geht.
   Gehört er zum Dienst, **„Auch diesen Server bestätigen und verbinden“**. Ein Konto
   fasst höchstens drei Server; verteilt sich der Dienst auf mehr, sagt der Kalender
   das und bietet kein Bestätigen an (so lässt er sich hier nicht verbinden).
6. Kann der Server Änderungen nicht gezielt melden, steht dort „Mit diesem Server ist
   kein Abgleich möglich“. Ein solcher Kalender lässt sich nur lesend als Abo über
   seine Adresse einbinden (siehe „Einen Kalender aus dem Netz abonnieren“).
7. **„Kalender wählen …“** wie bei Google.

Ändert man das App-Passwort beim Dienst, am Konto **„Neues App-Passwort …“** drücken
und Benutzername und neues App-Passwort eintragen.

#### Kalender wählen und der Abgleich

„Kalender wählen …“ fragt den Dienst jedes Mal neu, welche Kalender es gibt (höchstens
30-mal in 10 Minuten; sonst steht „Zu viele Anfragen an den Kalenderdienst“). Je
Kalender:

- **In beide Richtungen:** Änderungen hier gehen zum Dienst und umgekehrt. Nur, wo der
  Dienst den Kalender schreiben lässt; sonst wird diese Wahl nicht angeboten.
- **Nur lesen:** der Kalender kommt herein, Änderungen hier gibt es nicht.
- **Nur Verfügbarkeit (keine Inhalte):** nur „belegt“ kommt herein, kein Titel, Ort
  oder Text; die Termine heißen im Kalender „Belegt“. Wird die Verknüpfung gelöst und
  die Termine behalten, heißen sie danach „Ohne Titel“: der Kalender ist dann ein
  gewöhnlicher.

Abgeglichen wird von selbst alle paar Minuten (im Standard alle fünf) und gleich nach
einer Änderung hier.

Der Modus lässt sich in der Liste der verknüpften Kalender umstellen. Ein Wechsel zu
oder von „Nur Verfügbarkeit“ und jeder Wechsel weg von „In beide Richtungen“ leert den
Kalender und liest ihn neu; Änderungen von hier, die noch nicht beim Dienst sind, gehen
dabei verloren, und wer hier zu einem seiner Termine eingeladen ist, verliert ihn hier.
Darum fragt der Kalender vorher. Ist das Konto pausiert oder gestört, bleibt der
Kalender bis zum nächsten Abgleich leer.

Termine, die jemand anderes beim Dienst organisiert, und solche, die größer sind, als
hier gelesen wird (mehr als 100 Gäste, ein zu langer Text, zu viele Ausnahmen), lassen
hier nur „belegt“, die eigene Antwort und die eigenen Erinnerungen ändern. Öffnet man
so einen Termin, sagt er warum und bietet nur **„Als belegt zeigen“** (sofort
gespeichert; bei einer Serie für alle ihre Termine), die Antwort und die
Erinnerungen; „Bearbeiten“, „Löschen“ und „Eingeladene bearbeiten“ stehen dort nicht.

**Ziel für Einladungen.** Unter den verknüpften Kalendern eines Kontos wählst du
unter „Ziel für Einladungen“ einen Kalender, der in beide Richtungen abgeglichen wird,
oder „keins“, und bestätigst mit „Übernehmen“. Dorthin geht eine Kopie jedes Termins,
den du hier organisierst oder zu dem du hier eingeladen bist. So stehen auch die
Termine aus den Kalendern deiner Bereiche in deinem Kalender beim Dienst. Andere
Kalender stehen nicht zur Wahl. Ist das Verbinden für dich aus, siehst du das Ziel nur
und kannst es mit „Ziel entfernen“ lösen. Hat sich das Konto inzwischen geändert, lädt
die Seite es neu und behält deine Wahl; du übernimmst sie dann noch einmal. Solange
ein Kalender Ziel ist, lässt sich sein Abgleich nicht von „In beide Richtungen“
wegstellen; wähle dann zuerst ein anderes Ziel oder „keins“.

#### Zustände eines Kontos

- **Wird abgeglichen:** alles läuft; darunter steht der nächste Abgleich.
  **„Jetzt abgleichen“** stößt ihn sofort an.
- **Der Abgleich scheitert:** fünf Versuche in Folge sind gescheitert; der Grund steht
  darunter, es wird weiter versucht.
- **Muss neu verbunden werden:** der Dienst hat den Zugang abgelehnt, oder der
  gespeicherte Zugang lässt sich nicht mehr lesen, weil der Schlüssel der Installation
  gewechselt hat (etwa nach einer Wiederherstellung; darunter steht dann „Der
  gespeicherte Zugang lässt sich nicht mehr lesen …“). CalDAV: „Neues App-Passwort …“;
  Google: „Neu verbinden“. Danach wird wieder abgeglichen; die verknüpften Kalender
  und ihre Termine bleiben.
- **Von dir angehalten:** mit „Anhalten“ selbst angehalten; „Fortsetzen“ setzt fort.
- **Angehalten:** der Abgleich ist für die Organisation aus oder für dich nicht
  eingeschaltet; er geht weiter, sobald er wieder an ist.
- Am einzelnen Kalender: **„Zu groß“** (über 20.000 Termine, wird nicht mehr
  abgeglichen), **beim Dienst gelöscht** oder nicht mehr freigegeben (was hier ist,
  bleibt), und wie viele Änderungen von hier noch warten.

#### Konflikte

Wurde ein Termin hier geändert, während er auch beim Dienst geändert wurde, gilt die
Fassung des Dienstes. Die eigene steht unter **„Konflikte“**: nur zum Lesen, mit
„Termin öffnen“, um nachzutragen, was man behalten will, und **„Erledigt“**, das sie
entfernt (sonst nach 30 Tagen; mit der Tastatur steht der Fokus danach auf der
nächsten Fassung). Zurückschreiben lässt sich eine aufbewahrte Fassung nicht. Oben führt „Verbundene Kalender“ zurück zu den Konten. Eine Fassung zeigt:

- Zeit (bei einer Serie das erste Vorkommen mit seinem Ende, bei ganztägigen, wie
  viele Tage jedes dauert), die Wiederholung in Worten („Wöchentlich am Montag, bis
  31.12.2026“; eine Regel, die der Kalender nicht in Worten kennt, als „Eigene Regel“
  mit der Regel selbst), zusätzliche und ausgelassene Daten, Ort, Text, Status,
  Sichtbarkeit, belegt/frei, Eingeladene und die eigene Antwort;
- jedes **geänderte Vorkommen** als eigenen Block, benannt nach dem Vorkommen, das es
  ersetzt (bei einer ganztägigen Serie nach dem Tag), mit dem, worin es von der Serie
  abweicht: seiner Zeit, wenn es verschoben ist, Titel, Ort, Text, Eingeladenen usw.

#### Trennen und lösen

- **„Trennen …“** am Konto beendet das Konto und alle seine Verknüpfungen,
  **„Lösen …“** an einem Kalender nur diese Verknüpfung. Beide fragen, was aus den
  Terminen hier wird: **behalten** (der Kalender bleibt als gewöhnlicher Kalender)
  oder **entfernen** (der Kalender wird archiviert; wer hier zu einem dieser Termine
  eingeladen ist, verliert ihn hier auch).
- Beim Dienst bleiben deine Termine, wie sie sind. Der Dialog sagt, was dort doch
  geschieht: Beim Trennen eines Google-Kontos wird der Zugang bei Google widerrufen;
  hat das Konto ein Ziel für Einladungen (oder ist der gelöste Kalender es), werden
  die Kopien deiner Einladungen dort gelöscht (beim Trennen höchstens 50 sofort, was
  darüber hinausgeht, bleibt dort; beim Lösen in den nächsten Abgleichen). Änderungen
  von hier, die noch nicht beim Dienst sind, kommen dort nicht mehr an.
- Mit der Tastatur: Danach steht der Fokus auf der Überschrift der Seite, des Kontos
  oder (auf der Kalenderseite) des Zeitraums.

Für Entwickler: Die Seiten sind `/calendar/accounts` und `/calendar/conflicts`; was
angeboten wird, kommt aus `/auth/me` (`calendar.sync`, `calendar.manage`). Die Regeln
dahinter stehen im Nachschlageteil unter „Verbundene Kalender verwalten“ und
„Spiegelkopien und Einladungen über den Abgleich“ (Modulprüfung M10b: A-5, C-1, C-5,
C-7, C-8, C-9, B-6, RC-M10b-3).

### Was Admins von deinen Kalendern sehen

- Admins haben die Kalender fremder Team-Bereiche und deinen persönlichen Kalender
  nicht in ihren Listen.
- Ein Admin kann einen fremden Bereich gezielt öffnen, auch deinen persönlichen. Dann
  sieht er dessen Kalender und Termine. Das wird jedes Mal im Audit festgehalten.
- Nur auf diesem Weg sieht ein Admin auch den Inhalt eines privaten Termins. Auch das
  steht im Audit.
- Deine verbundenen Konten, deine Konflikte, deine Feeds und die Vorschläge von
  Agenten an dich sieht niemand außer dir, auch kein Admin. Die Verwaltung sieht von
  einem verbundenen Konto nur, dass es besteht und in welchem Zustand es ist.

### Was der Kalender nicht kann

- Termine mit der Maus verschieben (ändere die Zeiten im Termin).
- Selbst E-Mails mit Einladungen verschicken (gib die Datei des Termins weiter, oder
  nutze einen mit Google verbundenen Kalender).
- Eine Fassung aus den Konflikten zurückschreiben (trage von Hand nach).
- Räume und Geräte buchen.
- Einen persönlichen Kalender für jemand anderen führen (nutzt dafür einen Kalender
  in einem Team-Bereich).
- Microsoft 365 verbinden.

Die ganze Liste mit Gründen steht unter [Was es (noch) nicht gibt](#was-es-noch-nicht-gibt).

## Für die Verwaltung: Einstellungen, Rechte und Audit

Dieser Teil ist für zwei Gruppen: für **Moderatoren**, die die Kalender eines Bereichs
pflegen, und für **Admins**, die den Kalender für die ganze Organisation einstellen.

### Wer was darf

Jeder Kalender gehört zu einem Bereich. Die Rolle im Bereich entscheidet:

| Rolle im Bereich | Was sie im Kalender darf |
|---|---|
| Leser | Kalender und Termine sehen, Kalender als Datei ausgeben, sich erinnern lassen |
| Autor | dazu Termine anlegen, ändern und löschen, Personen einladen |
| Moderator | dazu Kalender anlegen, ändern und archivieren, Termine aus Dateien einlesen, Kalender abonnieren |

Dazu gilt:

- **Eingeladene** sehen ihren Termin immer, auch ohne Rolle im Bereich. Sonst nichts
  aus dem Bereich.
- **Private Termine** sehen andere nur als „Belegt“.
- **Gäste** sehen Kalender nur in Bereichen, in denen sie Mitglied sind. Sie können
  keine eigenen Kalender verbinden, keine Feeds anlegen und nicht sehen, wer Zeit hat.
- **Den persönlichen Bereich** moderiert jede Person selbst.
- **Admins** stellen den Kalender für die Organisation ein (unten). Die Kalender
  fremder Bereiche stehen nicht in ihren Listen (siehe „Was Admins sehen“).

### Die Kalender eines Bereichs pflegen (Moderatoren)

Die Schritte stehen im Teil für Personen: „Kalender anlegen, ändern und archivieren“,
„Termine aus einer Datei einlesen und als Datei ausgeben“ und „Einen Kalender aus dem
Netz abonnieren“. Was Moderatoren wissen sollten:

- **Höchstens 20 Kalender je Bereich.** Archivierte zählen nicht mit.
- **Archivieren löscht.** Ein archivierter Kalender ist für alle weg und lässt sich
  nicht zurückholen. Seine Termine werden sofort gelöscht, mit Einladungen, Antworten
  und Erinnerungen, auch für Eingeladene außerhalb des Bereichs. Sie bekommen keine
  Absage; der Termin verschwindet bei ihnen. Wer die Termine behalten will, gibt den
  Kalender vorher als Datei aus.
- **Die Standardkalender** („Mein Kalender“ und der Kalender in „Allgemein“) lassen
  sich nicht archivieren.
- **Die Zeitzone eines Kalenders** gilt für neue Termine, die keine eigene nennen.
  Schon angelegte Termine behalten ihre.
- **Einlesen:** Ein Termin, den es aus derselben Quelle schon gibt, wird überschrieben.
  Private Termine, die die einlesende Person nicht ganz sieht, bleiben unberührt.
- **Abos:** Hält ein Abo nach fünf Fehlschlägen an, steht das in der Aktivität der
  Moderatoren. Unter „Abo verwalten …“ stehen der Grund und „Fortsetzen“. Liegt es
  nicht an der Adresse, sondern scheitern viele Abos zugleich, den Betrieb fragen.
- **Agenten:** Ob Agenten in die Kalender des Bereichs direkt schreiben oder nur
  vorschlagen, regelt die Einstellung des Bereichs „Wie Agenten Seiten ändern“. Steht
  sie auf „Direkt schreiben“, tragen Agenten der Stufe 3 dort auch Termine direkt ein.
  Sonst schlagen sie der fragenden Person den Termin vor.

### Die Kalender-Einstellungen der Organisation (Admins)

Unter **Verwaltung → Kalender-Einstellungen** stehen zwei Schalter. Beide sind am
Anfang aus.

- **„Eigene Kalender verbinden“:** Ist er an, dürfen alle außer Gästen eigene
  Kalender bei Google oder einem anderen Dienst verbinden.
  - Ausschalten hält alle Konten an. Es wird nichts gelöscht: Die verknüpften
    Kalender und ihre Termine bleiben, sie werden nur nicht mehr abgeglichen.
    Personen können ihre Konten weiter trennen.
  - Wieder einschalten setzt den Abgleich fort. Was eine Person selbst angehalten
    hat, bleibt angehalten.
- **„Feeds für andere Kalender-Apps“:** Ist er an, dürfen alle außer Gästen Feeds
  anlegen.
  - **Ausschalten beendet jeden Feed endgültig.** Wieder einschalten bringt keinen
    zurück; jede Person legt ihre Feeds neu an und trägt die neuen Zugangsdaten in ihr
    Programm ein. Darum fragt die Seite vorher.

Gespeichert wird nur der Schalter, den man selbst umgestellt hat. Jede Änderung steht
im Audit.

**Was das Konto einer Person mit ihrem Kalender macht:**

- Wird eine Person deaktiviert oder zum Gast, enden ihre Feeds, und ihre verbundenen
  Konten halten an.
- Wird sie wieder aktiv oder kein Gast mehr, laufen die Konten weiter. Feeds legt sie
  neu an.

### Für die Verwaltung: eine Google-App einrichten

Wie man die App bei Google anlegt, Schritt für Schritt und gemeinsam mit Anmeldung,
Drive und Gmail: [Google einrichten](GOOGLE.md).

Personen verbinden Google nur über eine Google-App der Organisation. Unter
**Verwaltung → Kalender-Einstellungen** stehen dafür „Google-Apps“ und die Übersicht
„Verbundene Konten“.

**Zuerst muss gelten** (sonst sehen Personen „Das Verbinden externer Kalender ist für
dich nicht eingeschaltet“, oder die Einrichtung scheitert):

- Auf derselben Seite ist der Schalter **„Eigene Kalender verbinden“** an.
- Der Betrieb hat die **öffentliche Adresse der Installation** gesetzt; ohne sie gibt
  es keine Weiterleitungs-URI.
- Der Betrieb hat den **Schlüssel der Installation** gesetzt. Ohne ihn wird der
  Clientschlüssel der App abgelehnt („Der Server hat keinen Schlüssel …“), und jeder
  Abgleich eines Google-Kontos scheitert.

Fehlt etwas davon, zuerst den Betrieb fragen (für den Betrieb: `HERD_PUBLIC_URL` und
`HERD_SECRET_KEY`, siehe „Betrieb“). Dann:

1. In der [Google Cloud Console](https://console.cloud.google.com/) ein Projekt
   wählen oder anlegen.
2. Unter „APIs & Dienste“ → „Bibliothek“ die **Google Calendar API** aktivieren.
3. Unter „Google Auth Platform“ (früher „OAuth-Zustimmungsbildschirm“) einrichten:
   - Zielgruppe **„Intern“**, wenn alle Personen im eigenen Google Workspace sind;
     sonst „Extern“.
   - Bei „Extern“ steht die App zunächst auf **„Testen“**: Dann können nur
     eingetragene Testnutzer zustimmen, und Google beendet ihren Zugriff nach
     **sieben Tagen** (das Konto hier wird dann „Muss neu verbunden werden“). Für den
     dauerhaften Betrieb die App veröffentlichen („In Produktion“); Google prüft
     Apps mit Kalenderzugriff dabei unter Umständen.
   - Unter „Datenzugriff“ die Bereiche `…/auth/calendar.events` und
     `…/auth/calendar.calendarlist.readonly` eintragen (die App fragt genau diese).
4. Unter „Clients“ (früher „Anmeldedaten“) **„Client erstellen“** → Anwendungstyp
   **„Webanwendung“**, Name nach Wahl.
5. Hier unter „Google-Apps“ **„Google-App anlegen …“**: einen Namen (so sehen
   Personen die App, wenn es mehrere gibt), die **Client-ID** und den
   **Clientschlüssel** von Google eintragen, „Anlegen“. Der Schlüssel wird
   verschlüsselt gespeichert und nie wieder angezeigt.
6. Die App zeigt nun ihre **Weiterleitungs-URI**. Mit **„Weiterleitungs-URI
   kopieren“** kopieren und bei Google am Client unter **„Autorisierte
   Weiterleitungs-URIs“** einfügen, speichern. Erst dann klappt die Zustimmung.

**„Ändern …“** an einer App ändert Namen, Client-ID und den Clientschlüssel an Ort
und Stelle, etwa einen falsch eingetragenen oder bei Google erneuerten Schlüssel: Ein
leeres Feld „Neuer Clientschlüssel“ behält den gespeicherten, der neue wird
verschlüsselt gespeichert und nie angezeigt. Die Konten, die über die App verbunden
sind, bleiben verbunden; wer wegen eines falschen Schlüssels nicht zustimmen konnte,
drückt danach am Konto „Bei Google zustimmen“. Hat jemand die App inzwischen
geändert, lädt die Liste neu und bietet „Aktuelle Fassung laden“.

Eine App lässt sich nur entfernen, solange kein Konto sie nutzt. Sonst sagt der
Kalender, wie viele Konten sie nutzen, und dass sie sich erst entfernen lässt, wenn
deren Personen sie getrennt haben. Auch ein Konto, das noch auf die Zustimmung wartet,
zählt.

**Hinweis zur Prüfung:** Der Abgleich mit Google ist bisher nur gegen einen
nachgebildeten Google-Dienst geprüft, noch nicht gegen echtes Google.

Für Entwickler: Die Seite ist `/admin/calendar` (Recht `calendar.manage`); eine App
ändert `PATCH /api/admin/calendar/oauth-clients/<id>` mit der gelesenen `version`
(der Schlüssel kommt nie zurück), eine abgelehnte Entfernung ist 409
`oauth_client.in_use` mit der Anzahl in `details.accounts`, ein fehlender Schlüssel
`secrets.key_missing` bzw. `calendar_sync.secret_key_missing` (M10b-C-4).

### Die Übersicht der verbundenen Konten

Auf derselben Seite steht „Verbundene Konten“. Je Konto nennt sie die Person, den
Dienst, den Zustand mit Grund, Fehlschläge in Folge, den nächsten Abgleich und wie
viele Verknüpfungen und Konflikte es hat. Adressen, Anmeldedaten, Kalendernamen und
Termine stehen dort nie.

Wofür sie gut ist: Meldet eine Person, dass ihr Abgleich nicht läuft, zeigt die
Übersicht Zustand und Grund. Ein einzelnes Konto mit „Muss neu verbunden werden“
bringt die Person selbst in Ordnung. Scheitern viele Konten zugleich, liegt es meist
am Weg der Installation nach außen; dann den Betrieb fragen.

### Was Admins sehen

- **Listen sind für alle gleich.** Auch ein Admin sieht in seinen Kalenderlisten, in
  der Suche und unter „Meine Termine“ nur die Bereiche, in denen er Mitglied ist, und
  seine eigenen Termine.
- **Fremde Bereiche nur gezielt.** Ein Admin kann einen fremden Team-Bereich oder den
  persönlichen Bereich einer Person öffnen und sieht dann dessen Kalender und
  Termine. Das steht im Audit, einmal je Admin, Bereich und Tag.
- **Private Termine.** Nur auf diesem gezielten Weg sieht ein Admin den Inhalt eines
  privaten Termins. Auch das steht im Audit, einmal je Admin, Termin und Tag.
- **Schreiben kraft Admin-Recht** steht ebenfalls im Audit: wenn ein Admin einen
  Termin ändert oder löscht, den er ohne sein Admin-Recht nicht ändern dürfte.
- **Auch ein abgelehnter Versuch bleibt im Audit.** Der Blick in den Bereich hat
  stattgefunden.
- **Verknüpfte Kalender einer Person** kann ein Admin so lesen, aber nicht
  beschreiben: Jeder Termin dort ginge in ihrem Namen an ihren Kalenderdienst.
- **Ganz der Person gehören** ihre verbundenen Konten, Verknüpfungen, Konflikte,
  Feeds und die Vorschläge von Agenten an sie. Ein Admin kann sie nicht öffnen.
- **Feeds eines Admins** zeigen nur, was seine Listen zeigen.
- **Hinweis für Personen:** Vor dem Verbinden eines Kalenders sagt der Kalender jeder
  Person, dass abgeglichene Termine in ihrem persönlichen Bereich liegen und ein
  Admin diesen öffnen kann.

### Was im Audit steht

Das Audit hält fest, wer was getan hat. Es nennt nie Titel, Texte, Adressen oder
Passwörter, nur wer, wann, was und an welchem Kalender oder Termin.

- der gezielte Blick eines Admins in einen fremden Bereich;
- der Blick eines Admins in einen privaten Termin;
- das Ändern oder Löschen eines Termins kraft Admin-Recht (mit den Namen der
  geänderten Felder, nie ihren Werten);
- jede Änderung der beiden Schalter, und wie viele Feeds oder Konten sie beendet
  bzw. angehalten hat;
- das Einlesen einer Datei (mit den Zahlen des Ergebnisses);
- das Abonnieren, Ändern und Beenden eines Abos (nie mit seiner Adresse);
- das Anlegen und Widerrufen eines Feeds, und wenn Feeds von selbst enden (mit dem
  Grund);
- das Verbinden und Trennen eines Kontos, das Verknüpfen und Lösen eines Kalenders,
  ein neuer Modus, ein neues Ziel für Einladungen, das Anhalten und Fortsetzen.

Die Namen der Einträge stehen im Nachschlageteil unter
[Was Admins sehen und was im Audit steht](#was-admins-sehen-und-was-im-audit-steht).

### Agenten und der Kalender

- **Werkzeuge:** Agenten haben Werkzeuge zum Lesen von Kalendern, zum Finden freier
  Zeit, zum Vorschlagen und (ab Stufe 3) zum Schreiben von Terminen. Jeder Agent hat
  sie nach seiner Stufe. Wer sie einem Agenten nicht geben will, sperrt sie bei dem
  Agenten unter „Werkzeuge“.
- **Adressen von außerhalb einladen** dürfen nur Agenten der Stufe 4, und jede solche
  Einladung wartet auf die Zustimmung der fragenden Person.
- **Schutz der eigenen Termine:** Die eigenen Termine einer Person liest ein Agent
  nur in ihrer Direktnachricht allein mit ihm.
- **Auf Änderungen reagieren:** Eine Aufgabe „Bei Änderungen“ kann einen Agenten starten,
  wenn ein Termin im Kalender eines Bereichs neu ist oder sich ändert. Private Termine und
  Löschungen lösen nichts aus ([`AGENTEN.md`](AGENTEN.md)).
- **KI-Richtlinie:** Die KI-Richtlinie eines Bereichs gilt auch für seine Kalender.
- **Zugangstoken:** Programme von außen, die mit einem Zugangstoken arbeiten, können
  Kalender lesen, aber nichts schreiben. Private Termine sehen sie nur als belegt,
  verknüpfte Kalender gar nicht.

Mehr dazu: [`AGENTEN.md`](AGENTEN.md#kalender-lesen-seit-m10) und
[`MCP.md`](MCP.md#kalender-nur-lesend).

### Wann die Verwaltung den Betrieb braucht

- Abos, verbundene Kalender oder Feeds „nur belegte Zeiten“ melden, dass der
  Installation ein Schlüssel fehlt.
- Viele Abos oder viele Konten scheitern zugleich.
- Ein Kalenderdienst im eigenen Netz lässt sich nicht verbinden (der Betrieb muss ihn
  freigeben).
- Große Dateien lassen sich nicht einlesen (die Grenze stellt der Betrieb ein).
- Erinnerungen kommen spät.

## Betrieb

Dieser Teil ist für den Betrieb: wer die Installation einrichtet und überwacht. Für
Personen und die Verwaltung in der App stehen die beiden Teile oben. Die genauen Regeln
hinter jedem Abschnitt stehen im Nachschlageteil danach.

### Einstellungen

Alle Einstellungen des Kalenders haben einen Standard; keine ist Pflicht (Plan M10,
Entscheidung 22). Der Kalender läuft also auch ganz ohne sie, etwa im Docker-Server-Stack
([`DOCKER-SERVER.md`](DOCKER-SERVER.md#kalender)).

| Variable | Standard | Wer liest sie | Bedeutung | Chart |
|---|---|---|---|---|
| `HERD_CALENDAR_IMPORT_MAX_BYTES` | 5 MiB (5.242.880) | API, Worker | größte `.ics`-Datei eines Imports (darüber 413 `calendar.import_too_large`) und größte Antwort eines Abos, entpackt gezählt (1 KiB bis 100 MiB) | `calendar.importMaxBytes` |
| `HERD_CALENDAR_PARSE_CPU_SECONDS` | 20 | API, Worker | CPU-Sekunden, die der Kindprozess zum Lesen einer Datei (Import, Abo, eine Seite CalDAV) haben darf (1 bis 300; darüber 422 `calendar.import_too_costly`) | `calendar.parseCpuSeconds` |
| `HERD_CALENDAR_ALLOWED_HOSTS` | leer | API, Worker | private Hosts (Namen oder Netze in CIDR-Form, kommagetrennt), die ein Abo oder ein CalDAV-Konto nennen darf; ein CalDAV-Server darunter auch über `http://` | `calendar.allowedHosts` |
| `HERD_CALENDAR_SUBSCRIPTION_MINUTES` | 60 | Worker | Minuten zwischen zwei Abrufen eines Abos (15 bis 1.440) | `calendar.subscriptionMinutes` |
| `HERD_CALENDAR_SYNC_MINUTES` | 5 | Worker | Minuten zwischen zwei Abgleichen eines verbundenen Kontos (1 bis 1.440); eine Änderung hier geht sofort hinaus | `calendar.syncMinutes` |

Dazu nutzt der Kalender, was es schon gibt: `HERD_SECRET_KEY` (Abo-Adressen,
Passwörter und Tokens der Zugänge, Kennungen in Exporten und Feeds, die Prüfsumme
der Kontokennung; ohne ihn kein Abo, kein verbundenes Konto, kein Feed „nur
belegt“), `HERD_PUBLIC_URL` (die Weiterleitungs-URI der Google-App und der Verweis in
Spiegelkopien) und `HERD_AI_EGRESS_PROXY` (der Weg nach außen für Abos, Google und
CalDAV, außer zu einem Host aus `HERD_CALENDAR_ALLOWED_HOSTS`). In Compose stehen die
fünf Variablen in `deploy/compose/compose.yml` und `compose.nodes.yml` (API-Knoten
ohne die zwei Minuten-Werte, die nur der Worker liest). Im Chart prüft
`deploy/helm/scripts/chart-rules-admin.sh`, dass sie an API und Worker (die zwei
Minuten-Werte nur an den Worker) und nie an Collab gehen; mit
`networkPolicy.enabled` erreicht der Worker Abo-Adressen, Google und CalDAV-Server
erst, wenn `networkPolicy.aiEgress` sie (oder den Proxy) freigibt.

### Die Schleifen im Worker

Der Kalender bringt keinen eigenen Prozess mit; seine Arbeit im Hintergrund macht der
Worker (`HERD_ROLE=worker` oder `all`), in drei Teilen. Laufen mehrere Worker, teilen
sie sich die Arbeit, ohne dass etwas doppelt geschieht.

| Teil | Was er tut | Wie oft, wie viel zugleich | Wenn er nicht nachkommt |
|---|---|---|---|
| **Erinnerungen** | verschickt fällige Erinnerungen an Termine in die Aktivität der Personen | sieht alle 5 Sekunden nach, bis zu 50 je Durchgang, ohne Pause weiter, solange es mehr gibt | `HerdCalendarRemindersLate` meldet es; mehr Worker teilen sich die Erinnerungen |
| **Abos** | holt die `.ics`-Adressen der Abos ab und schreibt ihre Termine | sieht alle 15 Sekunden nach, holt bis zu 2 Abos zugleich; jedes Abo alle 60 Minuten (`HERD_CALENDAR_SUBSCRIPTION_MINUTES`) | Abos werden später aktuell; scheitern viele, meldet es `HerdCalendarSubscriptionsFailing` |
| **Verbundene Kalender** | gleicht die Konten der Personen bei Google und auf CalDAV-Servern in beide Richtungen ab | sieht alle 15 Sekunden nach, gleicht bis zu 4 Konten zugleich ab; jedes Konto alle 5 Minuten (`HERD_CALENDAR_SYNC_MINUTES`) | `HerdCalendarSyncLag` meldet es; mehr Worker oder ein größerer Abstand helfen |

- **Ein Worker fällt aus:** Was er gerade abholte oder abglich, nimmt ein anderer
  nach spätestens 10 Minuten wieder auf; halb Geschriebenes gilt nicht. Eine
  Erinnerung geht nie verloren und nie doppelt hinaus.
- **Wartungsmodus:** Alle drei Teile halten an und setzen danach von selbst fort;
  die Alarme für Verspätungen schweigen solange.
- **Datenbankverbindungen:** Die Rechnung in [`BETRIEB.md`](BETRIEB.md#betriebshinweise) („Autoskalierung und
  Datenbankverbindungen“: höchstens 16 je Pod) gilt unverändert; `max_connections`
  muss für den Kalender nicht steigen. Er nimmt seine Verbindungen aus demselben Pool
  des Workers (5, unter Last bis 15): in der Spitze bis zu 3 für Abos und 5 für den
  Abgleich, keine, solange er auf einen Server draußen wartet. Ist der Pool voll,
  wartet der Worker, statt mehr zu öffnen.
- **Schreiben nacheinander:** Ein Import, ein Abo und eine gelesene Seite eines
  verbundenen Kalenders schreiben in einem Prozess nie gleichzeitig; was warten muss,
  kommt eine Minute später dran (ein Import antwortet dann 429
  `calendar.import_busy`). Dateien von außen liest ein eigener kleiner Prozess mit
  Grenzen für Rechenzeit und Speicher (1 GiB), höchstens zwei zugleich.

Für Entwickler: `worker/calendar_due.py` (in der Fälligkeits-Schleife `due.py`),
`worker/calendar_fetch.py` (`FETCH_AT_ONCE`), `worker/calendar_sync.py`
(`SYNC_AT_ONCE`, je Anbieteraufruf höchstens 60 s, je Kalender und Runde höchstens 50
Seiten); Abos und Konten werden mit `FOR UPDATE SKIP LOCKED` und einer Sperrfrist von
10 Minuten genommen, Schreiben hinter `import_gate.writing`; keiner der Teile zählt
zur Bereitschaft (`/ready`).

### Metriken

Nur Ausgänge, Arten, Codes, Zustände und Anbieter stehen in Labels, nie ein Titel, eine
Adresse oder eine ID (`tests/test_calendar_metrics.py`). Die Zähler des Workers und
alle Gauges exportieren nur Prozesse mit Worker; die Gauges liest jeder Worker alle
10 s aus der Datenbank (alle Worker melden denselben Wert, also das Maximum nehmen).

| Metrik | Art | Wo gezählt | Bedeutung |
|---|---|---|---|
| `herd_calendar_window_too_dense_total` | Zähler (API; Läufe: Worker) | Fenster, Werkzeuge | Fenster, die mit 422 `calendar.window_too_dense` abgelehnt wurden |
| `herd_calendar_freebusy_limited_total` | Zähler (API; Läufe: Worker) | Verfügbarkeit, freie Zeiten | Anfragen über der Grenze (429 `calendar.freebusy_limited`) |
| `herd_calendar_import_skipped_total{code}` | Zähler (API) | Import, nach dem Commit | ausgelassene oder gekürzte Termine eines Imports je Code (`ical.*`, wie die Antwort des Imports sie nennt; ein unbekannter Code zählt als `other`) |
| `herd_calendar_feed_requests_total{outcome}` | Zähler (API) | Abruf eines Feeds | `served`, `denied` (401: jede Ablehnung; auch die erste Anfrage vieler Kalenderprogramme, die ihr Passwort erst nach der Rückfrage schicken, also allein kein Zeichen für Raten), `limited` (429), `unavailable` (503: Feed „nur belegt“ ohne `HERD_SECRET_KEY`) |
| `herd_calendar_reminders_total{outcome}` | Zähler (Worker) | Fälligkeits-Schleife | `sent`, `past`, `gone`, `set_aside` |
| `herd_calendar_reminder_lag_seconds` | Gauge (Worker) | Datenbank | wie lange die am längsten wartende Erinnerung schon fällig ist (0 ohne, 0 im Wartungsmodus) |
| `herd_calendar_subscription_fetches_total{outcome}` | Zähler (Worker) | Abo-Schleife | `fetched`, `not_modified`, `unchanged`, `failed`, `paused`, `busy` |
| `herd_calendar_sync_rounds_total{provider,outcome}` | Zähler (Worker) | Abgleich-Schleife | Runden je Anbieter (`google`, `caldav`) und Ausgang: `synced`, `failed`, `failing`, `needs_reconnect`, `throttled`, `busy`, `lost` |
| `herd_calendar_sync_events_total{kind}` | Zähler (Worker) | Abgleich-Schleife | was die Runden mit Terminen taten: Entscheidungen beim Lesen (`pull`, `push`, `delete_local`, `delete_remote`, `conflict_remote_wins`, `nothing`) und Senden (`out_…`), geschrieben (`pulled`, `pushed`), `conflict_kept` (eine unterlegene Fassung aufbewahrt), übergangene Einträge je Grund, bei CalDAV `href_on_another_host` und `href_outside` (Einträge auf fremden Hosts oder außerhalb des Kalenders, nie abgefragt) |
| `herd_calendar_sync_lag_seconds` | Gauge (Worker) | Datenbank | wie lange das am längsten wartende Konto schon fällig ist, ohne dass ein Worker es nimmt (0 ohne, 0 im Wartungsmodus). Ein Konto in einer laufenden Runde wartet nicht; eines, dessen Runde jedes Mal abbricht, erscheint hier also nicht (es zeigt sich in den Runden und im Log) |
| `herd_calendar_accounts{provider,state}` | Gauge (Worker) | Datenbank | verbundene Konten je Anbieter und Zustand: `active`, `needs_reconnect`, `failing`, `paused` |
| `herd_calendar_links_too_large` | Gauge (Worker) | Datenbank | verknüpfte Kalender, die zu groß sind und nicht mehr gelesen werden |

### Alarme

In der PrometheusRule des Charts (`files/prometheus-rules.yaml`, mit promtool-Tests in
`tests/rules-test.yaml`), je als Warnung. Wo man nachsieht: die Übersicht der
Verwaltung (**Verwaltung → Kalender-Einstellungen → Verbundene Konten**: Zustand und
Grund je Konto), am Abo **„Abo verwalten …“** (Host und Grund), und die Logs des
Workers. `networkPolicy.aiEgress` ist im Chart die Liste der Ziele, die Worker und API
nach außen erreichen dürfen, wenn `networkPolicy.enabled` an ist; Google, die
CalDAV-Server und die Abo-Adressen (oder der Proxy davor) müssen darin stehen.

- **`HerdCalendarSyncFailing`** (je Anbieter): Der Abgleich scheitert für viele, auf
  zwei Wegen gemessen: Mehr als die Hälfte der Runden eines Anbieters in 30 Minuten
  ist gescheitert (mindestens 5), oder mindestens die Hälfte seiner Konten, die
  abgeglichen werden, steht auf „Der Abgleich scheitert“ (mindestens 3) und das seit
  15 Minuten; je 15 Minuten lang. Der zweite Weg hält den Alarm, solange der Ausfall
  dauert: Ein scheiterndes Konto versucht es nur noch stündlich, sodass in einer
  kleinen Installation bald zu wenige Runden scheitern, um den ersten Weg zu halten.
  Das kaputte Konto einer einzelnen Person löst ihn nicht aus; sie erfährt es in
  ihrer Aktivität. Abhilfe: Jede gescheiterte Runde steht im Log als
  `calendar.sync_round_failed` mit der Konto-ID und dem Code. `calendar_sync.timeout`,
  `unreachable`, `blocked`, `tls`: der Weg nach außen (Proxy,
  `networkPolicy.aiEgress`, `calendar.allowedHosts` für einen Server im eigenen
  Netz); `calendar_sync.secret_key_missing`: `HERD_SECRET_KEY` fehlt;
  `calendar_sync.http_<Status>`: der Anbieter. Ein unerwarteter Fehler steht zusätzlich
  als `calendar.sync_failed` mit der Fehlerart im Log.
- **`HerdCalendarSyncLag`**: Ein Konto wartet seit mehr als 15 Minuten auf seinen
  Abgleich, 15 Minuten lang. Die Worker kommen nicht nach (4 Konten zugleich je
  Worker) oder ihr Zugriff auf die Datenbank scheitert (`calendar.sync_pass_failed`
  im Log). Abhilfe: mehr Worker-Repliken, oder `HERD_CALENDAR_SYNC_MINUTES` größer.
  Im Wartungsmodus schweigt er.
- **`HerdCalendarRemindersLate`**: Eine Erinnerung wartet seit mehr als 5 Minuten, 5
  Minuten lang. Die Fälligkeits-Schleife hängt oder kommt nicht nach
  (`automations.pass_failed`, `calendar.reminder_failed` im Log; oft zugleich
  `HerdAutomationsLagging`). Läuft ein Worker? Mehr Worker teilen sich die
  Erinnerungen. Im Wartungsmodus schweigt er.
- **`HerdCalendarSubscriptionsFailing`**: Mehr als die Hälfte der Abrufe von Abos in
  einer Stunde ist gescheitert (mindestens 10), 15 Minuten lang. Ein Abo hält sich nach
  fünf Fehlschlägen in Folge selbst an und sagt es seinen Moderatoren; mindestens 10
  heißt, dass mehrere Quellen zugleich scheitern, meist am Weg nach außen. Er meldet
  den Beginn: Sind die Quellen angehalten, wird nichts mehr von ihnen geholt und der
  Alarm endet von selbst, doch sie bleiben angehalten, bis ein Moderator jedes Abo
  unter „Abo verwalten …“ fortsetzt. Jeder gescheiterte Abruf steht im Log als
  `calendar.fetch_round_failed` mit der Abo-ID und dem Code (`subscription.timeout`,
  `unreachable`, `blocked`, `tls`, `subscription.http_<Status>`; ein unerwarteter
  Fehler zusätzlich als `calendar.fetch_failed`).

Ohne Worker fehlen die Gauges ganz; dann meldet sich `HerdWorkerAbsent`. Einzelne
Konten und Abos melden sich außerdem ihren Personen bzw. Moderatoren in der Aktivität.

### Was es (noch) nicht gibt

Nach Entscheidung 23 des Plans gehört nicht zu M10, jeweils mit Grund:

- **Eine unterlegene Fassung zurückschreiben** („Meine Fassung wiederherstellen“): Sie
  bleibt 30 Tage unter „Konflikte“ lesbar; nachtragen geht von Hand.
- **CalDAV-Server ohne `sync-collection`** (RFC 6578): Nextcloud, Radicale, iCloud,
  Fastmail und mailbox.org können es; einen anderen Server bindet man als Abo über
  seine `.ics`-Adresse ein (nur lesend).
- **Einladungen über CalDAV verschicken** (RFC 6638): Einladungen an Adressen
  verschickt nur ein verbundener Google-Kalender; sonst gibt man die `.ics` des Termins
  weiter.
- **Termine mit der Maus verschieben** und ein Editor für einzelne zusätzliche Daten
  einer Serie (`RDATE`): Verschieben geht im Dialog, auch mit der Tastatur.
- **Über `/mcp`:** freie Zeiten suchen und Termine schreiben (nur lesen geht, siehe
  „Kalender über `/mcp`“).
- **Von Anfang an nicht:** Gespräche an einem Termin; Termine in der globalen Suche
  (im Kalender gibt es die Titelsuche); Räume und Ressourcen; Stellvertretung für
  persönliche Kalender (geteilt wird über Team-Kalender); Aufgaben (`VTODO`) und
  Journale; eigener Mailversand von Einladungen (auch M11 bringt ihn nicht: Postfächer
  versenden keine Einladungen zu Terminen); Push-Benachrichtigungen
  von Google (Änderungen von dort kommen nach höchstens `HERD_CALENDAR_SYNC_MINUTES`);
  geteilte Team-Verbindungen zu externen Kalendern (Team-Kalender abonnieren eine
  `.ics`); Microsoft 365 (über CalDAV nicht erreichbar); Läufe von Agenten, die ein
  Termin auslöst (dafür gibt es Aufgaben); ein einzelnes Vorkommen einer Serie
  absagen (eine Antwort gilt für die ganze Serie bzw. Ausnahme).
- **Google im Status „Testen“:** Solange die Google-App der Organisation nicht
  veröffentlicht ist, beendet Google jeden Zugang nach sieben Tagen; das Konto steht
  dann auf „Muss neu verbunden werden“ (siehe „Für die Verwaltung: eine Google-App
  einrichten“). Daran ändern M10 und M11 nichts; ob Google die App prüfen muss, ist mit
  echtem Google zu klären (M11, Frage J1).
  Die Probe gegen ein echtes Google-Konto steht noch aus (Frage J6); geprüft ist der
  Weg gegen einen Stub, der Googles Antworten nachbildet.

## Nachschlagen: die Regeln im Einzelnen

Dieser Teil ist für Betrieb und Entwicklung. Er nennt Schnittstellen, Codes, Grenzen
und die Regeln genau (Serien, Sicht, Abgleich) und ist die Stelle, auf die andere
Dokumente verweisen. Wer den Kalender nur benutzt oder verwaltet, braucht ihn nicht.

Der Kalender entstand mit Meilenstein 10 (Plan
`docs/superpowers/plans/2026-11-18-m10-kalender.md`, Entscheidungen 2 und 3). Die
Abschnitte wuchsen mit den Aufgaben: Kalender, Standardkalender, Rechte, Termine
(anlegen, lesen, sehen, ändern; Tasks 3a bis 3c), Einladungen und Antworten (Task 4),
Verfügbarkeit, Terminsuche und die Zeitzone der Person (Task 5), Erinnerungen
(Task 6), Import und Export von iCalendar-Dateien (Task 7b), Feeds für andere
Kalenderprogramme (Task 8a), Abos von iCalendar-Adressen (Task 8b), Überlagerungen
(Task 9), die Kalenderseite (Task 10), der Termin-Dialog mit Serien-Editor und
Einladungen (Task 11), Erinnerungen, Verfügbarkeit und Überlagerungen in der
Oberfläche (Task 12a), das Verwalten von Kalendern, Import, Export, Feeds und Abos in
der Oberfläche (Task 12b), die Grundlage für Zugänge zu externen Kalendern (Task 13a),
der Abgleich verbundener Kalender mit Google und CalDAV (Tasks 13b bis 15), das Lesen
von Kalendern durch Agenten (Task 18), Vorschlagen und Schreiben von Terminen durch
Agenten (Task 19), Kalender über `/mcp` (Task 20), Spiegelkopien und Einladungen über
den Abgleich (Task 16). Die verbundenen Kalender in der Oberfläche (Task 17) stehen
Schritt für Schritt im Teil für Personen, das Einrichten einer Google-App im Teil für
die Verwaltung, der Betrieb (Task 21) im Teil „Betrieb“.

## Kalender und Bereiche

- **Jeder Kalender gehört zu einem Bereich**, und dessen Rechte sind seine Rechte:
  lesen ab der Rolle Leser, Termine schreiben ab Autor, Kalender anlegen, umbenennen,
  umfärben und archivieren ab Moderator. Gäste sehen Kalender nur in Bereichen, in denen
  sie Mitglied sind.
- **Höchstens 20 Kalender je Bereich**, archivierte nicht mitgezählt (darüber 409
  `calendar.limit`). Ein archivierter Kalender ist für alle weg (in keiner Liste, per ID
  404); zurückholen lässt er sich nicht. Darum leert das Archivieren ihn sofort: Seine
  Termine werden für alle gelöscht, mit ihren Einladungen, Antworten, Erinnerungen und
  Benachrichtigungen; wer eine Benachrichtigung zu einem davon hatte, bekommt nur ein
  Neuladen ihrer Aktivität, keine Absage (wie beim Lösen einer Verknüpfung mit
  „entfernen“). Gespiegelte Kopien bei Google oder CalDAV werden zurückgezogen. Nur die
  Zeile des Kalenders bleibt (Review M10c-C-2/C-3). Ein Termin, den jemand im selben
  Augenblick noch anlegte (oder ein Import, ein angenommener Vorschlag, ein Agent), kann
  danach noch im archivierten Kalender landen; den löscht die nächste Aufräumrunde des
  Workers auf demselben Weg (Re-Check RC-M10c-C-1).
- **Zeitzone je Kalender** (`time_zone`, IANA-Name, ohne Angabe `Europe/Berlin`): Sie
  gilt für neue Termine, die keine eigene Zone nennen; schon angelegte Termine behalten
  ihre. Ein unbekannter Name antwortet 422 `calendar.invalid_time_zone`.

## Standardkalender

- **„Mein Kalender“** im persönlichen Bereich jeder Person und **ein Kalender im
  allgemeinen Bereich** entstehen beim ersten Aufruf der Kalenderliste, je Bereich
  genau einmal.
- **Ohne gespeicherten Namen:** Die API liefert `name: null` mit `is_default: true`; die
  Oberfläche zeigt „Mein Kalender“ bzw. „Allgemein“ in der Sprache der Person (englisch
  „My calendar“, „General“). Wer ihn umbenennt, gibt ihm einen festen Namen.
- **Nicht archivierbar:** Archivieren eines Standardkalenders antwortet 409
  `calendar.default_kept`.
- **Er zählt zur Grenze von 20.** Hat ein offener Bereich schon 20 Kalender, wenn er
  zum allgemeinen Bereich wird, bekommt er keinen Standardkalender.
- **Der allgemeine Bereich wird an seinem Namen erkannt** (offener Bereich namens
  „Allgemein“, wie bei der Einrichtung): Jeder offene Bereich dieses Namens bekommt einen
  Standardkalender; ein umbenannter allgemeiner Bereich bekommt keinen neuen, behält
  aber den, den er schon hat.

## Termine

- **Anlegen** (`POST /api/calendars/<id>/events`) darf, wer im Bereich des Kalenders
  Autor ist. Wer anlegt, ist Organisatorin. Ein Termin mit Uhrzeit nennt Anfang und Ende
  als Zeitpunkte und seine Zone `time_zone` (sonst die des Kalenders); ein ganztägiger nennt ersten
  und letzten Tag und liegt „schwebend“ auf diesen Tagen. Ganztägige Termine sind im
  Standard „frei“, alle anderen „belegt“. Titel ≤ 300 Zeichen, Ort ≤ 500, Text ≤ 20.000
  (reiner Text, nie als HTML gezeigt). Zeitpunkte tragen immer ihren Versatz (ohne:
  422) und liegen in den Jahren 1900 bis 2399 (sonst 422 `event.time_out_of_range`).
  Ein Termin dauert höchstens 366 Tage (422 `event.too_long`).
- **Serien** nach RFC 5545: Regel ab `DAILY` (stündlich und feiner antwortet 422
  `event.rrule_unsupported`), dazu einzelne Zusatz- und Ausnahmetermine als Ortszeit der
  Zone. Entfaltet wird beim Lesen in der Ortszeit: 09:00 bleibt über die Zeitumstellung
  09:00; eine Uhrzeit, die es in der Herbstnacht zweimal gibt, ist bei einer Serie die
  erste. Ein einzelner Termin (und eine Ausnahme) bleibt dagegen auf dem Zeitpunkt, mit
  dem er angelegt wurde, auch auf dem zweiten 02:30, überall: Fenster, Verfügbarkeit,
  Erinnerungen, Export und Feeds (der Export schreibt ihn dann in UTC, `…Z`). Kein Vorkommen dauert über den Anfang des nächsten hinaus (422
  `event.series_overlaps`; gemessen an der Uhr der Zone, so bleibt eine tägliche
  24-Stunden-Schicht über die Zeitumstellung erlaubt). Geprüft werden die ersten 1.000
  Vorkommen (eine gezählte Serie ganz) und die Umgebung jedes späteren Zusatztermins.
  Fehler antworten 422 mit Code (`event.invalid_time`, `event.invalid_time_zone`,
  `event.time_out_of_range`, `event.too_long`, `event.series_overlaps`,
  `event.rrule_invalid`).
- **Eine UID je Kalender:** Zwei Termine mit derselben UID in einem Kalender gibt es
  nicht (409 `event.uid_taken`); ein gelöschter Termin blockiert seine UID nicht.
  Diese Antwort verrät einer Autorin, dass es die UID im Kalender gibt, auch die eines
  privaten Termins, dessen UID sie sonst nicht sieht. Für erzeugte UIDs ist das ohne
  Belang, importierte können erratbar sein; die Antwort nennt nichts weiter, und kein
  späterer Schreibweg (Ändern, Import) fügt ihr etwas hinzu.
- **Das Fenster** (`GET /api/calendar/events?from&to`) liefert jedes Vorkommen im
  Zeitraum, nach Anfang sortiert und seitenweise (höchstens 100 je Seite, höchstens
  2.000 Vorkommen je Abfrage, sonst 422 `calendar.window_too_dense`, gezählt in
  `herd_calendar_window_too_dense_total`). Dieselbe Antwort gibt es, wenn die gezählte
  Arbeit des Entfaltens 500.000 Schritte übersteigt (je geladener Termin 40, je
  Kandidat einer Regel 1; etwa 12.500 Serien): Serien, die im Zeitraum nicht vorkommen,
  kosten nur ihren Schritt. Die Grenzen `from` und `to` liegen in den Jahren 1900 bis
  2399 (422 `calendar.window_out_of_range`). `time_zone` nennt die Zone der
  Betrachterin: Dort beginnen die Tage ganztägiger Termine (Standard UTC; die
  Oberfläche schickt immer die Zone des Browsers, sonst zeigt sie den Nachbartag).
  Ein Cursor gilt nur mit der Zone, mit der er entstand (sonst 422
  `calendar.cursor_time_zone`). `calendar_ids` filtert, `q` sucht im Titel.
  Die Grenze gilt **je Abfrage, nicht je Zeitraum:** Eine Folgeseite entfaltet nur ab
  ihrem Cursor. Ein Zeitraum über der Grenze antwortet schon auf der ersten Seite 422,
  aber eine Seite mit einem späteren Cursor kann 200 antworten (ein Cursor ist ein
  beliebiger Zeitpunkt mit ID). Ein 200 auf einer Folgeseite heißt also nicht, dass
  der ganze Zeitraum passt; wer das wissen will, liest ihn von der ersten Seite an.
- **Ein Name für Zonen:** Die API heißt jede Zone `time_zone`: die des Kalenders, die
  eines Termins (seine Serie läuft in ihrer Ortszeit; die Spalte heißt wie in
  iCalendar `tzid`) und die der Betrachterin im Fenster.
- **Serien und Ausnahmen:** Ein einzeln geändertes Vorkommen (Ausnahme) steht im
  Fenster als eigener Termin und nennt seine Serie in `series_id` (der Einzelabruf
  dazu in `recurrence_id` das Vorkommen, an dessen Stelle es steht).
- **Ändern** (`PATCH /api/events/<id>`) und **Löschen** (`DELETE /api/events/<id>`)
  nennen die gelesene Version (`version` im Körper bzw. als Parameter; sonst 409
  `event.version_conflict` mit `current_version`). Sie verlangen Autorin im Bereich
  des Kalenders **und** volle Sicht: Wer einen privaten Termin nur als „Belegt“ sieht,
  bekommt auf jeden Schreibversuch 403 `event.private` (ohne Inhalt, ohne Version);
  ohne Autorenrecht 403 `auth.permission_denied`. Die Sichtbarkeit (`visibility`)
  ändern nur die Organisatorin und Admins (403 `event.visibility_organiser_only`). Die
  Organisatorin bleibt, wer den Termin angelegt hat. Eine Änderung wird geprüft wie ein
  neuer Termin (dieselben 422-Codes); nur gesendete Felder ändern sich, Zeiten gehen vom
  gespeicherten Stand aus (`all_day` wechselt die Art und braucht dann deren Grenzen).
- **Welche Vorkommen** (`scope`, mit `occurrence` = `recurrence_id` aus dem Fenster,
  also die Ortszeit des Vorkommens):
  - `scope=all` (Standard; für einzelne Termine und Ausnahmen der einzige) ändert die
    Serie selbst; ihre Zeiten sind die des ersten Vorkommens. Rückt der Anfang auf der
    Uhr der Zone (09:00 → 10:00, ein anderer Tag; dieselbe Uhrzeit in einer anderen
    Zone rückt nicht), rücken gelöschte Vorkommen, Zusatztermine und die Vorkommen der
    Ausnahmen mit: Gelöschtes bleibt gelöscht, Ausnahmen bleiben (zu ihrer eigenen
    Zeit). Nennt die Änderung keine eigene Regel, rückt die Regel mit, auch beim
    Wechsel zwischen ganztägig und mit Uhrzeit:
    - Tägliche und wöchentliche Regeln verschieben jedes Vorkommen um denselben
      Abstand: Wochentage rücken um die Tage, um die der Anfang rückt (`WKST` mit,
      wo eine Regel mit `INTERVAL` sonst die Wochen wechselte).
    - Monatstag, Monat und n-ter Wochentag des alten Anfangs werden vom neuen Anfang
      neu gelesen (ein neues Muster, keine Verschiebung): Liegt der neue Anfang in
      den letzten sieben Tagen seines Monats, bleibt eine vom Monatsende gezählte
      Form (`-1FR`, `BYMONTHDAY=-3`) so, vom neuen Anfang aus gezählt; sonst gilt die
      positive Form (der wievielte Wochentag, der Monatstag). Ein fünfter Wochentag
      wird als letzter geschrieben (`-1TU`), damit die Regel jeden Monat trifft; ein
      Monatstag über dem 28. lässt Monate aus. Andere Monatstage rücken um die Tage.
      Eine Serie mit `UNTIL` kann so ein Vorkommen gewinnen oder verlieren; eine
      gezählte behält ihre Summe (`COUNT` bleibt immer).
    - `UNTIL` rückt um dieselbe Verschiebung auf der Uhr (fällt es in die Lücke der
      Zeitumstellung und liegt der neue Anfang des Tages danach, endet es vor der
      Lücke); beim Wechsel der Art wird es umgeschrieben: zu ganztägig der letzte
      Tag, an dem ein Vorkommen beginnt, als Datum, zu mit Uhrzeit das Ende dieses
      Tages in der Zone.
    - Eine Regel, deren Tage so nicht rücken können (`BYSETPOS`, mehrere Monatstage
      über das Monatsende), behält ihre Tage, nur `UNTIL` rückt.

    Was danach kein Vorkommen der neuen Serie mehr trifft (etwa nach einer neuen
    Regel), entfällt; die Antwort nennt es (`dropped_overrides`, `dropped_exdates`), und
    `dry_run=true` rechnet nur, ohne zu schreiben. Selbst gesendete Listen
    `rdates`/`exdates` gelten, wie sie sind; ein gesendetes `exdates`-Datum eines
    einzeln geänderten Vorkommens löscht auch dessen Ausnahme (sie zählt in
    `dropped_overrides`). Der Inhalt erreicht die Ausnahmen: Jedes Feld (Titel, Ort,
    Text, Status, Sichtbarkeit, `busy`), das eine Ausnahme noch mit dem alten Wert der
    Serie hält, bekommt den neuen; was eine Ausnahme selbst geändert hat, bleibt.
    `visibility=private` und `status=cancelled` erreichen jede Ausnahme; umgekehrt
    bleibt eine private Ausnahme privat, wenn die Serie wieder öffentlich wird, und eine
    abgesagte abgesagt, wenn die Serie wieder stattfindet (öffnen muss man sie einzeln;
    der Dialog „Serientermin ändern“ sagt es bei „Dieser und alle folgenden“ und „Alle
    Termine der Serie“).
  - `scope=this` legt eine Ausnahme an: eine eigene Zeile mit UID, Inhalt und
    Organisatorin der Serie, zur Zeit des Vorkommens, wenn die Änderung keine andere
    nennt; sie ist keine Serie (`rrule`, `rdates`, `exdates` antworten 422
    `event.scope_invalid`), und ein schon einzeln geändertes Vorkommen 409
    `event.occurrence_overridden` (auch mit `dry_run=true`). Eine neue Ausnahme ändert
    die Version der Serie nicht; wer die Serie vorher gelesen hat, schreibt mit ihrer
    Version weiter. Löschen mit `scope=this` (mit der Version der Serie) macht das
    Vorkommen zu einem gelöschten (höchstens 500, sonst 422 `event.too_many_dates`);
    eine Ausnahme zu löschen löscht ihr Vorkommen ebenso.
  - `scope=following` teilt die Serie. Die neue beginnt am ersten Vorkommen ab dem
    genannten, das die Regel selbst nennt und dessen Ortszeit es gibt (der
    **Ansatzpunkt**: kein bloßer Zusatztermin, keine Uhrzeit in der Lücke der
    Zeitumstellung), mit eigener UID, Inhalt und Organisatorin der alten und ihrer
    Regel ausgeschrieben (Wochentag, Monatstag und Monat, die eine Regel sonst vom
    Anfang nimmt: `FREQ=WEEKLY` wird `FREQ=WEEKLY;BYDAY=MO`), damit sich das Muster
    nicht ändert. Die alte endet eine Sekunde vor dem Ansatzpunkt (ganztägig: am Tag
    davor; `UNTIL` statt `COUNT`). Eine gezählte Serie behält ihre Summe (die neue
    zählt den Rest, gelöschte Vorkommen mitgezählt); spätere Ausnahmen, gelöschte
    Vorkommen und Zusatztermine wandern zur neuen. Vorkommen zwischen dem genannten und
    dem Ansatzpunkt (ein Zusatztermin, ein Vorkommen in der Lücke, etwa 02:30 am Tag
    der Umstellung) bleiben bei der alten Serie und bekommen die Änderung als
    Ausnahme, unter der Ortszeit, die die Regel ihnen gibt; die übrigen behalten ihre
    Uhrzeit. Die Zeiten der Änderung sind die des genannten Vorkommens; dieselbe
    Verschiebung auf der Uhr gilt am Ansatzpunkt und für jedes solche Vorkommen. Der
    Inhalt erreicht die mitgenommenen Ausnahmen wie bei `scope=all`; ohne eigene Regel
    rückt die ausgeschriebene Regel der neuen Serie mit ihrem Anfang wie dort (an einen
    anderen Tag verschoben wiederholt sie sich an diesem, und eine gezählte behält den
    Rest, die Summe bleibt). Nennt die Änderung eine eigene Regel, beginnt die neue
    Serie am genannten Vorkommen und zählt diese Regel ganz. Am
    ersten noch nicht gelöschten Vorkommen ist das `scope=all` (die Zeiten der Änderung
    gelten dann verschoben für den Anfang der Serie). Löschen mit `scope=following`
    beendet die Serie dort, am ersten noch nicht gelöschten Vorkommen löscht es sie.
  - **Ausnahmen, die man nicht voll sieht:** Jede Änderung einer Serie, die eine
    Ausnahme schreiben würde (löschen, entfallen lassen, verschieben, zur neuen Serie
    mitnehmen, ihren Inhalt ändern), braucht auch für diese Ausnahme volle Sicht. Sieht
    die Schreibende eine davon nur als „Belegt“ (eine private Ausnahme einer anderen),
    antwortet die ganze Änderung 403 `event.private`, ohne zu sagen, welche, auch mit
    `dry_run=true`, und nichts wird geschrieben. Inhalt (Titel, Ort, Text, `busy`,
    vorläufig/bestätigt) erreicht eine solche Ausnahme nie: Sie behält ihren eigenen,
    und die Antwort hängt nie davon ab, was sie hält. Zeiten, Regel, „privat“ und
    „abgesagt“ erreichen sie wie jede andere (die sieht man auch als „Belegt“).
  - Bleibt einer Serie kein Vorkommen (alle einzeln gelöscht, oder gesendete
    `exdates` treffen alle), wird sie samt Ausnahmen zum Grabstein.
  - Ein fehlendes Vorkommen ist 422 `event.occurrence_required`, eines, das es nicht
    (mehr) gibt, 422 `event.occurrence_unknown`; `this`/`following` für einen
    einzelnen Termin oder eine Ausnahme 422 `event.scope_invalid`.
- **Gelöschte Termine** bleiben 30 Tage als Grabstein (unsichtbar, ohne UID-Sperre;
  eine Serie nimmt ihre Ausnahmen mit), dann entfernt sie die Fälligkeits-Schleife.
- **Wer was sieht:** Wer den Bereich des Kalenders lesen darf, sieht seine Termine; die
  Organisatorin und jede Eingeladene sehen den Termin auch ohne den Bereich (nur diesen
  Termin, nie den Kalender, seine anderen Termine oder den Bereich), und zwar ganz, auch
  einen privaten. Einen **privaten** Termin sehen andere Leser nur als Zeit und „Belegt“
  (`redacted: true`, ohne Titel, Ort, Text, UID und Organisatorin), in der Liste, im
  Einzelabruf und in der Suche (die Suche findet ihn nicht über seinen Titel). Einen
  Termin, den man nicht sehen darf, gibt es nicht: 404 `event.not_found` wie für eine
  unbekannte ID.
- **Live:** Jede Änderung meldet `calendar.changed` mit den IDs von Bereich und Kalender
  an die Mitglieder des Bereichs, nie an Admins außerhalb, nie mit Inhalt. Die Outbox
  trägt `calendar_event.created`, `.updated` (mit den Namen der geänderten Spalten,
  etwa `tzid`) und `.deleted`, nur mit IDs; schreibt eine Änderung der Serie auch
  Ausnahmen (verschoben, mitgenommen, geändert, gelöscht), nennt ihr Ereignis deren IDs
  in `overrides`. Eine neue Ausnahme meldet sich mit ihrem eigenen `.created`.

## Einladungen und Antworten

- **Eingeladene** (`PUT /api/events/<id>/attendees`, die ganze Liste mit der gelesenen
  `version`; 409 `event.version_conflict`) setzt, wer den Termin ändern darf (Autorin im
  Bereich und volle Sicht, wie beim Ändern). Eingeladen werden Personen und Agenten des
  Systems (`type` `user`/`agent` mit `id`) und Adressen (`type` `email` mit
  `email` und optional `name`), jede `required` oder `optional`, höchstens 100
  Einträge (422 `validation_failed`; `event.too_many_attendees`, wenn ein Neuer der
  Serie eine Ausnahme über 100 brächte), niemand doppelt (422 `event.attendee_duplicate`,
  Adressen ohne Rücksicht auf Groß- und Kleinschreibung). Wer `directory.read` hat (alle
  außer Gästen), lädt jede aktive Person der Organisation ein; ein Gast nur, wer den
  Bereich des Kalenders liest. Agenten nur mit `ai.use`, keine Entwürfe, ein
  persönlicher Agent nur von seiner Besitzerin (ein Gast: nur Agenten des Bereichs).
  Wen man nicht einladen kann, antwortet 422 `event.attendee_unknown`. Die Liste zu
  setzen erhöht die Version des Termins, bei einer Serie auch die jeder Ausnahme, deren
  Liste sich dadurch ändert.
- **Lesen** (`GET /api/events/<id>/attendees`, seitenweise) darf, wer den Termin ganz
  sieht (bei „Belegt“ 403 `event.private`). Personen und Agenten erscheinen mit
  `principal_id` und Namen, nie mit ihrer Adresse; Adressen mit `email` und dem
  angegebenen Namen. `delivery` sagt, wie die Einladung ankommt: `internal` (in der
  Aktivität), `provider` (eine Adresse eines Termins in einem Google-Kalender, den
  seine Person in beide Richtungen abgleicht, solange ihr Konto aktiv ist und Google
  den Termin hält: Google schickt ihr die Einladung, siehe „Spiegelkopien und
  Einladungen über den Abgleich“), `not_sent` (jede andere Adresse:
  nichts wird verschickt; die `.ics`-Datei des Termins gibt man selbst weiter).
- **Antworten** (`POST /api/events/<id>/response` mit `accepted`, `tentative` oder
  `declined` und der gelesenen `version`) darf nur, wer eingeladen ist (403
  `event.not_invited`, auch für die Organisatorin, die nicht eingeladen ist). Hat sich
  der Termin seit dem Lesen geändert, 409; die Antwort selbst ändert die Version nicht.
  Ein Agent gilt sofort als zugesagt; eine Einladung startet keinen Lauf. Wird ein
  eingeladener Agent gelöscht, verschwinden seine Einladungen mit ihm (wie seine
  Mitgliedschaften).
- **Serien:** Die Eingeladenen und ihre Antworten gelten für die ganze Serie. Eine
  Ausnahme (ein einzeln geändertes Vorkommen) und der abgeteilte Teil einer Serie
  (`scope=following`) übernehmen sie; danach hat die Ausnahme ihre eigene Liste. Wer
  nur zu einer Ausnahme eingeladen ist, sieht nur dieses Vorkommen; wer daraus
  entfernt ist, sieht es nicht. Wer bei der Serie dazukommt oder geht, kommt dazu oder
  geht auch bei ihren Ausnahmen; eine Antwort auf die Serie erreicht die Ausnahmen, auf
  denen noch dieselbe Antwort stand.
- **Zeit geändert:** Rücken Anfang oder Ende (einer Serie, eines Vorkommens), stehen
  die Antworten der anderen Eingeladenen wieder auf offen (`needs_action`), und sie
  werden benachrichtigt; wer geändert hat, behält ihre. Titel, Ort und Text ändern
  keine Antwort.
- **Benachrichtigungen** stehen nur in der Aktivität, nie in einem Kanal oder einer
  Direktnachricht: `invitation` für jede neu eingeladene Person, nach einer
  Zeitänderung, einer Absage (`status=cancelled`) und dem Löschen, auch eines einzelnen
  Vorkommens oder „dieses und der folgenden“ (das wie die Absage dieses Vorkommens:
  hatte es eine Ausnahme, deren Eingeladene). Fallen dabei Ausnahmen einer Serie weg
  oder werden mit ihr abgesagt, hören auch die nur dort Eingeladenen davon; wer bei
  Serie und Ausnahme steht, einmal (über die Serie). `invite_reply` für
  die Organisatorin (eine Person, kein Agent), wenn jemand absagt oder „vielleicht“
  antwortet (nie für ihre eigene Antwort). Je Person, Termin und Grund gibt es eine
  Benachrichtigung; eine spätere Änderung frischt sie auf (wieder ungelesen, oben),
  dieselbe noch einmal zugestellt nicht (eine gelesene bleibt gelesen).
  Sie nennt Titel, Anfang und die eigene Antwort und bleibt sichtbar, solange die
  Person den Termin besucht (eingeladen oder Organisatorin; ein gelöschter Termin
  erscheint als abgesagt) und sein Kalender nicht archiviert ist; wer ausgeladen ist,
  sieht sie nicht mehr.
- **Meine Termine:** Das Fenster mit `mine=true` zeigt nur, was man organisiert oder
  wozu man eingeladen ist, über alle Bereiche; ohne `mine` zeigt es dazu die Termine
  der eigenen Bereiche.
- **Live und Outbox:** `calendar_event.invited` (je eingeladene Person, nur IDs) und
  `calendar_event.responded` (mit der Antwort); die Eingeladene bekommt live
  `event.invited` (nur die ID des Termins), die Mitglieder des Bereichs wie bei jeder
  Änderung `calendar.changed`.

## Erinnerungen

- **Eigene Erinnerungen** (`GET`/`PUT /api/events/<id>/reminders`, `minutes`: wie viele
  Minuten vor jedem Vorkommen, 0 bis 40.320, jede einmal, höchstens drei; leer: keine)
  hat jede Person für sich, an jeder Zeile eines Termins, den sie in ihren Listen sieht:
  den sie organisiert, zu dem sie eingeladen ist oder der in einem Bereich liegt, dem
  sie angehört (nie kraft Admin-Recht; sonst 404 `event.not_found`). Wer einen privaten
  Termin nur als „Belegt“ sieht, darf sich auch erinnern lassen. Setzen nennt die
  gelesene `version` des Termins (409 `event.version_conflict`) und ändert sie nicht.
  Agenten haben keine (403 `event.reminders_people_only`). Ungültige Minuten: 422.
- **Standard:** Ein neuer Termin (nicht ganztägig) erinnert seine Organisatorin
  10 Minuten vorher; wer zusagt und noch keine Erinnerung an dem Termin hat, bekommt
  dieselbe. Wer absagt, verliert seine Erinnerungen an dem Termin. Ganztägige Termine
  haben keinen Standard; eine eigene Erinnerung rechnet vom Tagesbeginn in der Zone des
  Kalenders. Ändert sich die Zone des Kalenders, rechnen die Erinnerungen seiner
  ganztägigen Termine neu: ein Tag, an den schon erinnert wurde, erinnert nicht noch
  einmal, und keiner wird als anderer Tag genannt.
- **Serien:** Eine Erinnerung an einer Serie gilt für jedes Vorkommen, das wirklich
  stattfindet: ein verschobenes Vorkommen (eine Ausnahme) erinnert einmal zur neuen
  Zeit, ein gelöschtes gar nicht. Eine Ausnahme und der abgeteilte Teil einer Serie
  übernehmen die Erinnerungen; danach gelten sie je Zeile. Wer seine Erinnerungen an
  der Serie ändert, ändert sie auch an den Ausnahmen, an denen noch dieselben standen;
  Erinnerungen, deren Minuten bleiben, bleiben unverändert (ein Vorkommen, an das sie
  schon erinnert haben, kommt nicht noch einmal).
- **Verschieben:** Jede Änderung von Zeit, Regel, Daten oder Status (auch Löschen und
  neue Ausnahmen) rechnet den nächsten Zeitpunkt neu; Titel, Ort, Beschreibung oder
  Teilnehmende ändern nichts daran. Wird ein Vorkommen, an das schon erinnert wurde,
  verschoben (früher oder später), erinnert es einmal zur neuen Zeit, und die
  Benachrichtigung zur alten Zeit verschwindet aus der Aktivität (live angekündigt);
  bleibt es, wo es war, kommt keine zweite Erinnerung. Übernimmt eine neue Ausnahme
  oder der abgeteilte Teil einer Serie ein Vorkommen, an das schon erinnert wurde,
  nennt die Benachrichtigung danach diese Zeile. Ein abgesagter oder gelöschter Termin
  behält sie (die Aktivität zeigt ihn als abgesagt).
- **Zustellung:** Der Worker feuert fällige Erinnerungen in seiner Fälligkeits-Schleife,
  je eine in einer Transaktion (Benachrichtigung und nächster Zeitpunkt zusammen),
  genau einmal bei beliebig vielen Workern, ohne Netzaufruf, nicht in der Wartung.
  Eine Benachrichtigung `event_reminder` je Person, Termin und Vorkommen steht in der
  Aktivität (live über SSE), nirgends sonst; jede weitere Erinnerung an dasselbe
  Vorkommen (etwa 60 und 10 Minuten vorher) erneuert sie: wieder ungelesen, wieder
  oben, wieder live angekündigt; 30 Tage nach dem Anfang des Vorkommens entfernt die
  Fälligkeits-Schleife sie (in Stapeln). Sie trägt nur IDs und den Anfang des Vorkommens
  (ganztägig: dessen Tag, 00:00 UTC, überall derselbe Tag) und nennt den Titel nur,
  wer den Termin ganz sieht (sonst „Ein privater Termin beginnt bald.“). Sieht die Person den Termin nicht mehr (aus dem Bereich
  entfernt, ausgeladen, gelöscht, Kalender archiviert), wird die Erinnerung gelöscht,
  nicht zugestellt. Ist ein Vorkommen schon vorbei (zu Ende und vor mehr als
  5 Minuten begonnen, etwa nach einem Ausfall des Workers), wird seine Erinnerung
  übersprungen und gezählt; es kommt kein Schwall verspäteter Erinnerungen. Eine
  Erinnerung, deren Zeit beim Setzen schon vorbei ist, deren Vorkommen aber noch nicht
  begonnen hat, kommt sofort.
- **Sperren:** Das Feuern wartet nie auf den Termin: Schreibzugriffe sperren Termine
  `FOR NO KEY UPDATE`, das Feuern nimmt Termin und Person `FOR KEY SHARE SKIP LOCKED`.
  Hält jemand den Termin gegen Schlüsselsperren (etwa das Löschen eines Grabsteins),
  bleibt die Erinnerung fällig und kommt in einer späteren Runde. Ein Schreibzugriff
  und das Feuern seiner Erinnerung blockieren sich so nie gegenseitig.
- **Metrik:** `herd_calendar_reminders_total{outcome}` mit `sent` (zugestellt), `past`
  (übersprungen), `gone` (gelöscht, weil die Person den Termin nicht mehr sieht) und
  `set_aside`. Eine Erinnerung, die beim Feuern scheitert, wird in einer eigenen
  Transaktion zurückgestellt (Log `calendar.reminder_failed` mit ihrer ID und der
  Fehlerklasse): fällig erst 1 Minute später, bei jedem weiteren Fehlschlag in Folge
  doppelt so spät, höchstens 1 Stunde; ein gelungenes Feuern beendet die Folge. So
  hält sie keine andere auf, und die Schleife dreht sich nicht leer.

## Überlagerungen

`GET /api/calendar/overlays?from&to&kinds=tickets,sprints,automations` zeigt neben den
Terminen, was andere Bereiche der App ohnehin wissen, ohne etwas zu speichern (keine
Tabelle, kein Audit, keine Kopie):

- **Tickets** (`tickets`): Fälligkeiten (`due_on`) im Zeitraum, nur Tickets, die nicht
  erledigt oder abgebrochen sind (nach der Kategorie ihres Status). Ein erledigtes oder
  abgebrochenes Ticket verschwindet damit auch aus vergangenen Wochen: Die Überlagerung
  zeigt, was noch fällig ist, keinen Verlauf. `ref` ist der Schlüssel (`HC-12`),
  `title` der Titel.
- **Sprints** (`sprints`): jeder Sprint jeden Zustands, der einen Tag des Zeitraums
  enthält, vom ersten bis zum letzten Tag (`starts_on`, `ends_on`); `title` ist sein
  Name.
- **Aufgaben** (`automations`): nur der **nächste** Termin aktiver Aufgaben (pausierte,
  erledigte und Ereignisregeln haben keinen), keine späteren: Eine tägliche Aufgabe
  steht also einmal im Kalender, an ihrem nächsten Tag, nicht an jedem Tag der Woche.
  Der Termin steht an seinem Tag in der Zone der Betrachterin (`time_zone`, Standard
  UTC), der Zeitpunkt in `at`; wo die Uhr über Mitternacht zurückgestellt wurde (in
  America/St_Johns bis 2010), gehört die wiederholte Zeit vor Mitternacht zum neuen
  Tag. `title` ist der Name des Agenten, `space_id` bei einer Aufgabe in einer
  Direktnachricht leer.

Wer was sieht: Tickets und Sprints aus den Bereichen, in denen man Mitglied ist (offene
über die Rolle), **auch für Admins nur diese**; fremde Bereiche kommen hier nie vor.
Aufgaben nach ihrer eigenen Sichtregel (Besitzerin, verantwortliche Person des Agenten,
wer den Bereich ihres Orts verwaltet, Admins mit `agent.manage`; ohne `ai.use` keine),
und auch davon nur die, deren Ort in einem eigenen Bereich liegt, oder die eigenen
(die Aufgabe in der eigenen Direktnachricht mit einem Agenten). Die verantwortliche
Person eines Agenten sieht hier also nur dessen Aufgaben in ihren Bereichen und ihre
eigenen, nicht die in Direktnachrichten anderer oder in fremden Bereichen, auch wenn
die Aufgabenliste des Agenten sie ihr zeigt. Gefiltert wird in der Datenbank, je Art
eine Abfrage.

`from` und `to` sind Tage, `to` gehört nicht mehr dazu (wie beim Fenster), beide
zwischen 1900-01-01 und 2400-01-01 (422 `calendar.window_out_of_range`, `from` vor `to`
sonst `calendar.invalid_window`). Ohne `kinds` kommen alle drei Arten; eine unbekannte
Art ist 422 `calendar.overlay_kind_unknown` (so schaltet die Oberfläche Überlagerungen
ab). Die Liste ist seitenweise nach (Tag, Art, ID) sortiert, Aufgaben eines Tages nach
ihrem Zeitpunkt; ein Cursor gilt nur mit der Zone, mit der er entstand (422
`calendar.cursor_time_zone`).

## Verfügbarkeit und Terminsuche

`POST /api/calendar/freebusy` mit `{"people": [IDs], "start", "end"}` nennt je Person
ihre belegten Zeiten im Zeitraum, **nur Zeitpunkte**: keine ID, kein Titel, kein
Kalender, kein Bereich (Verfügbarkeit ist kein Inhalt). Belegt machen eine Person:

- Termine in den Kalendern ihres persönlichen Bereichs,
- Termine, die sie organisiert,
- Termine, zu denen sie eingeladen ist und nicht abgesagt hat (auch unbeantwortet und
  „vielleicht“).

Ein Team-Termin belegt also nur seine Eingeladenen und seine Organisatorin, nicht jedes
Mitglied des Bereichs. Es zählen nur Termine mit „belegt“ (`busy`; ganztägige sind im
Standard frei) und nie abgesagte; vorläufige (`status = tentative`) zählen. Ein privater
Termin zählt wie jeder andere, nur mit seinen Zeiten. Ausnahmen einer Serie zählen zu
ihrer eigenen Zeit und mit ihren eigenen Eingeladenen, gelöschte Vorkommen gar nicht.
Ganztägige Termine belegen die ganzen Tage in der Zeitzone der Person (ihr Profil, ohne
Angabe UTC). Die Zeiten sind zusammengefasst und nach außen auf 5 Minuten gerundet
(Anfang ab, Ende auf), und zwar bevor die Antwort auf den gefragten Zeitraum zugeschnitten
wird: ein Zeitraum von einer Minute sagt nicht mehr als der ganze Tag, auf ihn
zugeschnitten (die Minute eines Termins lässt sich so nicht ausforschen). Agenten sind immer frei (leere Liste); eine ID, die keine aktive
Person und kein Agent ist, den das Verzeichnis der Fragenden zeigt (Agenten nur mit
`ai.use`, persönliche nur der Besitzerin), fehlt in der Antwort. Hat eine Person im
Zeitraum selbst mehr als 2.000 Vorkommen, steht sie nicht in `people`, sondern nur mit
ihrer ID in `not_computable`; alle anderen bekommen ihre Antwort wie sonst, und wie
dicht der Kalender einer anderen Person ist, ändert nichts an der eigenen.

`POST /api/calendar/free-slots` sucht Zeiträume von `duration_minutes` (5 bis 1.440,
ein Vielfaches von 5, sonst 422 `calendar.invalid_duration`),
in denen alle Genannten frei sind, innerhalb der Arbeitszeiten: Standard Montag bis
Freitag 9 bis 17 Uhr, wählbar mit `hours` (`days` als ISO-Wochentage, Montag 1, `start`
und `end` als Ortszeit) in `time_zone` (Standard die Zeitzone der Fragenden, sonst UTC).
Die Arbeitszeiten behalten ihre Ortszeit über die Zeitumstellung; beginnen sie in einer
Lücke (02:00 am Tag der Umstellung im Frühjahr), beginnen sie nach ihr. Die Vorschläge
liegen hintereinander ab dem Anfang jeder freien Lücke (auf 5 Minuten gerundet), die
frühesten zuerst, höchstens `limit` (Standard 10, höchstens 100) je Seite; der Cursor
setzt nach dem letzten fort, und die Seiten zusammen sind genau eine lange Seite.
Personen, deren Kalender zu dicht ist (wie `not_computable` oben), bleiben bei der
Suche außen vor: die Vorschläge gelten für die anderen, und jede Seite nennt sie in
`not_considered`.

Beide Routen nehmen `except_event` (die ID eines Termins), damit beim Ändern eines
Termins der Termin selbst niemanden belegt: Seine Zeilen (der genannte Termin und, bei
einer Serie, ihre Ausnahmen) bleiben außen vor, jede aber nur, wenn die Fragende sie
ganz sieht (als Organisatorin, Eingeladene oder, bei einem nicht privaten Termin, als
Leserin seines Bereichs; nie kraft Admin-Recht). Mit `except_occurrence` (der
Ortszeit eines Vorkommens in der Zone der Serie, ISO ohne Versatz, wie `occurrence` beim
Ändern) und einer Serie in `except_event` bleibt nur dieses eine Vorkommen außen vor
(und eine Ausnahme, die an seiner Stelle steht); die anderen Vorkommen der Serie belegen
weiter. Jede andere ID, und ein Vorkommen neben etwas, das keine Serie ist, wird
stillschweigend übergangen: die Antwort ist dieselbe wie ohne sie, ohne Fehler, so
verrät eine geratene ID nichts. Ein Vorkommen in falscher Form (etwa mit Versatz) ist
422, gleich, wer fragt und ob sie den Termin sieht.

Fragen darf, wer `directory.read` hat (alle außer Gästen, sonst 403), für höchstens 50
Personen (422 `calendar.too_many_people`, keine: `calendar.no_people`) und 62 Tage (422
`calendar.window_too_long`). Gegen Ausforschen gilt je Fragende eine Grenze von 60
Abfragen in 10 Minuten, beide Routen zusammen (429 `calendar.freebusy_limited` mit
`Retry-After`; gezählt in `herd_calendar_freebusy_limited_total`). Die Grenze steht in
PostgreSQL (Tabelle `rate_limit_hit`), gilt also über alle API-Knoten. Die beiden Routen
schreiben nichts und zählen nicht zur Schreibgrenze. Eine Abfrage als Ganzes ist durch
die gezählte Arbeit der Entfaltung begrenzt (etwa 12.500 Terminzeilen, 422
`calendar.window_too_dense`); 50 Personen mit je einem täglichen Termin über 62 Tage
liegen weit darunter. Die
KI-Richtlinie eines Bereichs regelt Inhalte, nicht Belegt-Zeiten; über `/mcp` gibt es
keine Verfügbarkeit. Ein Agent fragt mit `find_free_time` als die Person, die ihn
fragt, und zählt unter einer eigenen Grenze ihrer Läufe (siehe „Agenten lesen
Kalender“).

## Agenten lesen Kalender

Seit M10 Task 18 haben Agenten ab Stufe 1 vier lesende Werkzeuge: `list_calendars`,
`list_events`, `read_event` und `find_free_time` (Einzelheiten in
[`AGENTEN.md`](AGENTEN.md#kalender-lesen-seit-m10)). Kurz:

- Ein Agent liest Kalender von Bereichen wie alles andere: nach der Listenregel (nie
  Admin-Recht), im Lesebereich seines Laufs und nur, wo die KI-Richtlinie des Bereichs
  es zulässt. Private Termine anderer sind für ihn immer nur „belegt“.
- **Die eigenen Termine der fragenden Person** (ihr persönlicher Kalender, Termine, die
  sie nur als Organisatorin oder Eingeladene voll sieht) liest ein Agent, auch ihr
  persönlicher, nur in ihrer Direktnachricht allein mit ihm; der Lauf trägt danach die
  persönliche Marke, und alles, was er anderswohin schreiben will, wartet auf ihre
  Freigabe. In einem Kanal oder Thread sind es nur Belegt-Zeiten. Die KI-Richtlinie
  ihres Bereichs gilt auch dafür: Was nur `local` darf, geht nicht an einen externen
  Server. Termine, die sie in einem Bereich hat, den der Agent nicht lesen darf, fehlen;
  die erste Seite sagt, wie viele (nur die Zahl).
- `find_free_time` nennt freie Zeiten und je Person Belegt-Zeiten, nie Titel; nicht, wo
  ein Gast mitliest. Die Abfragen aller Agenten, die eine Person fragt, zählen zusammen
  unter einer eigenen Grenze (30 in 10 Minuten), getrennt von ihren eigenen 60.

## Agenten schlagen Termine vor und schreiben

Seit M10 Task 19 (Entscheidung 20, I18; Einzelheiten in
[`AGENTEN.md`](AGENTEN.md#kalender-schreiben-seit-m10)):

- **Vorschläge** (`propose_event`, ab Stufe 2): Ein Lauf schlägt der Person, die den
  Agenten gefragt hat, einen Termin in einem Kalender vor. Nur sie sieht den Vorschlag:
  auf der Kalenderseite als gestrichelte Karte über der Ansicht (im Zeitraum der
  Ansicht, „Annehmen“/„Ablehnen“) und in ihrer Aktivität (Grund `event_proposal`,
  „Öffnen“ führt zum Tag). Die Karte zeigt alles, was Annehmen anlegt: Titel, Zeit,
  Kalender, Ort, die Wiederholung in Worten, die Markierung „privat“, den Text
  (lang: eingeklappt), die Eingeladenen (Anzahl, Namen auf Wunsch; einen Agenten nur,
  wenn sie ihn im Verzeichnis nennen darf, sonst ohne Namen) und wann der Vorschlag
  kam. Neue und entschiedene Vorschläge erscheinen und gehen in jedem ihrer Tabs live
  (mit dem Aktivitätseintrag). Annehmen legt den Termin als ihren an (sie organisiert
  ihn) und prüft dabei ihre Rechte in diesem Moment: Darf sie dort nicht mehr schreiben,
  antwortet es wie beim Anlegen eines Termins (etwa 404 `calendar.not_found`) und der
  Vorschlag bleibt offen. Offene Vorschläge verfallen nach 14 Tagen (409
  `event_proposal.expired`) und gehen 30 Tage danach. Der Vorschlag für einen
  inzwischen archivierten Kalender steht in keiner Liste und keiner Aktivität mehr und
  verfällt.
- **API** (nur die eigenen; fremde, auch für Admins, 404 `event_proposal.not_found`):
  `GET /api/calendar/proposals` (offene, älteste zuerst, Seiten, mit `from`/`to` die,
  deren Termin in den Zeitraum reicht), `GET /api/calendar/proposals/{id}` (auch die
  entschiedenen, bis sie gehen: `state` und beim angenommenen `event_id`, der
  angelegte Termin; Modulprüfung M10c, A-6), `POST …/{id}/accept` (antwortet mit dem Termin) und `POST …/{id}/reject`, beide mit
  `version` (409 `event_proposal.version_conflict`, schon entschieden 409
  `event_proposal.decided`). Ein Vorschlag lädt nur Personen und Agenten des Systems
  ein, höchstens 50 (422 `event_proposal.address_refused`,
  `event_proposal.too_many_attendees`).
- **Direkt schreiben** (`create_event`, `update_event`, ab Stufe 3) in einen Kalender
  eines Bereichs nur, wenn der Bereich Agenten direkt schreiben lässt, und nur, was
  alle Leser dort lesen dürfen (bei einer ganzen Serie zählen die Eingeladenen ihrer
  Einzeltermine und ihr Organisator mit). „Ihr eigener“ Kalender ist beim Schreiben nur
  ein Kalender ihres persönlichen Bereichs: dorthin nur in ihrer Direktnachricht allein
  mit dem Agenten und erst nach ihrer Freigabe, und dann mit ihren Rechten, beschränkt
  auf genau diesen Bereich. Ein Termin, zu dem sie in einem Teamkalender nur
  eingeladen ist, ist dafür nicht ihrer: Er wird nach der Regel seines Bereichs
  geschrieben oder gar nicht. Ein privater Termin, den der Agent nur als „belegt“
  sieht, bleibt unberührt.
- **Adressen einladen** (`invite_external`, Stufe 4, immer mit Freigabe): nur zu ihrem
  Termin in einem Kalender, der in beide Richtungen mit Google abgeglichen ist und
  dessen Verknüpfung in Ordnung ist (nicht zu groß, nicht verschwunden); Google
  verschickt die Einladung, bei einem noch nicht gesendeten Termin mit dem nächsten
  Abgleich. In einen verknüpften Kalender schreibt ein Agent überhaupt nur über ihre
  Verknüpfung in beide Richtungen, die in Ordnung ist; sonst `calendar.read_only`.
- **KI-Kennzeichen**: Jeder Termin, den ein Lauf anlegt, auch ein angenommener
  Vorschlag, trägt `by_agent` (`EventOut`; welcher Lauf, bleibt in der Datenbank; der
  Termin-Dialog zeigt „Von einem Agenten angelegt“). Bei einem privaten Termin sieht
  das Kennzeichen nur, wer ihn ganz sieht. Ein Einzeltermin und der Teil, den „diesen
  und folgende“ abtrennt, übernehmen es von der Zeile, aus der sie kommen, auch wenn
  eine Person sie anlegt oder ein Import (Modulprüfung M10c, A-4). Ändert ein Lauf einen Termin
  (`update_event`), bleibt am Termin kein Kennzeichen: Er ändert ihn als die Person;
  Nachweis sind ihre Freigabe (wo nötig) und das Protokoll des Laufs.
- **Nach außen** (I18): Ein verknüpfter Kalender ist der Datenstandort `external`. Hat
  ein Lauf einen Bereich gelesen, dessen KI-Richtlinie das nicht zulässt, schreibt er
  nichts in einen verknüpften Kalender und lädt keine Adresse ein; was er anderswo
  schreibt, hat `copy_out = false` und geht nicht als Spiegelkopie hinaus, bis eine
  Person den Termin ändert (dann wieder `true`). Ein Lauf setzt `copy_out` nie zurück
  auf `true`, er senkt es nur; das reicht bei einer Serie in alle ihre Einzeltermine
  und abgetrennten Teile, auch in später entstehende: Ein neuer Einzeltermin (auch aus
  einem Import) und ein abgetrennter Teil übernehmen `copy_out` der Zeile, aus der sie
  kommen; erst die Änderung einer Person gibt die Zeilen frei, die sie schreibt
  (Modulprüfung M10c, A-1). Ein angenommener Vorschlag behält, was der Lauf dafür
  festgehalten hat.

## Kalender über `/mcp`

Seit M10 Task 20 lesen externe Clients (Claude Code, Codex) mit einem Zugangstoken
Kalender über `/mcp`: `list_calendars`, `list_events`, `read_event`, nur lesend und
nur in den Bereichen des Tokens, denen die Person angehört (nie über das
Admin-Recht), ohne Bereiche, deren KI-Richtlinie den Datenort von `/mcp` ausschließt.
Private Termine sind dort immer nur „belegt“, auch für ihre Organisatorin; Termine,
die die Person nur als Eingeladene sieht, und gespiegelte Kalender kommen gar nicht;
`find_free_time` und jedes Schreiben gibt es dort nicht (Einzelheiten in
[`MCP.md`](MCP.md#kalender-nur-lesend)).

## Zeitzone der Person

Im Profil wählt jede Person ihre Zeitzone (IANA-Name, oder „Nicht festgelegt“;
`PATCH /api/auth/me` mit `time_zone`, `null` löscht sie, ein unbekannter Name ist 422
`users.invalid_time_zone`; die Änderung steht im Audit wie die Sprache). Gelesen wird
sie von den Arbeitszeiten der Terminsuche und den ganztägigen Terminen in ihrer
Verfügbarkeit, und die Kalenderseite zeigt ihre Tage und Zeiten in ihr (ohne Angabe in
der Zone des Browsers); sie nennt die Zone („Zeiten in Europe/Berlin.“), und steht der
Browser auf einer anderen, sagt sie das mit einem Link „Im Profil ändern“ (wer reist,
sieht so weiter die Zeiten der eigenen Zone, bis sie sie im Profil ändert). Auch
automatische Aufgaben, die man in Worten einrichten lässt, laufen in ihr. Ist eine Person
ohne Zeitzone angemeldet, speichert die App selbst die des Browsers für sie, gleich auf
welcher Seite; das geschieht je Browser einmal: Hat die App in diesem Browser schon einmal
eine gespeicherte Zone gesehen oder selbst eine gespeichert (auch wenn man vor der Antwort
gegangen ist), bekommt man eine im Profil gelöschte Zone hier nicht wieder gesetzt. Ein
anderer Browser setzt sie bei der ersten Anmeldung dort erneut; so ist es gewollt (die
Merkhilfe liegt im Browser). Lehnt der Server die Zone des Browsers ab (422), versucht die
App es in diesem Browser nicht noch einmal; ein Konflikt, eine Grenze oder ein Ausfall
versucht es, wenn die App das nächste Mal geöffnet wird. Ein Tab, den gerade niemand
benutzt, speichert nichts.

## Die Kalenderseite

- **Aufruf:** „Kalender“ in der Seitenleiste unter „Arbeit“ (`/calendar`) zeigt die
  Kalender der eigenen Bereiche. Aus einem Bereich zeigt „Kalender“ in seiner
  Ansichtsleiste dieselbe Seite innerhalb des Bereichs, auf ihn gefiltert und unter
  seinen Reitern (`/spaces/<id>/calendar`; `/calendar?space=<id>` führt dorthin); für
  Admins außerhalb des Bereichs ist das der benannte, auditierte Weg. „Alle meine
  Kalender“ führt zu den eigenen.
- **Vier Ansichten:** Monat, Woche, Tag und Agenda (30 Tage ab dem gewählten Tag).
  Ansicht und Tag stehen in der Adresse (`view`, `date`), „Heute“, „Voriger“ und
  „Nächster Zeitraum“ blättern. Die Wochen beginnen nach der Sprache (Deutsch: Montag,
  Englisch: Sonntag). Zeiten zeigt die Seite in der Zeitzone der Person (Profil, ohne
  Angabe die des Browsers, siehe „Zeitzone der Person“), nennt sie unter dem Titel und
  fragt den Zeitraum in ihr an (`time_zone`); ganztägige Termine bleiben in jeder Zone
  auf ihren Tagen.
- **Kalenderliste:** je Bereich gruppiert, mit Farbe und einem Schalter zum Ein- und
  Ausblenden (im Browser gemerkt). „nur lesen“ steht an Kalendern, deren Bereich einem
  nur die Leserolle gibt, und an Kalendern aus externen Konten; ein Abo heißt „Abo“
  (beide füllt nur der Server, siehe „Kalender in der Oberfläche verwalten“). Ausblenden filtert, was schon geladen ist: Die Seite fragt
  den Zeitraum nicht neu an und schickt keine `calendar_ids`, so bleiben auch Termine
  aus Kalendern, die die Liste nicht führt (sie heißen „Kalender“). Solange die Namen
  der Bereiche nicht geladen sind, rät die Liste nichts: ein Standardkalender heißt
  dann „Standardkalender“, ohne „nur lesen“; scheitert das Laden, steht der Fehler mit
  „Erneut versuchen“ darüber.
- **Monat:** je Tag höchstens drei Zeilen, zuerst Termine, darunter höchstens eine
  Überlagerung in dem, was die Termine frei lassen; der Rest zählt zu „+N weitere“
  (öffnet den Tag).
  Tastatur: Pfeiltasten wählen einen Tag (über den Rand blättert der Monat), Pos1 und
  Ende springen an den Rand der Woche, die Eingabetaste öffnet den Tag (der Hinweis
  steht unter dem Raster und ist seine Beschreibung). Ein Termin über Mitternacht
  zeigt seine Anfangszeit nur am ersten Tag, danach „bis 02:00“ am letzten und
  „Fortsetzung“ dazwischen (ebenso in der Ganztägig-Zeile der Woche). **Woche und
  Tag:** oben eine Zeile für ganztägige und mehrtägige Termine, darunter die Stunden;
  Termine zur selben Zeit stehen nebeneinander. **Agenda:** Tage als Überschriften,
  weitere Termine mit „Weitere Termine laden“.
- **Termine:** Jeder Termin ist ein Knopf mit vollem Namen (Titel, Zeit, Kalender; ein
  ganztägiger nennt auch seinen Tag). Ein Termin, den man nur als belegt sieht, heißt
  „Belegt“ und zeigt keinen Titel. Die acht Farben haben im hellen und dunklen Design
  mindestens 3:1 gegen Seite und Termin-Hintergrund. Ein Klick öffnet den Termin
  (siehe „Der Termin-Dialog“). Die Suche im Kopf findet Titel, die man sieht.
- **Nachladen und Grenzen:** Die Seite lädt den Zeitraum seitenweise (je 100 Vorkommen)
  und zeigt, was schon da ist. Mehr als 2.000 Vorkommen in einem Zeitraum lehnt der
  Server ab (`calendar.window_too_dense`); die Seite rät dann zu einer kürzeren
  Ansicht (Woche oder Tag) oder einem einzelnen Bereich, behält, was sie schon geladen
  hat, und fragt eine solche Ablehnung (4xx) nicht ein zweites Mal an. Beim Blättern
  bleibt die Ansicht stehen, bis der neue Zeitraum da ist („Wird geladen …“ in der
  Statuszeile); „Keine Termine“ sagt sie erst, wenn der Zeitraum geantwortet hat und
  auch keine Überlagerung darin steht.
- **Überlagerungen:** Unter der Kalenderliste schaltet „Im Kalender einblenden“
  Ticket-Fälligkeiten, Sprints und (mit `ai.use` oder `agent.manage`) automatische Aufgaben je
  Art ein und aus (im Browser gemerkt, anfangs alle an); eine abgeschaltete Art wird
  nicht angefragt, keine Art an: keine Anfrage. Sie stehen gestrichelt mit einem
  Symbol (im Monat nach den Terminen eines Tages, höchstens eine Zeile, in Woche und
  Tag in der Ganztägig-Zeile, in der Agenda unter dem Tag; ein Sprint steht
  an seinem ersten Tag und in jeder weiteren Woche einmal), jede ein Link: zum Ticket
  (`/tickets/<Nummer>`), zu den Sprints ihres Bereichs oder zur automatischen Aufgabe; der Name
  sagt, was es ist („Ticket fällig“, „Sprint, 30. Nov. – 11. Dez.“, „nächster Termin
  einer automatischen Aufgabe“ mit Uhrzeit). Im Bereichsfilter zeigt die Seite nur die des
  Bereichs, bei einer Titelsuche keine; die Agenda zeigt sie nur bis zum letzten
  geladenen Tag, solange weitere Termine nachzuladen sind. Live laden sie neu, wenn
  sich ein Ticket, ein Sprint oder eine Automation ändert (`ticket.*`,
  `sprint.changed`, `automation.changed`, nur IDs).
- **Live:** Ändert sich ein Kalender oder ein Termin in einem Bereich, lädt die Seite
  die betroffenen Listen und Zeiträume neu (`calendar.changed` mit Bereich und Kalender,
  nur IDs); eine Einladung (`event.invited`) lädt alle Kalenderansichten neu. Ein
  Kalender selbst meldet sich, wenn er angelegt (auch als Abo oder Verknüpfung),
  geändert (Name, Farbe, Zone; eine Verknüpfung, die mit ihren Terminen gelöst wird,
  oder ein neuer Modus der Verknüpfung) oder archiviert wird (Outbox `calendar.created`,
  `calendar.updated`, `calendar.archived`, Review M10c-C-4).

## Der Termin-Dialog

- **Öffnen:** Ein Klick auf einen Termin zeigt ihn mit Zeit, Ort, Kalender,
  Beschreibung (reiner Text), Serie oder einzeln geänderter Serientermin, „Privat“,
  den Eingeladenen mit ihren Antworten und, wer eingeladen ist, den Knöpfen
  „Zusagen“, „Vielleicht“ und „Absagen“. Wer einen Termin nur als belegt sieht, bekommt
  „Belegt“ und nichts zum Ändern.
- **Anlegen:** „Neuer Termin“ steht oben auf der Seite, sobald man in einem der
  gezeigten Kalender schreiben darf (Autorrolle im Bereich, `calendar.write`), und
  bietet nur solche Kalender an; Abos und Kalender externer Konten nie. Der Termin beginnt am gewählten Tag um 9 Uhr in der
  Zeitzone der Person (Profil, ohne Angabe die des Browsers; siehe „Zeitzone der
  Person“); Titel, ganztägig, Beginn und Ende (ein verschobener Beginn
  nimmt das Ende mit), Zeitzone, Wiederholung, Ort, Beschreibung, Status, „Als belegt
  zeigen“ (ganztägige Termine sind im Standard frei) und „Privat“. Eingeladene gibt
  man gleich mit an; sie werden nach dem Anlegen gespeichert. Scheitert das, bleibt
  der Termin angelegt und der Dialog sagt es (kein zweiter Termin).
- **Ändern und Verschieben:** „Bearbeiten“ und „Löschen“ zeigt der Dialog nur mit
  Autorrolle im Bereich und voller Sicht und nie an Terminen eines Abos oder externen
  Kontos; antwortet der Server mit `event.private`,
  bietet er kein Bearbeiten. Verschoben wird über die Zeiten, nicht durch Ziehen. Bei
  einer Serie fragt der Dialog beim Speichern und Löschen „Nur dieser Termin“,
  „Dieser und alle folgenden“ oder „Alle Termine der Serie“. „Alle“ verschiebt die
  ganze Serie um so viel, wie der geöffnete Termin verschoben wurde. Wandert der
  Beginn dabei (oder bei „Dieser und alle folgenden“) auf einen anderen Tag, wandert
  die Regel mit (das macht der Server, siehe oben; eine Serie mit fester Anzahl
  behält auch ab hier ihre Summe). Wechselt eine Serie zwischen ganztägig und mit
  Uhrzeit, schickt der Dialog ihre Regel mit dem Ende in der neuen Art (ein Datum
  oder das Ende dieses Tages in der Zone). Hat man die Wiederholung selbst geändert, schickt
  der Dialog sie: Wochentage und letzter Tag rücken um ebenso viele Tage (es sei
  denn, man hat sie selbst gewählt), der Monatstag oder Wochentag im Monat kommt vom
  neuen Beginn, bleibt der Beginn an seinem Tag, bleibt er, wie er war; eine solche
  Regel zählt ab „Dieser und alle folgenden“ ganz. Eine neue Wiederholung gilt nie
  für einen einzelnen Termin („Nur dieser“ ist dann gesperrt); bei „Dieser und alle
  folgenden“ und „Alle“ mit neuer Regel oder neuen Zeiten fragt der Dialog den Server
  vorher (`dry_run`), wie viele einzeln geänderte Termine und gelöschte Vorkommen
  dabei entfallen, und nennt die Zahl vor dem Speichern. Die Sichtbarkeit („Privat“) ändert
  nur, wer den Termin organisiert, oder wer `calendar.manage` hat.
- **Serien-Editor:** täglich, wöchentlich an gewählten Tagen, monatlich am Tag des
  Beginns, an seinem n-ten oder (in der letzten Woche des Monats) letzten Wochentag
  (ein fünfter Wochentag ist immer „der letzte“; eine Regel nur auf dem fünften heißt
  „Eigene Regel“), jährlich; jeweils „Alle N …“ und Ende nie, an einem Tag oder nach einer Zahl von
  Terminen. Einzelne Zusatztermine (`RDATE`) gibt es im Editor nicht: Eine Serie mit
  ihnen oder mit einer Regel, die der Editor nicht darstellen kann (etwa aus einem
  Import), heißt „Eigene Regel“ und bleibt beim Speichern unverändert, solange man
  keine andere Wiederholung wählt (dann entfallen auch ihre Zusatztermine). Das Ende
  „an einem Tag“ ist der letzte Tag, an dem ein Termin beginnen kann; bei einer
  abgeteilten Serie (sie endet eine Sekunde vor der Teilung) ist das ihr letzter
  Termin vor der Teilung.
- **Gleichzeitig geändert:** Der geöffnete Termin zeigt seine Zeiten, wie sie jetzt
  sind: Verschiebt jemand anderes ihn, während er offen ist, zeigt der Dialog die neue
  Zeit (ein einzelner Termin aus seinem gespeicherten Stand, ein Serientermin aus dem
  Zeitraum der Seite, gefunden an seiner Kennung in der Serie). Ist aus einem
  Serientermin inzwischen ein einzeln geänderter geworden, zeigt der Dialog dessen
  eigenen Stand: Titel, Ort, Text, Eingeladene, Antwort und Erinnerungen der Ausnahme
  (ein offenes Formular behält die Eingaben und bietet „Aktuelle Fassung laden“ an).
  Gibt es ihn so nicht
  mehr (gelöscht, oder die Serie ist so verschoben, dass kein Termin mehr an seiner
  Stelle steht), sagt der Dialog „Diesen Termin gibt es so nicht mehr.“ und bietet
  „Schließen“ an. Das Formular arbeitet mit dem Termin und seinen Zeiten, wie sie beim
  Öffnen des Formulars waren; eine Aktualisierung im Hintergrund löscht keine
  Eingaben. Ändert jemand den Termin oder verschieben sich die geöffneten Zeiten
  inzwischen, sagt das Formular es und bietet „Aktuelle Fassung laden“ an (Eingaben
  gehen dabei verloren, geladen werden auch die neuen Zeiten); gespeichert wird nie
  von Zeiten aus, die man nicht gesehen hat. Ein Serientermin hat seine Zeiten aus dem
  Zeitraum der Seite und seinen Stand aus dem Termin selbst; die beiden antworten
  getrennt. Darum öffnet „Bearbeiten“ (ebenso das Neuladen) ihn erst, wenn der
  Zeitraum nach diesem Stand gelesen wurde: Bis dahin fragt die Seite den Zeitraum neu
  und sagt „Der Kalender wird neu geladen; danach öffnet sich das Formular.“; scheitert
  das, sagt sie es und öffnet nichts (erneut „Bearbeiten“ versucht es wieder).
  Antwortet der Server beim Speichern oder bei der Vorab-Rechnung mit 409
  `event.version_conflict`, lädt der Dialog die aktuelle Fassung, zeigt sie im Formular
  und sagt es; ebenso beim Antworten.
- **Eingeladene:** „Eingeladene bearbeiten“ sucht Personen und (mit KI-Zugang) Agenten
  im Verzeichnis (wer `directory.read` hat, also nicht Gäste) und nimmt Adressen mit
  optionalem Namen auf, jeweils „Erforderlich“ oder „Optional“. Die Liste wird als
  Ganzes gespeichert; an einer Serie gilt sie für alle ihre Termine. Eine Adresse
  außerhalb des Systems steht als „nicht zugestellt“ da: Von hier geht keine Einladung
  hinaus; zum Weitergeben lädt man den Termin mit „Als .ics-Datei herunterladen“ (unten
  im Dialog, siehe „Export“).
- **Aktivität:** Eine Einladung hat dort dieselben Antwortknöpfe. Vor dem
  Antworten liest die Seite den Termin; hat sich seine Zeit seit dem Eintrag geändert,
  antwortet sie nicht, sondern bittet, die neue Zeit zu prüfen. Einladungen und
  Erinnerungen nennen ihre Zeit in derselben Zone wie die Kalenderseite (der Zeitzone
  der Person) und, steht der Browser auf einer anderen, die Zone dazu
  („23.11.2026, 18:00 (Zeitzone Asia/Tokyo)“). „Öffnen“ an einer Einladung, einer Antwort
  oder einer Erinnerung öffnet den Termin an seinem Tag im Kalender (eine Erinnerung
  das Vorkommen, an das sie erinnert; die Adresse nennt ihn mit `event` und
  `occurrence`, die Seite nimmt beides heraus, sobald sie ihn geöffnet hat). Eine
  Einladung zu einer Serie öffnet deren nächsten Termin ab jetzt (auch einen einzeln
  verschobenen), bei einer beendeten Serie ihren letzten; gesucht wird unter den
  eigenen Terminen ihres Kalenders bis zu zwei Jahre voraus bzw. zurück. Findet sich
  keiner, öffnet die Serie als solche (Inhalt, Eingeladene, Antwort, ohne die Zeit
  eines einzelnen Termins), nie ihr erster Termin, den es vielleicht nicht mehr gibt.
  „Öffnen“ an „Abo pausiert“ den Kalender seines Bereichs mit dem Dialog des Abos
  (`subscription`).
- **Tastatur:** Schließt man einen Termin oder „Neuer Termin“, steht der Fokus wieder
  auf dem Knopf, der den Dialog geöffnet hat; gibt es ihn nicht mehr (der Termin ist
  verschoben oder gelöscht), auf der Überschrift des Zeitraums. Öffnet die
  Eingabetaste einen Tag des Monats (oder ein Klick auf einen Tag der Woche), steht
  der Fokus auf der Überschrift dieses Tages.
- **Der Tag, an dem die Uhr zurückgestellt wird:** Eine Uhrzeit, die die Uhr an diesem
  Tag zweimal zeigt, nennt ihre Zonenzeit („02:30 MESZ–02:30 MEZ“); in Woche und Tag
  ist ein Termin mindestens so hoch, wie er dauert. Das Formular vergleicht Beginn und
  Ende als Zeitpunkte und behält die geöffneten, solange ihre Felder sie zeigen; eine
  getippte doppelte Uhrzeit ist die erste, wie der Server sie liest.
- **Erinnerungen:** Unter dem geöffneten Termin stehen die eigenen Erinnerungen (für
  jeden Termin der eigenen Listen, auch einen nur als belegt gesehenen): bis zu drei,
  je „Zu Beginn“, 5, 10, 15 oder 30 Minuten, 1 oder 2 Stunden, 1 oder 2 Tage oder
  1 Woche vorher (eine anders gesetzte Zeit bleibt wählbar), keine doppelt;
  „Erinnerungen speichern“ schickt sie mit der gelesenen Version des Termins. Bei 409
  lädt der Dialog den Termin neu, behält die Auswahl und bittet, erneut zu speichern.
  Gilt der Termin nicht als einer der eigenen Listen (404), fehlt der Abschnitt. Beim
  Anlegen setzt der Dialog keine; es gilt der Standard des Servers.
- **Verfügbarkeit:** Wer `directory.read` hat, sieht beim Anlegen und Ändern unter den
  Feldern die Verfügbarkeit am ersten Tag des Termins in dessen Zeitzone (eine Zone,
  die der Browser nicht kennt, in der des Browsers): je Person eine Zeile von 0 bis
  24 Uhr (die Skala folgt den echten Stunden, auch an 23- und 25-Stunden-Tagen) mit
  ihren belegten Zeiten als Balken ohne Titel und dem Termin selbst umrandet, dazu
  in Worten „Frei“ oder „Belegt zur gewählten Zeit“ und, für Screenreader, die Liste
  der belegten Zeiten. Gefragt werden die Organisatorin (beim Anlegen „Du“) und die
  eingeladenen Personen und Agenten, die nicht abgesagt haben, höchstens 50; Agenten
  heißen „Agent, immer frei“, eine Person mit zu dichtem Kalender „Nicht berechenbar“,
  eine, die das Verzeichnis nicht zeigt, „Verfügbarkeit nicht bekannt“; Adressen
  außerhalb des Systems stehen darunter ohne Verfügbarkeit. Gefragt wird jeder Tag,
  den der Termin berührt (höchstens 62), und „Frei“ oder „Belegt“ steht nur, wenn die
  Antwort den ganzen Termin abdeckt und zu den Zeiten im Formular gehört (nach einer
  Änderung erst, wenn neu gefragt ist). Beim Ändern schickt der Dialog den Termin als
  `except_event`, bei einem Vorkommen einer Serie dazu dieses Vorkommen
  (`except_occurrence`): Es selbst belegt niemanden, die anderen Vorkommen der Serie
  schon, und „Zeit finden“ bietet auch seine bisherige Zeit an. Jede Abfrage zählt zur Grenze (60 in 10 Minuten): Die Seite
  fragt je Zeitraum und Personenliste einmal und behält die Antwort eine Minute; bei
  429 sagt sie es und bietet „Erneut versuchen“.
- **Zeit finden:** sucht gemeinsame freie Zeiten derselben Personen: Dauer in Minuten
  (anfangs die des Termins, sonst 60; ein Vielfaches von 5 bis 1.440, sonst sagt der
  Dialog es, ohne zu fragen), Zeitraum (anfangs 14 Tage ab dem Tag des Termins,
  höchstens 62; gesucht wird frühestens ab jetzt, auf 5 Minuten aufgerundet, und ist
  der ganze Zeitraum vorbei, sagt der Dialog es, ohne zu fragen), Arbeitszeit (anfangs 9 bis 17 Uhr) und „Auch am Wochenende“, in der
  Zone des Termins. „Suchen“ fragt jedes Mal neu (nichts aus einer früheren Suche),
  „Weitere Vorschläge“ holt die nächste Seite; wer zu dichte Kalender hat, steht als
  „Nicht berücksichtigt“ dabei. Ein gewählter Vorschlag wird Beginn und Ende des
  Termins (ein ganztägiger bekommt Uhrzeiten; beim Anlegen und bei einzelnen Terminen
  wandert eine wöchentliche Regel auf dem Wochentag des Beginns mit).

## Kalender in der Oberfläche verwalten

Was die folgenden Abschnitte über die Schnittstelle sagen, bietet die Kalenderseite so
an (nur, wofür man das Recht hat; ohne jedes Recht fehlen Menü und Knopf ganz):

- **„Kalender verwalten“** oben auf der Seite: „Neuer Kalender …“ und „Kalender
  abonnieren …“ (beide in einem Bereich, den man moderiert, `calendar.moderate`; der
  eigene persönliche Bereich zuerst, als „Mein Bereich“) und „Feeds …“ (mit
  `calendar.feed`).
- **Je Kalender** ein Menü „Aktionen für <Name>“ in der Liste: „Als .ics-Datei
  exportieren“ (ein Link auf den Export, für jede Leserin), dann mit
  `calendar.moderate` „Termine importieren …“ (nur eigene Kalender, keine Abos),
  „Abo verwalten …“ (nur Abos), „Bearbeiten …“ und „Archivieren …“ (nie ein
  Standardkalender).
- **Neuer Kalender, Bearbeiten:** Bereich, Name, eine der acht Farben (je mit Namen,
  nie nur die Farbe) und Zeitzone. Bearbeiten schickt nur, was sich gegenüber dem
  geöffneten Stand geändert hat, mit dessen Version; ein Standardkalender behält seinen
  Namen, solange das Feld leer bleibt; hat ein Standardkalender einmal einen Namen
  bekommen, lehnt der Dialog ein leeres Feld mit einem Satz ab und schickt nichts
  (die Schnittstelle kann einen Namen nicht wieder leeren). Hat jemand den Kalender
  inzwischen geändert (409), sagt der Dialog es und bietet „Aktuelle Fassung laden“:
  die Eingaben bleiben, der Dialog nennt die Felder, die der andere geändert hat,
  gespeichert wird dann auf der neuen Version, und was der andere geändert hat, wird
  nicht zurückgeschrieben. 409 `calendar.limit` („höchstens 20 Kalender“) und
  `calendar.default_kept` sind in Worten gesagt; Archivieren fragt vorher und sagt,
  dass die Termine des Kalenders für alle gelöscht werden, auch für Eingeladene (beim
  Beenden eines Abos ebenso).
- **Import:** eine `.ics`-Datei wählen, „Importieren“. Das Ergebnis nennt angelegte,
  aktualisierte und unveränderte Termine und unter „Nicht übernommen“ jeden Code in
  Worten mit seiner Zahl (ein unbekannter: „Übergangen mit dem Code <Code>.“).
  Zu groß (413), ein Import zugleich (429 `calendar.import_busy`) und zu aufwendig
  (`calendar.import_too_costly`) sind eigene Sätze. „Weitere Datei importieren“ fängt
  neu an.
- **Abonnieren:** Adresse (`webcal://` geht, der Server macht `https://` daraus),
  Bereich, Name, Farbe, Zeitzone. Danach zeigt die Seite von der Adresse **nur den
  Host**, nie die ganze Adresse. „Abo verwalten …“ zeigt den Zustand („Aktiv“,
  „Pausiert seit …“, „Noch nicht abgerufen“), den letzten gelungenen Abruf (oder „noch
  keiner“), den nächsten, gescheiterte Abrufe in Folge und den letzten Fehler in
  Worten (`subscription.http_<Status>`: „Die Adresse antwortete mit dem HTTP-Status
  <n>.“). Solange ein Abruf fällig ist, fragt der Dialog alle 5 Sekunden nach; wird
  einer erst später fällig, fragt er zu diesem Zeitpunkt wieder (höchstens eine Stunde
  voraus). Die Adresse behält die Seite nirgends, sobald ihr Dialog zu ist.
  „Jetzt abrufen“, „Pausieren“/„Fortsetzen“, „Adresse ändern“ (die neue Adresse ersetzt
  die alte ganz) und „Abo beenden …“ (fragt vorher). Ein 409 bietet „Aktuelle Fassung
  laden“. Ohne `HERD_SECRET_KEY` sagt der Dialog, dass Abos den Schlüssel der
  Installation brauchen.
- **Feeds:** „Feeds …“ listet die eigenen Feeds mit Kalender (oder „Meine Termine“),
  „Nur belegte Zeiten“, Anlage und letztem Abruf („noch nie“) und widerrufene mit
  ihrem Datum. „Neuer Feed“: Kalender (zuerst „Meine Termine“, dann die Kalender der
  eigenen Bereiche), „Nur belegte Zeiten“ und, wer eine Authenticator-App eingerichtet
  hat, deren aktueller Code (wie bei Zugangstoken). Danach zeigt der Dialog **ein
  einziges Mal** Adresse, Benutzername (die ID des Feeds; das Programm darf jeden
  Namen schicken) und das Token als Passwort, jedes mit „Kopieren“, und sagt, dass es
  nicht wieder angezeigt wird; „Fertig“ vergisst es (auch im Zwischenspeicher der
  Seite). Wer den Dialog sonst schließt (Escape, daneben klicken), wird vorher gefragt. „Feed „<Name>“ widerrufen“ fragt
  vorher. Fehlender Schlüssel, zehn Feeds und ein fehlender Code sind in Worten gesagt.
- **Verwaltung:** „Kalender-Einstellungen“ (`/admin/calendar`, `calendar.manage`)
  schaltet „Eigene Kalender verbinden“ (`sync_enabled`) und „Feeds für andere
  Kalender-Apps“ (`feeds_enabled`); gespeichert wird nur, was man selbst umgeschaltet
  hat, mit der Version. Nach einem 409 zeigt die Seite die anderen Schalter, wie sie
  jetzt stehen, und schreibt sie nicht zurück. Feeds ausschalten fragt vorher, weil es
  jeden Feed beendet (nur, wenn man sie selbst ausschaltet; scheitert das Speichern,
  steht der Grund im Dialog). Nach dem Speichern gelten die eigenen Rechte sofort
  (etwa „Feeds …“).

## Import und Export (iCalendar)

### Export

- **Ein Termin:** `GET /api/events/<id>.ics` (wer den Termin per ID abrufen darf, sonst
  404 `event.not_found`; ein Admin auf dem benannten Weg, mit Audit). Eine Serie kommt
  mit ihren Ausnahmen. Eine Ausnahme kommt immer allein, als einzelnes Vorkommen ihrer
  Serie (RFC 5545 „detached instance“): die UID der Serie (wer sie nur als „Belegt“
  sieht: ihre eigene UID für diese Serie) und `RECURRENCE-ID` in der Form der Serie,
  nie eine eigene Serie. Wer die Datei einliest, ersetzt damit nur dieses Vorkommen.
  Gedacht zum Weitergeben an Adressen außerhalb des Systems.
- **Ein Kalender:** `GET /api/calendars/<id>/export.ics` (`calendar.read`; ein Admin
  außerhalb des Bereichs auf dem benannten Weg, mit Audit). Die Datei wird gestreamt,
  Seite für Seite (200 Serien je Seite) auf einer eigenen lesenden Sitzung, die so
  lange lebt wie die Antwort; die Transaktion der Anfrage ist vor dem ersten Byte
  beendet, und jede Seite gibt ihre Verbindung zurück, sobald sie geladen ist, bevor
  ihr erstes Stück gesendet wird: Ein langsamer Empfänger hält keine Verbindung des
  Pools. Der Dateiname ist der Name des Kalenders (ein
  Standardkalender: der Name seines Bereichs).
- **Kein Zwischenspeicher:** Beide Exporte und jeder Feed antworten mit
  `Cache-Control: no-store`; kein Browser und kein Proxy behält die Datei.
- **Inhalt:** je Zone eine `VTIMEZONE` (1900–2399), `SEQUENCE` (steigt mit jeder
  Änderung von Zeit, Serie oder Status, nicht mit Titel oder Text), der Organisator von
  außen (`ORGANIZER`, nur wenn der Termin aus einer Datei mit einem stammt), die
  Adressen als `ATTENDEE` mit ihrer Antwort und die **eigenen** Erinnerungen der
  Exportierenden als `VALARM` (nie die anderer). Personen und Agenten als Eingeladene
  stehen nicht in der Datei (sie haben dort keine Adresse). `DTSTAMP` ist der Moment
  des Exports.
- **Private Termine:** Wer einen privaten Termin nur als „Belegt“ sieht, bekommt nur
  seine Zeiten, `TRANSP`, `CLASS:PRIVATE` und den Status, unter einer UID, die für sie
  gemacht ist (`<32 hex>@busy.invalid`, HMAC unter `HERD_SECRET_KEY` mit ihrer ID: bei
  jedem ihrer Exporte gleich, bei jeder anderen Person anders, nie die echte UID).
  Ohne `HERD_SECRET_KEY` gibt es diese UID nicht: Der Kalender-Export lässt solche
  Termine weg und nennt ihre Zahl im Kopf `X-Herd-Calendar-Omitted`; der Export eines
  einzelnen solchen Termins ist 503 `calendar.secret_key_missing`. Nie eine Kopie mit
  Inhalt. Eine Ausnahme, die sie gar nicht sieht, fehlt wie ein gelöschter Termin
  (`EXDATE`). Die Organisatorin und Eingeladene sehen den Termin voll.
- **Admins:** Zeigt der Kalender-Export einem Admin private Termine anderer kraft
  Admin-Recht voll, steht jeder davon im Audit (`calendar.private_read`, einmal je
  Admin, Termin und Tag), bevor das erste Byte gesendet wird. Ein privater Termin, der
  erst während des Streamens dazukam, geht an ihn nur als „Belegt“.

### Import

`POST /api/calendars/<id>/import` mit der `.ics`-Datei als Rumpf (`Content-Type:
text/calendar`), Recht `calendar.moderate`. Die Antwort zählt `created`, `updated`,
`unchanged` und unter `skipped` je Code, was nicht übernommen wurde (einmal je Termin,
Ausnahme oder Wert). Ein Import ist eine Transaktion; jeder Termin darin hat einen
Sicherungspunkt, ein abgelehnter hinterlässt nichts, die anderen bleiben.

- **Grenzen:** höchstens `HERD_CALENDAR_IMPORT_MAX_BYTES` (Standard 5 MiB, 1 KiB bis
  100 MiB; darüber 413 `calendar.import_too_large`) und 5.000 Termine (der Rest:
  `ical.over_limit`). Die Datei wird erst nach der Rechteprüfung angenommen; während sie
  ankommt, geprüft (`HERD_CLAMAV_ADDRESS`, ein Fund 422 `attachment.rejected_by_scan`)
  und gelesen wird, hält die Anfrage keine Datenbankverbindung.
- **Lesen in einem Kindprozess:** Die Datei wird in einem eigenen Prozess gelesen,
  höchstens zwei zugleich je API-Prozess (bis zu vier weitere warten, jede höchstens
  10 Sekunden), mit gezählter Arbeit und zusätzlich unter
  einer CPU-Grenze von `HERD_CALENDAR_PARSE_CPU_SECONDS` (Standard 20, 1 bis 300) und
  1 GiB Speicher; der Prozess bekommt keine Umgebungsvariablen außer `PATH` und
  `LC_ALL`. Überschreitet er sie oder bricht er ab, ist der Import 422
  `calendar.import_too_costly` und schreibt nichts.
- **Schreiben, eins nach dem anderen:** Je API-Prozess schreibt höchstens ein Import
  zugleich (bis zu vier weitere warten, jeder höchstens 10 Sekunden, ohne
  Datenbankverbindung). Wer keinen Platz bekommt, erhält 429 `calendar.import_busy`
  mit `Retry-After: 5`, und nichts wird geschrieben. Die Prüfungen jedes Termins
  laufen in einem Hilfsthread; zwischen zwei Terminen wartet der Import auf die
  Datenbank, sodass der Prozess derweil andere Anfragen bedient.
- **Einstellungen:** beide nur für die API, mit Standard (in beiden Compose-Dateien;
  im Chart `calendar.importMaxBytes` und `calendar.parseCpuSeconds`). Ein Ingress oder
  Proxy davor muss Rümpfe dieser Größe auf `/api/calendars/*/import` annehmen.
- **Dauer:** Ein Import schreibt rund 10 ms je Termin (gemessen: 5.000 einfache Termine
  in etwa 50 Sekunden, mit Eingeladenen und Ausnahmen länger; auch eine Datei, die
  nichts ändert, braucht so lange). Ein Proxy mit 60 Sekunden Lesezeit (die Vorgabe von
  nginx) bricht einen großen Import ab, und er wird ganz zurückgerollt. Für
  `/api/calendars/*/import` darum die Lesezeit des Proxys erhöhen, etwa
  `proxy_read_timeout 300s;` (Ingress: `nginx.ingress.kubernetes.io/proxy-read-timeout`).
- **Abgleich über die UID:** Eine Serie mit der UID der Datei wird überschrieben
  (Inhalt, Zeiten, Ausnahmen, Adressen, die eigenen Erinnerungen), es sei denn, die
  Importierende sieht sie und jede ihrer Ausnahmen nicht voll (`ical.private_untouched`,
  nie überschrieben) oder die Datei änderte die Sichtbarkeit eines Termins, den sie
  weder organisiert noch verwaltet (`ical.visibility_organiser_only`). Eine Datei, die
  nichts ändert, zählt als `unchanged`. Jede andere UID, auch die eines gelöschten
  Termins, wird ein neuer Termin, organisiert von der Importierenden; der Organisator
  der Datei bleibt als `organizer_email` erhalten (im Termin zu sehen, beim Export
  wieder `ORGANIZER`; auch Ausnahmen und abgespaltene Teile einer solchen Serie
  behalten ihn).
- **Zeiten in UTC (`…Z`):** Ein einzelner Termin, dessen Beginn die Datei in UTC
  schreibt, bekommt beim Anlegen die Zeitzone des Kalenders und behält den Zeitpunkt
  der Datei, auch in der zweiten Stunde einer Zeitumstellung, die die Uhr doppelt
  zeigt (sonst käme so ein Termin eine Stunde früher zurück). Überschreibt er einen
  gespeicherten Termin mit Uhrzeit (auch eine Ausnahme), behält dieser seine Zeitzone:
  bei gleichen Zeitpunkten ändert sich nichts, sonst nur die Zeitpunkte. Wer den Export
  eines Kalenders wieder importiert, ändert darum nichts (keine neue Version, keine
  höhere `SEQUENCE`, keine zurückgesetzten Antworten), auch bei Terminen in UTC.
- **Einzelne Vorkommen ohne Serie:** Steht in der Datei ein Vorkommen
  (`RECURRENCE-ID`) ohne seine Serie, etwa der Export einer Ausnahme oder eine
  Einladung zu einem Vorkommen, wird es die Ausnahme dieses Vorkommens der
  gespeicherten Serie mit derselben UID im Kalender; die Serie selbst bleibt, wie sie
  ist. Gibt es die Serie im Kalender nicht: `ical.override_orphaned`; nennt die Datei
  ein Vorkommen, das die Serie nicht hat (oder gelöscht hat):
  `ical.override_unmatched`; sieht die Importierende die Serie nicht voll, heißt es
  vorher schon `ical.private_untouched`, gleich welches Vorkommen die Datei nennt. Es
  gelten dieselben Regeln wie für Ausnahmen in einer Serie (volle Sicht,
  Sichtbarkeit, Zeitprüfung, Erinnerungen).
- **Ausnahmen aus der Datei** übernehmen beim Anlegen die Eingeladenen, Antworten und
  Erinnerungen ihrer Serie wie eine in der App angelegte; liegt sie zu einer anderen
  Zeit als das Vorkommen, das sie ersetzt, gehen die Antworten zurück auf „offen“ und
  die Eingeladenen erfahren es (wie beim Ändern „nur dieser Termin“); von einer
  abgesagten erfahren sie ebenso; eine neue private Ausnahme
  (`CLASS:PRIVATE`) einer Serie, die es nicht ist, legt nur die Organisatorin oder ein
  Admin an (sonst `ical.visibility_organiser_only`).
- **Was übernommen wird:** `ATTENDEE` werden Adressen (nie zugestellt, `not_sent`;
  mehr als 100 oder zu lange Adressen: `ical.attendee_dropped`; Groß- und
  Kleinschreibung zählt wie in der Datenbank, `lower()`), `VALARM` ersetzen die
  Erinnerungen der importierenden Person an diesem Termin (nicht für Agenten); ein
  Termin ohne `VALARM` lässt ihre Erinnerungen daran, wie sie sind (Dateien von
  außen haben selten welche), `SEQUENCE` der Datei
  (bei einem neuen Termin wie in der Datei, sonst mindestens eins mehr als gespeichert,
  wenn sich die Zeit ändert). Jeder Termin geht durch dieselben Prüfungen wie beim
  Anlegen (Zeiten, Regel, Überlappung); was sie ablehnen, zählt als `ical.too_long`,
  `ical.series_overlaps`, ein Regel-Code oder `ical.event_refused`. Weist die
  Datenbank einen Termin ab (eine Bedingung, die die Prüfungen nicht kennen), fällt nur
  er weg (`ical.event_rejected`); jeder andere Datenbankfehler lässt den ganzen Import
  scheitern. Für jeden Code gibt es einen Text auf Deutsch und Englisch
  (`calendars.importSkipped`).
- **Arbeit:** Was die Prüfungen aller Termine einer Datei durchgehen, wird gezählt
  (rund eine Million Schritte je Sekunde, 10 Millionen je Import); ist das verbraucht,
  sind der Termin und alle späteren `ical.over_budget`. Ein Termin, dessen Zeiten
  gespeichert schon so stehen, kostet nur seine Zeile und wird nicht erneut geprüft;
  eine endlose Regel mit höchstens einem Vorkommen je Zeitraum (wöchentlich an einem
  Tag, jährlich an einem Datum) prüft nur ihre ersten zwei Vorkommen. So passen 5.000
  endlose Wochen- oder Jahresserien (Geburtstage) in einen Import, auch wiederholt.
- **Audit:** `calendar.imported` (Ziel der Kalender, dazu nur die Zahlen); der Zugriff
  eines Admins auf einen fremden Bereich steht einmal je Import im Audit. Trifft die
  UID einen privaten Termin, den ein Admin nur kraft Admin-Recht voll sieht, hat der
  Import ihn gelesen (schon `unchanged` verrät, dass die Datei ihm gleicht):
  `calendar.private_read`, auch wenn der Termin danach abgelehnt wird; ein
  Überschreiben zusätzlich `calendar.admin_write` mit der Art `import`.
- **Zählt:** zur Schreibgrenze und zur Upload-Grenze je Person
  (`HERD_UPLOAD_RATE_PER_MINUTE`).

## Feeds (Abruf aus anderen Kalenderprogrammen)

Ein Feed ist eine eigene Adresse, unter der ein Kalenderprogramm (Thunderbird, Apple
Kalender, Nextcloud) die eigenen Termine regelmäßig als `.ics` abholt. Google Kalender
und Outlook können das nicht: Sie abonnieren nur Adressen ohne Anmeldung, also mit
einem Geheimnis in der Adresse, und das lässt das System nicht zu (Frage J2).

- **Schalter:** Feeds gibt es nur, solange ein Admin sie eingeschaltet hat
  (`PUT /api/admin/calendar-settings` mit `feeds_enabled`, Recht `calendar.manage`;
  Standard aus, weil Daten das Haus verlassen; jedes Umschalten steht im Audit als
  `calendar.settings_set`). Dann hat jede aktive Person außer Gästen das Recht
  `calendar.feed`. **Ausschalten beendet jeden Feed** der Organisation (wie ein
  Widerruf, einmal im Audit als `calendar_feed.ended` mit der Anzahl): Schaltet ein
  Admin die Feeds wieder ein, kommt kein altes Token zurück, auch kein durchgesickertes;
  jede Person legt neue an. Wer während des Ausschaltens gerade einen Feed anlegt,
  bekommt 403 statt eines Feeds, der übrig bliebe.
- **Anlegen:** `POST /api/calendar/feeds` mit `calendar_id` (ein Kalender eines
  Bereichs, in dem man Mitglied ist, sonst 404 `calendar.not_found`, auch für Admins)
  oder ohne (`null`: **„Meine Termine“**, alle Termine, die man organisiert oder zu denen
  man eingeladen ist, über alle Kalender), dazu wahlweise `busy_only` (nur
  Belegt-Zeiten). Wer TOTP eingeschaltet hat, gibt den aktuellen Code mit
  (`second_factor_code`; ohne 403 `auth.second_factor_required`, falsch 422
  `auth.second_factor_invalid`), wie bei einem Zugangstoken. Höchstens **10 Feeds je
  Person** (widerrufene zählen nicht; darüber 409 `calendar.feed_limit`). Ein
  Busy-only-Feed braucht `HERD_SECRET_KEY` (sonst 503 `calendar.secret_key_missing`).
  Die Antwort enthält einmal das Token (`secret`, beginnt mit `herd_cal_`); gespeichert
  ist nur sein SHA-256, niemand kann es später noch einmal anzeigen.
- **Abrufen:** `GET /api/calendar/feeds/<id>.ics` mit **HTTP Basic**: das Token als
  Passwort, der Benutzername ist beliebig. Die Adresse enthält kein Geheimnis. Der
  Abruf braucht keine Sitzung und keinen CSRF-Kopf, zählt nicht zur Schreibgrenze und
  antwortet im Wartungsmodus 503 wie jede Anfrage an `/api`. **Jede Ablehnung ist
  gleich:** falsches oder fehlendes Token, unbekannte oder ungültige ID, widerrufener
  Feed, deaktivierte Person, Schalter aus und gesperrter Feed antworten 401 mit
  `WWW-Authenticate: Basic realm="calendar"` und ohne Körper. Falsche Token zählen je
  Feed und Absenderadresse (IPv6 je /64) mit der Grenze der Anmeldung je Konto
  (`HERD_LOGIN_RATE_LIMIT_PER_MINUTE`, je Minute) und je Absenderadresse allein mit
  ihrer Grenze je Adresse (`HERD_LOGIN_IP_RATE_LIMIT_PER_MINUTE`, je Minute); wer eine
  erreicht, ist für diesen Feed (bzw. für alle Feeds) von dieser Adresse aus eine Minute
  gesperrt, auch mit dem richtigen Token. Wer bei jedem Versuch eine andere ID nimmt,
  entgeht der Grenze also nicht; ein paar veraltete Abrufe hinter derselben Adresse
  (etwa nach dem Aus- und Einschalten der Feeds) sperren deren übrige Feeds aber nicht.
  Andere Adressen bleiben frei. Mit dem richtigen Token sind **30 Abrufe je
  Feed in 10 Minuten** erlaubt; darüber antwortet er 429 mit `Retry-After` (Sekunden bis
  zum nächsten erlaubten Abruf) und ohne Körper. Ein Kalenderprogramm fragt alle paar
  Minuten, auch mehrere Geräte an einem Feed bleiben weit darunter; die Grenze trifft nur
  einen Abruf in einer Schleife. Sie wird erst nach dem richtigen Token geprüft, ein
  falsches Token bleibt 401. `last_used_at` nennt die Minute des letzten Abrufs.
- **Was ein Feed zeigt:** bei jedem Abruf, was die Person gerade sehen darf, nach der
  Listenregel (nie kraft Admin-Recht, auch nicht für Admins): der Kalender eines Feeds
  mit den Terminen, die sie als Mitglied liest oder zu denen sie eingeladen ist; tritt
  sie aus dem Bereich aus, ist der Feed leer (und ohne Namen). **Archivieren eines
  Kalenders beendet seine Feeds**, auch das Entfernen eines Abos, das seinen Kalender
  archiviert (einmal im Audit als `calendar_feed.ended`, Grund `calendar_archived`, mit
  der Anzahl); ein Feed, der gerade dafür angelegt wird,
  bekommt 404. Private Termine anderer stehen nur als „Belegt“ darin (Zeiten,
  `TRANSP`, `CLASS:PRIVATE`, Status), unter einer UID, die für diesen Feed gemacht ist
  (`<32 hex>@busy.invalid`, HMAC unter `HERD_SECRET_KEY` mit der ID des Feeds: bei
  jedem Abruf gleich, in jedem anderen Feed und im Export anders). Ein Busy-only-Feed
  schreibt jeden Termin so. Ohne `HERD_SECRET_KEY` fehlen solche Termine, nie mit
  Inhalt; fällt der Schlüssel nach dem Anlegen weg, antwortet ein Busy-only-Feed (nach
  dem richtigen Token) 503 `calendar.secret_key_missing`, damit Programme ihre letzte
  Fassung behalten, statt alle Belegt-Zeiten zu verlieren. Sonst steht ein Termin wie im Export darin (Zeitzonen, `SEQUENCE`, Adressen,
  die eigenen Erinnerungen als `VALARM`). Ein Vorkommen, zu dem man allein eingeladen
  ist, steht als dieses eine Vorkommen darin (UID der Serie, `RECURRENCE-ID`).
  Gelöschte Termine stehen 30 Tage lang mit `STATUS:CANCELLED` und nur ihren Zeiten
  darin, damit Programme sie entfernen; jede UID steht einmal in der Datei.
- **Gestreamt** wie der Export eines Kalenders (200 Serien je Seite, eine eigene
  lesende Sitzung, keine Verbindung offen, während der Empfänger liest).
- **Liste und Widerruf:** `GET /api/calendar/feeds` (die eigenen, neueste zuerst,
  widerrufene noch 30 Tage) und `DELETE /api/calendar/feeds/<id>` (einmal wirksam,
  danach ohne Wirkung; fremde Feeds 404 `calendar.feed_not_found`). Beides geht auch,
  wenn der Schalter aus ist. **Deaktiviert ein Admin eine Person oder macht er sie
  zum Gast, sind ihre Feeds beendet**; nach dem Reaktivieren (oder mit ihrer alten
  Rolle) legt sie neue an. Anlegen und Widerrufen stehen
  im Audit (`calendar_feed.created` mit Kalender und `busy_only`, `calendar_feed.revoked`;
  nie das Token oder sein Hash) und zählen zur Schreibgrenze; was eine Deaktivierung
  oder das Ausschalten beendet, steht einmal als `calendar_feed.ended` darin (Grund
  `user_deactivated`, `role_guest`, `feeds_disabled` oder `calendar_archived`, Anzahl, bei einer Person die
  IDs der Feeds).

## Abos (iCalendar-Adressen)

Ein Abo ist ein Kalender eines Bereichs, den der Worker aus einer `.ics`-Adresse füllt
(Feiertage, ein Vereinskalender, der Kalender eines Partners). Anlegen, ändern,
pausieren und beenden darf, wer `calendar.moderate` im Bereich hat (Moderatoren und
Admins); lesen dürfen ihn alle, die den Bereich lesen.

- **Anlegen:** `POST /api/spaces/<id>/calendar-subscriptions` mit `url`, `name` und
  optional `color` und `time_zone`. Das legt einen Kalender der Art `subscription` an
  (`kind` in der Kalenderliste; er zählt zu den 20 des Bereichs) und das Abo, das
  sofort fällig ist. Die Adresse wird geprüft: `webcal://` wird `https://`, sonst nur
  `https` (422 `subscription.url_not_https`), kein Benutzerteil
  (`subscription.url_credentials`), keine private, lokale oder Link-lokale Adresse
  (`subscription.url_private`, außer der Betrieb erlaubt den Host in
  `HERD_CALENDAR_ALLOWED_HOSTS`), höchstens 2.048 Zeichen ohne Leer- und Steuerzeichen
  (`subscription.url_invalid`).
- **Die Adresse ist geheim:** Sie trägt oft einen Schlüssel. Gespeichert wird sie
  verschlüsselt (`enc:` unter `HERD_SECRET_KEY`; ohne Schlüssel 422
  `secrets.key_missing`) und mit `scripts/rotate_secrets.py` neu verschlüsselt. Keine
  Antwort, kein Log und kein Audit nennt sie; gezeigt wird nur ihr Host (`host`).
- **Lesen:** `GET /api/spaces/<id>/calendar-subscriptions` (seitenweise) und
  `GET /api/calendar-subscriptions/<id>`: `host`, `fetched_at` (letzter gelungener
  Abruf), `next_fetch_at`, `failures` (Fehlschläge in Folge), `last_code` (warum der
  letzte scheiterte), `paused_at`, `version`. Wer nicht moderiert, bekommt 403
  `auth.permission_denied`; wer den Bereich nicht sieht, 404 `subscription.not_found`.
- **Ändern:** `PATCH /api/calendar-subscriptions/<id>` mit `version` (sonst 409
  `subscription.version_conflict`) und `url` und/oder `paused`. Eine neue Adresse wird
  sofort abgerufen (ETag und Fehlschläge vergessen); `paused: false` setzt fort, ebenso
  sofort. `POST /api/calendar-subscriptions/<id>/fetch` macht es sofort fällig (und
  setzt ein pausiertes fort). Alle drei geben auch die Leihe eines Workers frei, der
  mitten in einer Runde stehen blieb (Neustart, Rollout); ein Abruf, der noch läuft,
  schreibt dann nichts mehr (Review M10c-B-1). `DELETE …?version=` beendet das Abo und
  archiviert seinen Kalender (für alle weg und geleert, wie jeder archivierte Kalender:
  kein gespiegelter Termin bleibt).
- **Nur lesbar:** In einen Abo-Kalender schreibt niemand außer dem Abo, auch kein
  Admin: Anlegen, Ändern, Löschen, Einladen und Importieren antworten 409
  `calendar.read_only`. Eigene Erinnerungen an seine Termine setzt jede Person wie
  sonst.
- **Wer die Termine organisiert:** das System (`organizer.type` `system`). Darum macht
  ein Abo-Termin niemanden belegt (Verfügbarkeit, Terminsuche), erinnert niemanden ohne
  eigene Erinnerung und meldet niemandem eine Einladung.
- **Private Termine der Datei** (`CLASS:PRIVATE`) werden privat gespeichert, mit dem
  System als Organisator: Alle, auch die Moderatoren des Abos, sehen sie nur als
  „Belegt“ (Zeiten ohne Inhalt); den Inhalt sieht nur ein Admin auf dem benannten Weg,
  und das steht im Audit (`calendar.private_read`). Ein abonnierter persönlicher
  Kalender zeigt seine privaten Termine also als Blöcke.
- **Der Kalender spiegelt die Datei:** Jeder Abruf geht durch denselben Weg wie ein
  Import (nach UID abgeglichen, dieselben Grenzen, Kindprozess und Arbeitsbudget). Ein
  Termin, dessen UID die Datei nicht mehr enthält, wird ganz gelöscht, ohne Grabstein:
  mit seinen Ausnahmen, Adressen, Erinnerungen und deren Benachrichtigungen. Feeds
  führen ihn danach einfach nicht mehr (kein `STATUS:CANCELLED`). So häuft eine Quelle,
  die ihren Terminen bei jedem Abruf neue UIDs gibt, nichts an. Ebenso wird eine
  Ausnahme ganz gelöscht, die die Datei nicht mehr nennt (die Serie bleibt), und eine
  Serie, der kein Vorkommen mehr bleibt: Auch eine Quelle, die bei jedem Abruf andere
  Vorkommen verlegt, häuft keine Grabsteine an. Ein Termin, den die
  Datei noch enthält, der aber ausgelassen wurde (eine nicht unterstützte Regel, eine
  unbekannte Zeitzone, über 5.000 Termine, über dem Budget, beim Schreiben
  abgelehnt; auch einzelne Vorkommen ohne ihre Serie, die alle ausgelassen wurden),
  behält seine gespeicherte Fassung. Fehlt einem Termin der Datei die lesbare UID,
  wird bei diesem Abruf gar nichts gelöscht; eine kaputte Zeile in einem Termin mit
  UID hält das Löschen nicht auf.
  Eine Antwort, die gar kein Kalender ist (eine HTML-Fehlerseite), ändert nichts
  (`subscription.not_calendar`). Ein Kalender ohne Termine leert das Abo erst, wenn
  schon die Antwort davor leer war: Die erste leere Antwort ändert nichts (Ergebnis
  `unchanged`), damit eine leere Fehlerantwort eines Servers nicht auf einen Schlag
  alle Termine und die Erinnerungen der Leute löscht. Ein Abruf steht
  nicht im Audit (er läuft stündlich); Anlegen, Ändern und Beenden stehen dort
  (`calendar.subscribed`, `calendar.subscription_changed` mit den Feldnamen,
  `calendar.unsubscribed`; nur IDs).

### Der Abruf im Worker

Der Worker ruft Abos in einer eigenen Schleife ab (`worker/calendar_fetch.py`), nie in
der Fälligkeitsschleife: Ein Host, der nicht antwortet, hält keine Erinnerung und keine
Automation auf.

- **Wann:** alle `HERD_CALENDAR_SUBSCRIPTION_MINUTES` (Standard 60, 15 bis 1.440) nach
  dem letzten gelungenen Abruf. Eine Runde nimmt höchstens zwei fällige Abos
  (`FOR UPDATE SKIP LOCKED`, geliehen für 10 Minuten): Zwei Worker rufen nie dasselbe
  Abo zugleich ab, und das Abo eines abgestürzten Workers nimmt nach Ablauf der Leihe
  ein anderer. Während der Wartung ruht die Schleife.
- **Wie:** über den Ausgangswächter (`core/egress.py`: nur öffentliche Adressen, außer
  `HERD_CALENDAR_ALLOWED_HOSTS`; sonst über `HERD_AI_EGRESS_PROXY`, wenn gesetzt), mit
  `If-None-Match` (304: nichts wird gelesen; einer Weiterleitung auf einen anderen
  Host wird kein ETag mitgegeben, und dessen ETag wird nicht behalten), als
  `User-Agent: to-herd-cats-ai/<Version>`, höchstens drei Weiterleitungen (jede neu geprüft,
  nur https), 30 Sekunden je Schritt und 90 Sekunden insgesamt. Die Antwort darf
  gepackt wie entpackt höchstens `HERD_CALENDAR_IMPORT_MAX_BYTES` groß sein; Daten
  hinter dem Ende eines gzip- oder deflate-Stroms und ein abgeschnittener Strom sind
  `subscription.encoding` (das Lesen endet sofort). Gelesen wird sie
  im Kindprozess unter `HERD_CALENDAR_PARSE_CPU_SECONDS`, geschrieben hinter derselben
  Schreibschranke wie Importe. Während der Host antwortet und die Datei gelesen wird,
  ist keine Transaktion offen und keine Datenbankverbindung belegt.
- **Fehlschläge** werden als Code gespeichert, nie als Text der Antwort
  (`subscription.http_<Status>`, `.timeout`, `.unreachable`, `.tls`, `.blocked`,
  `.too_large`, `.encoding`, `.too_many_redirects`, `.redirect_invalid`,
  `.not_calendar`, `.secret_unavailable`, `.error`, `calendar.import_too_costly`). Der
  nächste Versuch folgt nach 5, 10, 20, 40 Minuten (höchstens nach dem Abstand). Der
  fünfte Fehlschlag in Folge pausiert das Abo und meldet es den Moderatoren des
  Bereichs in der Aktivität (Grund `calendar_paused`; mit dem Host, nie der
  Adresse). Fortsetzen (`paused: false` oder „Jetzt abrufen“) vergisst die Fehlschläge.
  Ein Ausfall des Hosts von etwa 75 Minuten (5 + 10 + 20 + 40) pausiert ein Abo also,
  bis ein Moderator es fortsetzt.
- **Der ETag** bleibt nur, wenn die Datei ganz geschrieben wurde. Wurde ein Termin
  ausgelassen (oder war die Antwort die erste leere), wird er verworfen, und der
  nächste Abruf liest die Datei wieder ganz. Ebenso nach einer neuen Zeitzone des
  Kalenders (schwebende Zeiten der Datei wurden in der alten gelesen).
- **Dieselbe Antwort noch einmal:** Viele Server senden keinen ETag. Darum merkt sich
  das Abo wie den ETag den SHA-256 der zuletzt ganz geschriebenen Antwort; ist die
  nächste Antwort Byte für Byte dieselbe, wird sie weder gelesen noch geschrieben
  (Ergebnis `unchanged`). Eine neue Adresse, eine neue Zeitzone und ein Abruf, der
  einen Termin ausließ, vergessen ihn.
- **Ändert ein Moderator das Abo während eines Abrufs** (neue Adresse, Pause, eine neue
  Zeitzone des Kalenders), wird das Ergebnis dieses Abrufs verworfen. Ebenso schreibt
  ein Abruf nichts, wenn die Wartung währenddessen begann; seine Leihe läuft dann ab.
  Ändern, Archivieren oder Beenden während ein Abruf gerade schreibt, wartet, bis er
  fertig ist (erst der Kalender, dann das Abo, auf jedem Weg), und scheitert nicht.
- **Den Kalender archivieren** (`DELETE /api/calendars/<id>`) beendet sein Abo in
  derselben Transaktion (die Adresse wird gelöscht; `calendar.unsubscribed`) und löscht
  seine gespiegelten Termine.
- **Metrik:** `herd_calendar_subscription_fetches_total{outcome}` mit `fetched`,
  `not_modified`, `unchanged` (die erste leere Antwort oder dieselbe Antwort wie
  zuletzt), `failed`, `paused` und `busy`
  (die Schreibschranke war voll; das Abo kommt eine Minute später wieder).
- **Netz:** Mit `networkPolicy.enabled` (Chart) muss `networkPolicy.aiEgress` dem Worker
  die Adressen der Abos (oder den Proxy) erlauben.

## Was Admins sehen und was im Audit steht

- **Listen gelten für alle gleich, auch für Admins:** `/api/calendars` enthält nur
  Kalender der Bereiche, in denen man Mitglied ist (offene Bereiche über die Rolle).
- **Fremde Bereiche nur auf dem benannten Weg:** `GET /api/spaces/<id>/calendars`, der
  Abruf, das Ändern oder Archivieren eines Kalenders per ID. Öffnet ein Admin so einen
  Team- oder persönlichen Bereich, in dem er nicht Mitglied ist, steht das im Audit
  (`admin.access`, einmal je Admin, Bereich und Tag). Legt ein Admin im persönlichen
  Bereich einer Person einen Kalender an, entsteht dabei auch ihr „Mein Kalender“.
- **Termine ebenso:** Das Fenster ohne `space_id`, die Suche und „Meine Termine“
  enthalten nur Termine von Bereichen, in denen man Mitglied ist, und eigene. Fremde
  Termine sieht ein Admin über das Fenster mit `space_id=<Bereich>` oder den Abruf
  eines Termins per ID; nur dort sieht er auch den Inhalt privater Termine (E4), und
  das Öffnen eines fremden Team- oder persönlichen Bereichs steht im Audit.
- **In verknüpften Kalendern schreibt nur ihre Person** (Modulprüfung M10b, A-4): Ein
  Admin liest einen verknüpften Kalender einer Person auf dem benannten Weg, schreibt
  dort aber nichts, weder Termine noch Eingeladene (409 `calendar.read_only` mit
  `details.reason` `linked_elsewhere`): jeder Termin dort ginge als ihrer an ihren
  Anbieter, und Google lüde seine Adressen in ihrem Namen ein. Die Antwort sagt ihm
  nichts über die Verbindung selbst, weder ihre Art noch ihren Zustand (Nachprüfung
  RC-M10b-4).
- **Private Termine kraft Admin-Recht stehen immer im Audit:** Zeigt der Einzelabruf
  oder das Fenster mit `space_id=` einem Admin den Inhalt eines privaten Termins, den er
  ohne Admin-Recht nur als „Belegt“ sähe, entsteht `calendar.private_read` (Ziel der
  Termin, dazu nur die IDs von Bereich und Kalender; einmal je Admin, Termin und Tag).
  Das gilt auch, wenn er Mitglied des Bereichs ist oder der Bereich offen ist. Eigene
  Rechte (Organisatorin, gewöhnliche Leser) schreiben nie einen Eintrag.
- **Abgelehnte Änderungen behalten das Audit:** Wird die Änderung eines Admins in einem
  fremden Bereich abgelehnt (403, 409, 422, auch bei Kalendern, Tickets und Sprints)
  oder scheitert die Anfrage sonst, rollt sie zurück; ihr `admin.access`-Eintrag (und
  ein `calendar.private_read`) wird danach in einer eigenen kurzen Transaktion noch
  einmal geschrieben, denn der Blick in den Bereich hat stattgefunden. Die Dienste
  selbst schreiben nie fest; ein Aufrufer außerhalb einer Anfrage (Import,
  Agentenschritt) ruft dafür nach seinem Zurückrollen `audit.kept.write` auf.
- **Schreiben kraft Admin-Recht steht immer im Audit:** Ändert oder löscht ein Admin
  einen Termin, den er ohne Admin-Recht nicht schreiben dürfte (einen privaten Termin
  eines anderen, oder ohne Autorenrecht im Bereich), entsteht je Schreibvorgang
  `calendar.admin_write` (Ziel der Termin; dazu die IDs von Bereich und Kalender, die
  Art `update`/`delete`, `scope` und die Namen der geänderten Spalten, nie ihre Werte).
  Das gilt auch, wenn erst eine Ausnahme, die die Änderung der Serie mitschreibt, nur
  kraft Admin-Recht sichtbar ist. Eine Änderung, die nichts ändert, schreibt keinen
  Eintrag.
- **Die Schalter für den Abgleich und die Feeds** (`PUT /api/admin/calendar-settings`,
  Recht `calendar.manage`; ein ausgelassener Schalter bleibt) stehen im Audit
  (`calendar.settings_set`), wenn sie sich ändern; das Ausschalten der Feeds beendet
  alle Feeds (`calendar_feed.ended` mit der Anzahl).
- **Feeds von Admins** enthalten nur, was ihre Listen enthalten: keine Kalender fremder
  Bereiche, private Termine anderer nur als „Belegt“.
- **Verbundene Kalender** (Task 13c) sind ganz die der Person: Konten, Verbindungen
  und Konflikte anderer antworten auch Admins 404 wie eine unbekannte ID. Die
  Übersicht der Verwaltung (`GET /api/admin/calendar/accounts`) zeigt nur Zustand,
  Codes und Zahlen. Im Audit: `calendar.account_connected`,
  `calendar.account_disconnected`, `calendar.copy_target_set`, `calendar.linked`,
  `calendar.link_changed`,
  `calendar.unlinked`, `calendar.sync_paused`/`calendar.sync_resumed` (mit der
  Anzahl), dazu `connector.created`/`connector.secret_set` des Zugangs, nur mit IDs,
  Anbieter, Modus und Zahlen.
- **Weitere Einträge im Audit**, alle nur mit IDs, Zahlen, Feldnamen und Codes, nie
  mit Titeln, Adressen oder Passwörtern:
  - Import: `calendar.imported` (Ziel der Kalender, dazu nur die Zahlen des Imports);
  - Feeds: `calendar_feed.created` (Kalender oder „Meine Termine“, `busy_only`),
    `calendar_feed.revoked`, `calendar_feed.ended` (ohne die Person beendet: Schalter
    aus, Person deaktiviert oder Gast, Kalender archiviert; mit Grund und Anzahl);
  - Abos: `calendar.subscribed`, `calendar.subscription_changed` (die Namen der
    geänderten Felder), `calendar.unsubscribed`; die Adresse eines Abos steht nie im
    Audit, nur ihr Host in der Oberfläche;
  - verbundene Konten: `calendar.account_paused`/`calendar.account_resumed` (die
    eigene Pause der Person) und `calendar.account_identity_relearned` (die Kennung
    eines Kontos wurde unter einem neuen Schlüssel neu gelernt, etwa nach einer
    Wiederherstellung ohne den alten `HERD_SECRET_KEY`).
- **In einen verknüpften Kalender schreibt nur seine Person** (M10b-A-4): Was dort
  entsteht, geht unter ihrem Namen zu ihrem Anbieter (bei Google mit Einladungen an
  die Eingeladenen). Darum lehnt ein Kalender der Art `external` jede Änderung an
  Terminen und Eingeladenen von allen anderen ab, auch von einem Admin auf dem
  benannten Weg: 409 `calendar.read_only`. Ein Admin sieht ihre Termine dort weiter
  (mit Audit, siehe oben); eigene Erinnerungen bleiben jedem erlaubt.

## Schreibgrenze

Anlegen, Ändern und Archivieren eines Kalenders, das Anlegen, Ändern (auch mit
`dry_run`) und Löschen eines Termins, das Speichern der Eingeladenen, eine Antwort auf
eine Einladung, das Speichern der eigenen Erinnerungen, ein Import (er zählt zudem zur
Grenze für Hochladen, `HERD_UPLOAD_RATE_PER_MINUTE`), das Anlegen und Widerrufen eines
Feeds, jede Änderung an einem Abo (auch „Jetzt abrufen“) und an verbundenen Kalendern
(Verbinden, neues Passwort, „Jetzt abgleichen“, Verbinden und Lösen eines Kalenders,
Modus, Trennen, einen Konflikt verwerfen, die Kalender-Apps der Verwaltung) zählen zur
Schreibgrenze
je Person (`HERD_WRITE_RATE_PER_MINUTE`, darüber 429 `rate.limited` mit `Retry-After`;
siehe [`SICHERHEIT.md`](SICHERHEIT.md)), wie Seiten und Nachrichten. Lesen zählt nicht,
auch nicht die Abfragen von Verfügbarkeit und freien Zeiten (sie haben ihre eigene
Grenze, siehe „Verfügbarkeit und Terminsuche“); der Schalter für Abgleich und Feeds als
Einstellung der Verwaltung zählt auch nicht.

## Zugänge zu externen Kalendern (Grundlage)

Ein verbundener externer Kalender (ab Task 13c) nutzt die Konnektoren und OAuth-Apps
aus M8 mit dem Zweck `calendar` (`connectors/purposes.py`): Der Zugang gehört der
Person (persönlich, nie geteilt, nie an einem MCP-Server), verbinden darf, wer
`calendar.sync` hat (kein `ai.use` nötig: der Kalender geht ohne KI), die Google-App
verwaltet, wer `calendar.manage` hat. Die Rückleitungsadresse beim Anbieter ist die der
App (`/api/ai/oauth/<id>/callback`); danach geht der Browser auf
`/calendar/accounts?status=…`. Die Anfrage an Google trägt `access_type=offline` und
`prompt=consent` aus dem Zweck. Ein Zugang wird nur für seinen Zweck benutzt; ändert
sich ein Endpunkt einer Kalender-App, verlieren ihre Zugänge ihre Tokens (beim alten
Anbieter widerrufen), bleiben aber mit ihren Konten bestehen (siehe „Verbundene
Kalender verwalten“). Die Verwaltung der KI zeigt Kalender-Zugänge und -Apps nie.

- **Ursprung:** Ein Zugang mit Passwort (CalDAV) wird für einen Ursprung angelegt,
  `https://host[:port]` in genau einer Schreibweise (`connectors/origins.py`, dieselbe,
  mit der M8 einen umgezogenen Server erkennt): nur https, Host klein geschrieben und
  geprüft (internationale Namen IDNA-kodiert, keine Leer- oder Sonderzeichen, IPv4 nur
  in Punktschreibweise, IPv6 in eckigen Klammern), Port 443 entfällt. Alles andere ist
  422 `connector.origin_invalid`; ein leeres oder nur aus Leerzeichen bestehendes
  Passwort 422 `connector.secret_invalid`.
- **Rückkehr ohne Sitzung:** Endet die Sitzung während der Zustimmung beim Anbieter,
  landet der Browser trotzdem auf `/calendar/accounts?status=invalid` (der Zweck der
  App, deren Rückleitungsadresse getroffen wurde), nicht auf der Seite der KI. Dass die
  Rückleitungsadresse einer Kalender-App so anders antwortet als eine unbekannte ID,
  ist gewollt (siehe [`MCP.md`](MCP.md), OAuth).
- **Namen:** Der Name der Kalender-App teilt sich den Namensraum mit den MCP-Apps der
  Organisation (409 `oauth_client.name_taken`, siehe [`MCP.md`](MCP.md)). Eine
  Kalender-App sollte also nicht wie ein Katalogeintrag heißen („GitHub“, „GitLab“).
- **Zurückgehen unter die Migration** `d5f8a1c3e7b9` löscht alle Kalender-Zugänge und
  Kalender-Apps (sonst zählten sie als MCP-Zugänge); nach dem erneuten Hochgehen
  verbinden die Personen neu.

## Abgleich verbundener Kalender (Kern)

Der Abgleich (Task 13b) spiegelt einen externen Kalender (Google, CalDAV) in einen
eigenen Kalender der Art `external` im persönlichen Bereich der Person; seine Termine
liegen in Postgres, so gelten Rechte, Verfügbarkeit, Erinnerungen und Werkzeuge wie
überall. Verbinden, Kalender wählen und die Konfliktliste beschreibt „Verbundene
Kalender verwalten“; die Anbieter beschreiben „CalDAV“ (Task 15) und „Google Kalender“
(Task 14). Die Tests laufen auch gegen einen Anbieter im Speicher.

- **Tabellen:** `calendar_account` (Person, Anbieter, ihr Zugang mit Zweck `calendar`,
  bestätigte Ursprünge, Zustand `active`/`needs_reconnect`/`failing`/`paused`, wann
  fällig, frühestens wann wieder (`not_before`: Wartebitte des Anbieters oder
  Fehlerpause), Sperrfrist, Fehlerzähler, letzter Fehlercode), `calendar_link` (ein
  Kalender je fernem Kalender, Modus, Sync-Token, die nächste Seite eines
  unterbrochenen Lesens, Zahl der Volleinlesungen, `ok`/`too_large`/`gone`),
  `calendar_event_link` (ferne Kennung und Generation, ETag, Inhalts-Hash des zuletzt
  abgeglichenen Standes, welche Volleinlesung ihn zuletzt sah, ob die Person den
  Termin dort organisiert, Zustand `pending`/`synced`/`dirty`) und
  `calendar_sync_conflict`. Wird die Person oder ihr
  Zugang gelöscht, gehen Konto, Verbindungen und Konflikte mit (Fremdschlüssel). Ein
  verbundener Kalender wird nicht archiviert, solange er verbunden ist (409
  `calendar.unlink_first`); erst die Verbindung lösen.
- **Modus je Verbindung:** `two_way` (Änderungen gehen in beide Richtungen),
  `read_only` und `busy_only`: dort ist der Kalender hier nur zu lesen (409
  `calendar.read_only`; eigene Erinnerungen bleiben) und nichts wird gesendet; wer
  eine Verbindung aus `two_way` nimmt, lässt den Kalender neu lesen, damit keine nicht
  gesendete Änderung von hier für immer bleibt. Ebenso nur zu lesen ist eine
  `two_way`-Verbindung im Zustand `too_large` oder `gone` (M10b-A-5): sie wird weder
  gelesen noch gesendet, darum nimmt sie hier nichts mehr an (409 `calendar.read_only`,
  der Zustand in `details.state`), ist kein Ziel für Einladungen (ein Ziel, das so
  wird, wird gelöst und steht im Audit) und hält keine Grabsteine fest;
  `busy_only` speichert von einem fernen Termin nur Zeiten, Status und „belegt“, keinen
  Titel, Ort, Text, keine Eingeladenen und keine Alarme.
- **Wer dort schreibt (Modulprüfung M10b, A-4/A-5):** Termine eines verknüpften
  Kalenders schreibt nur die Person, der die Verknüpfung gehört, und nur, solange sie
  `two_way` und `ok` ist. Ein Termin dort geht als ihrer an ihren Anbieter, und dessen
  Gäste lädt Google in ihrem Namen ein; darum schreibt auch eine Admin auf dem
  benannten Weg dort nicht (409 `calendar.read_only` mit `details.reason`
  `linked_elsewhere`), auch keine Eingeladenen. Ist die Verbindung `too_large` oder
  `gone`, wird nichts mehr gesendet; der Kalender ist dann auch für ihre Person nur zu
  lesen (409 `calendar.read_only` mit `details.state`). Wem die Verbindung gehört, wird
  zuerst geprüft: alle anderen erhalten `linked_elsewhere`, nie die Art oder den
  Zustand ihrer Verbindung (Nachprüfung RC-M10b-4).
- **Fremd organisiert (I12):** Organisiert die Person einen gespiegelten Termin dort
  nicht, lässt er hier nur ihre Antwort, ihre Erinnerungen und „belegt“ ändern; jede
  andere Änderung und das Löschen antworten 409 `event.organised_elsewhere`. Ein
  Termin nennt das in `held` (`GET` und `PATCH /api/events/<id>`:
  `event.organised_elsewhere` oder `calendar_sync.lossy_read`, sonst `null`; nur wer
  ihn ganz sieht, bekommt es), so kann die Oberfläche es sagen, bevor jemand ändert.
- **Nur, was sie ganz sieht:** Zum Anbieter geht nur, was die Person des Kontos nach
  der Regel der Listen ganz sieht (nie durch Adminrechte). Liegt ein privater Termin
  einer anderen in ihrem verbundenen Kalender (vor der Modulprüfung M10b konnte eine
  Admin auf dem benannten Weg dort schreiben), sieht sie ihn hier nur als „belegt“,
  und er geht nie hinaus (war er schon draußen, wird er dort gelöscht); eine Ausnahme einer Serie, die sie nicht ganz sieht, fehlt draußen (ein
  `EXDATE`). Auch eine Konfliktfassung hält nur, was sie ganz sieht. Verbunden wird
  nur ein Kalender der Art `local` oder `external` ihres eigenen persönlichen
  Bereichs; jede andere Verbindung wird weder gelesen noch gesendet (`link_refused`).
- **Kein Import:** Auch ein `two_way` verbundener Kalender nimmt keinen `.ics`-Import
  an (409 `calendar.read_only`), obwohl dort Termine angelegt und geändert werden
  dürfen; sein Inhalt kommt vom Anbieter und von hier.
- **Erinnerungen:** Alarme des Anbieters werden nur übernommen, wenn ein Termin hier
  zum ersten Mal entsteht; danach behält jede ferne Änderung die Erinnerungen der
  Person (Erinnerungen werden nicht abgeglichen: nicht im Hash, nie gesendet).
- **Eine Runde** (je Konto): der Zugang wird ohne offene Transaktion gelesen (ein
  OAuth-Token kurz vor dem Ablauf wird dabei erneuert), dann je Verbindung erst die
  fernen Änderungen gelesen, dann die eigenen gesendet. Keine Transaktion ist offen,
  während der Anbieter gefragt wird; jede Seite und jede Antwort auf ein Senden ist
  eine Transaktion für sich. Jeder Aufruf beim Anbieter hat höchstens 60 Sekunden
  (danach Fehler `calendar_sync.timeout`); läuft die Sperrfrist ab, schreibt die
  Runde nichts mehr und endet, auch wenn kein anderer Worker übernimmt.
- **Lesen:** seitenweise ab dem Token; das neue Token wird mit der letzten Seite
  gespeichert, die nächste Seite mit jeder anderen: eine unterbrochene Runde macht
  dort weiter, ohne etwas doppelt anzulegen (Termine werden über ihre ferne Kennung
  gefunden). Eine Runde liest höchstens 50 Seiten je Verbindung; dann ist das Konto
  sofort wieder fällig, und gesendet wird für diese Verbindung erst, wenn ihr Lesen
  fertig ist. Die Seiten werden hinter der Schreibsperre der Importe geschrieben (eine
  zugleich je Prozess; belegt: in einer Minute wieder, Ausgang `busy`, kein Fehler).
  Jeder Termin einer Seite steht in einem eigenen Sicherungspunkt: einen, den die
  Datenbank ablehnt (eine verletzte Bedingung oder ein unpassender Wert), oder eine zu
  lange Kennung bzw. zu langen ETag überspringt die Runde und zählt ihn (`skipped`),
  der Rest wird gelesen; jeder andere Datenbankfehler (Deadlock,
  Serialisierungsfehler, verlorene Verbindung) lässt die ganze Seite scheitern, und
  das Token rückt nicht über sie hinaus. Ein zu langes Token oder
  eine zu lange Seitenmarke beendet das Lesen als Fehler
  (`calendar_sync.token_too_long`). Tragen zwei ferne Objekte dieselbe UID, behält das
  erste den Termin, das zweite wird übersprungen. Ein abgelaufenes Token (Googles 410)
  führt zu einer Volleinlesung ohne Dubletten; sie übernimmt Termine, die vor
  höchstens 12 Monaten endeten, und laufende Serien, und behandelt danach jeden
  bekannten Termin, den sie nicht mehr sah, als fern gelöscht, auch wenn sie mehrere
  Runden dauerte; was sie sah, auch übersprungen (zu alt, zu langer ETag, vom Import
  abgelehnt), gilt als gesehen und wird nicht gelöscht. Diese Löschungen gehen in
  Paketen von höchstens 500 je Transaktion, jedes Paket hinter der Schreibsperre und
  wie eine Seite gezählt; bleiben welche übrig, behält die Verbindung ihr neues Token
  und als Seitenmarke `herd:deletions-left`, und die nächste Runde löscht weiter, bevor
  sie etwas sendet. Eine Serie, die hier nicht mehr lesbar ist, wird übersprungen, nie
  fern gelöscht.
  Mehr als 20.000 Termine in einer Verbindung: sie wird `too_large`, der Kalender
  bleibt, wie er ist, und wird nicht mehr gelesen.
- **Senden** (nur `two_way`): ein hier angelegter Termin bekommt seine ferne Kennung,
  bevor er das erste Mal gesendet wird (gespeichert als `pending`), so legt eine
  verlorene Antwort beim nächsten Mal kein zweites Objekt an; nimmt der Anbieter eine
  Kennung nie wieder (gelöscht), steigt die Generation und der Termin geht neu hinaus.
  Änderungen gehen mit `If-Match` auf den zuletzt gesehenen ETag; lehnt der Anbieter
  ihn ab, vergisst die Verbindung ETag und Token, und die nächste Runde liest alles
  und entscheidet neu. Über ein bekanntes fernes Objekt wird nie ohne `If-Match`
  geschrieben: nimmt die Volleinlesung dessen Stand nicht an (der Import lehnt ihn ab,
  oder er ist zu alt), wird keine Seite überschrieben; die Verbindung gibt den Termin
  auf (gezählt als `calendar_sync.remote_refused`, das Konto wird dafür nicht sofort
  wieder fällig; die Verbindung zeigt ihre Zahl als `held_back`), bis ein späterer ferner Stand
  angenommen wird. Eine eigene Änderung geht sofort hinaus: der Worker zieht die
  Fälligkeit des Kontos vor, aber nur, wenn sich der Inhalt geändert hat (eine
  Erinnerung oder eine Antwort von Personen des Systems sendet nichts), und nie vor
  `not_before`. Was während einer Runde geändert oder angelegt wurde, macht das Konto
  nach ihr sofort wieder fällig. Eine geteilte Serie geht als alte Serie mit `UNTIL` und ein
  neuer Termin hinaus.
- **Konflikte:** „Lokal geändert“ heißt, der Inhalts-Hash weicht vom zuletzt
  abgeglichenen ab, nie die Version. Haben sich beide Seiten geändert, gilt der ferne
  Stand, und die Fassung von hier bleibt 30 Tage in `calendar_sync_conflict` (die
  Konfliktliste zeigt sie der Person, nur zum Lesen). Fern gelöscht und hier geändert ist
  ebenso ein Konflikt (der Termin geht, seine Fassung bleibt); hier gelöscht und fern
  geändert: die Löschung gilt. Ob sich fern etwas änderte, sagt zuerst der ETag: der
  zuletzt gesehene ETag ist nie eine Änderung, auch wenn der Server das Gesendete in
  eigener Form speichert. Schreibt ein Server ein Objekt nur um (neuer ETag, gleicher
  Inhalt), wird nur der ETag erneuert. Trifft das Lesen auf das eigene Objekt, dessen
  Antwort beim Senden verloren ging, gilt der Stand von hier. Nimmt der Import einen
  fernen Stand nicht an (etwa weil eine Ausnahme privat ist), bleibt der Stand von
  hier, und es entsteht keine Konfliktfassung.
- **Keine Grabsteine:** Was fern gelöscht wird (Serie, Termin, Ausnahme), wird hier
  ganz gelöscht, außer es träfe ein Vorkommen, das die Person nicht ganz sieht (eine
  private Ausnahme einer anderen): dann bleibt es hier, übersprungen und gezählt
  (`skipped_hidden`), wie ihr eigenes Löschen hier 403 `event.private` wäre; Eingeladene, Erinnerungen und ihre Benachrichtigungen gehen mit (wer
  eine Benachrichtigung dazu hatte, also auch jede eingeladene Person, erfährt, dass
  sich ihre Aktivität änderte). Eine Löschung von hier behält ihren Grabstein nur, bis
  sie gesendet ist; solange sie nicht gesendet ist, löscht ihn auch die
  30-Tage-Pflege nicht (er geht mit seiner Verbindung).
- **Die Schleife** (`worker/calendar_sync.py`, neben Fälligkeits- und Abo-Schleife):
  nimmt fällige Konten mit `SKIP LOCKED` und einer Sperrfrist von 10 Minuten,
  höchstens 4 zugleich, nur von aktiven Personen, die keine Gäste sind, und nur
  während der Schalter `sync_enabled` der Kalender-Einstellungen an ist; in der
  Wartung pausiert sie (eine begonnene Runde schreibt nichts mehr). Ein Konto ist alle
  `HERD_CALENDAR_SYNC_MINUTES` (Standard 5, 1 bis 1.440; Worker; im Chart
  `calendar.syncMinutes`) fällig, sofort wieder, wenn Arbeit übrig blieb.
- **Fehler:** Lehnt der Anbieter den Zugang ab, wird das Konto `needs_reconnect` und
  nicht mehr abgeglichen, bis die Person neu verbindet. Bittet er zu warten, wartet die
  Runde so lange (zählt nicht als Fehler). Jeder andere Fehler wird nur als Code
  gespeichert (nie als Text), das Konto ist nach 1, 2, 4 … Minuten (höchstens einer
  Stunde) wieder fällig; der fünfte Fehler in Folge macht es `failing` (es wird weiter
  abgeglichen; die Person wird benachrichtigt). Ein Erfolg setzt alles zurück.
- **Metriken** (nur Ausgänge und Zahlen, nie Inhalte):
  `herd_calendar_sync_rounds_total{provider,outcome}` (`synced`, `failed`, `failing`,
  `needs_reconnect`, `throttled`, `busy`, `lost`) und
  `herd_calendar_sync_events_total{kind}` (die Entscheidungen beim Lesen und Senden,
  `pulled`, `pushed`, `too_old`, `too_large`, `full_read`, `skipped` mit
  `skipped_too_long`, `skipped_rejected`, `skipped_uid_taken`, `skipped_unreadable`,
  `link_refused` u. a.). In Logs, Codes und Metriken steht kein Termininhalt; ein
  Fehlercode des Anbieters, der kein kurzer Code des Abgleichs ist, wird als
  `calendar_sync.failed` gespeichert.

## Verbundene Kalender verwalten

Was eine Person und die Verwaltung mit dem Abgleich tun (Task 13c). Alle Routen der
Person verlangen, dass sie eine Person ist (kein Agent); Lesen, Lösen, Trennen, ihr
eigenes Anhalten und das Entfernen des Ziels für Einladungen gehen auch bei
ausgeschaltetem Schalter, Verbinden, ein neues Passwort, „Jetzt
abgleichen“, Kalender verbinden und den Modus ändern verlangen `calendar.sync` (403
`auth.permission_denied`). Konten, Verbindungen und Konflikte gehören ihrer Person
allein: jede fremde ID, auch für Admins, antwortet 404
(`calendar_sync.account_not_found`, `…link_not_found`, `…conflict_not_found`) wie eine
unbekannte. Alle Listen sind seitenweise (`limit` ≤ 100, `cursor`).

- **Verbinden** (`POST /api/calendar/accounts`):
  - CalDAV: die bestätigten Ursprünge (ein bis drei, `https://host[:port]`, der
    erste ist der des Servers; `http://` nur und eine private Adresse nur, wenn
    `HERD_CALENDAR_ALLOWED_HOSTS` sie nennt, sonst 422 `calendar_sync.origin_not_https`
    bzw. `calendar_sync.origin_private`), Benutzername (ohne `:`, sonst 422
    `calendar_sync.username_invalid`) und ein App-Passwort. Vor dem Speichern wird der
    Server mit diesem Zugang gefragt (siehe „CalDAV“). Gespeichert wird
    `base64(Benutzer:Passwort)` verschlüsselt (`enc:`) als Zugang mit Zweck `calendar`;
    es kommt nie zurück. Das Konto ist sofort fällig.
    Eine Adresse mit Pfad oder einem ungültigen Namen: 422 `connector.origin_invalid`.
  - Google: eine Kalender-App der Organisation (`oauth_client_id`). Das Konto wartet
    (`needs_reconnect`), bis die Person zustimmt: `POST …/{id}/authorize` gibt die
    Adresse der Zustimmung; deren Ende macht das Konto `active` und sofort fällig.
  - Höchstens fünf Konten je Person (unter einer Sperre der Person gezählt), sonst 409
    `calendar_sync.account_limit`.
- **Zustand** (`GET /api/calendar/accounts`, `…/{id}`): `active`, `failing` (fünf
  Fehler in Folge, wird weiter versucht), `needs_reconnect` (der Anbieter lehnte den
  Zugang ab, die App zog um, oder ein neues Google-Konto wartet), `paused` (der
  Schalter ist aus, die Person darf gerade nicht abgleichen, oder sie hat es selbst
  angehalten: `last_code` `calendar_sync.paused_by_person`); `last_code` sagt sonst
  den letzten Fehler als Code, `origins` wohin der Zugang geht.
- **Selbst anhalten** (`PUT …/{id}` mit `paused` und `version`, 409
  `calendar_sync.account_version_conflict`): `paused: true` hält ein Konto an, das
  abgeglichen wird oder vom Schalter bzw. ihrem Stand angehalten ist (geht auch bei
  ausgeschaltetem Schalter; ein abgelehntes Konto nicht: 409
  `calendar_sync.not_syncing`). Weder der Schalter noch ihr Stand setzen es fort, auch
  wenn sie aus- und wieder angehen. `paused: false` setzt es fort (`calendar.sync`):
  `active`, oder `failing`, wenn der Zähler fünf erreicht hatte, sofort fällig. Wer den
  Zustand verlangt, den das Konto hat, ändert nichts. Im Audit
  `calendar.account_paused`, `calendar.account_resumed`; keine Benachrichtigung.
- **Neues Passwort** (`PUT …/{id}/access`, mit `version`, 409
  `calendar_sync.account_version_conflict`; nur CalDAV, sonst 422
  `calendar_sync.not_caldav`): ein abgelehntes Konto wird sofort wieder abgeglichen.
- **Jetzt abgleichen** (`POST …/{id}/sync`, 202): sofort fällig, nie vor einer
  Wartebitte oder Fehlerpause; nur ein Konto, das abgeglichen wird (409
  `calendar_sync.not_syncing`). Wie jede Änderung am Konto erhöht es dessen Version und
  gibt die Lease frei (Review M10c-B-1): auch nach dem Neustart eines Workers, der
  mitten in einer Runde stand, nimmt die nächste Runde es gleich.
- **Kalender wählen** (`GET …/{id}/remote-calendars`): der Anbieter wird jetzt mit
  ihrem Zugang gefragt, nachdem die Transaktion der Anfrage endete (höchstens 60
  Sekunden); ein Fehler antwortet 502 mit seinem Code (`calendar_sync.*`, nie Text der
  Antwort), ein Anbieter, den die Installation nicht bedient, 409
  `calendar_sync.provider_unavailable`. Jede Anfrage, die den Anbieter fragt (diese
  Liste, Verbinden, ein Wechsel zu `two_way`), zählt: höchstens 30 je Person in zehn
  Minuten, sonst 429 `calendar_sync.remote_limited` mit `Retry-After` (eine abgewiesene
  fragt nichts und zählt nicht). Die Liste ist nach der Kennung des Kalenders beim
  Anbieter geordnet und seitenweise; ein Cursor, mit dem sie nichts anfangen kann, ist
  422 `validation_failed`, bevor der Anbieter gefragt oder die Anfrage gezählt wird.
  Verbinden (`POST …/{id}/links`, `remote_id`,
  `mode`): ein neuer Kalender der Art `external` in ihrem persönlichen Bereich (zählt
  zu dessen 20), mit Namen und Zeitzone des Anbieters; einen Kalender, den der
  Anbieter nur lesen lässt, verbindet `two_way` als `read_only`. Schon verbunden: 409
  `calendar_sync.already_linked`; unbekannt: 404 `calendar_sync.remote_not_found`.
- **Verbindungen** (`GET …/{id}/links`): Modus, Zustand (`ok`, `too_large`: über
  20.000 Termine, oder `gone`: beim Anbieter gelöscht oder nicht mehr freigegeben;
  beide werden nicht mehr gelesen, und eine `two_way`-Verbindung ist dann hier nur zu
  lesen, M10b-A-5), `held_back`
  (Änderungen von hier, die nicht gesendet werden, weil der Anbieter einen Stand hält,
  den das Lesen nicht übernahm) und `version`. Der Modus (`PATCH
  /api/calendar/links/{id}`, mit `version`, 409 `calendar_sync.link_version_conflict`):
  `two_way` nur, wo der Anbieter Schreiben erlaubt (409 `calendar_sync.remote_read_only`);
  ein Wechsel zu oder von `busy_only` leert den Kalender und liest ihn neu (nicht
  gesendete Änderungen von hier gehen dabei verloren); die Ziel-Verbindung für
  Einladungen bleibt `two_way` (409 `calendar_sync.copy_target_mode`, siehe
  „Spiegelkopien“).
- **Lösen und Trennen:** `DELETE /api/calendar/links/{id}` löst eine Verbindung,
  `DELETE /api/calendar/accounts/{id}` trennt das Konto (alle Verbindungen, dann den
  Zugang, bei OAuth beim Anbieter widerrufen; seine Konflikte und Benachrichtigung
  gehen mit). Beim Anbieter bleiben ihre Termine, wie sie sind; nur die Kopien ihrer
  Einladungen im Ziel werden dort gelöscht (beim Trennen höchstens 50 in der Anfrage,
  beim Lösen des Ziels in den nächsten Runden; siehe „Spiegelkopien und Einladungen
  über den Abgleich“), und Änderungen von hier, die noch nicht gesendet sind, kommen
  dort nicht mehr an. `keep_events=true` (Standard): der Kalender bleibt als gewöhnlicher
  `local`-Kalender mit seinen Terminen (bei `busy_only` also Blöcke ohne Titel);
  `false`: seine Termine werden ganz gelöscht und der Kalender archiviert; wer hier zu
  einem dieser Termine eingeladen war, verliert ihn hier mit (beim Anbieter bleibt
  er). Das Leeren
  eines Kalenders (hier und beim Wechsel zu oder von `busy_only`) kostet wenige
  Anweisungen, gleich wie viele Termine er hat: alle Zeilen in einer Anweisung, die
  Benachrichtigten in einer Abfrage, ein Outbox-Ereignis `calendar.emptied` (live ein
  `calendar.changed`); Teilnehmende, Erinnerungen, Benachrichtigungen und
  Termin-Verbindungen gehen über ihre Fremdschlüssel.
- **Konflikte** (`GET /api/calendar/conflicts`, neueste zuerst, `…/{id}`): die
  aufbewahrte Fassung von hier (`kept`: Zeiten, Regel, Titel, Ort, Text, Status,
  Sichtbarkeit, „belegt“, externe Adressen und die ihrer Ausnahmen),
  `remote_deleted`, `event_id` (der Termin, der den fernen Stand nahm; leer, wenn er
  fern gelöscht wurde). Nur zum Lesen: keine Route schreibt sie zurück; die Person
  übernimmt, was sie will, selbst. `DELETE …/{id}` verwirft eine; sonst gehen sie
  nach 30 Tagen.
- **Benachrichtigung** (Grund `calendar_sync`, eine je Person und Konto, nur IDs):
  wenn das Konto `failing` oder `needs_reconnect` wird, ein Konflikt entsteht oder
  eine Verbindung `too_large` oder `gone` wird; ein neuer Anlass erneuert sie als
  ungelesen. Die Aktivität zeigt Anbieter, Zustand, Code und die Zahl der Konflikte,
  zu großen und verschwundenen Verbindungen, solange das Konto besteht, und zwar, wie
  es jetzt steht: Ist das Konto inzwischen angehalten (von ihr, vom Schalter oder
  ihrem Stand), sagt der Eintrag das (M10b-C-3).
- **Anhalten (I15):** Schaltet die Verwaltung den Abgleich aus, werden alle Konten,
  die abgeglichen werden, `paused` (nichts wird gelöscht; ein abgelehntes bleibt
  `needs_reconnect`); schaltet sie ihn wieder ein, laufen sie weiter, sofort fällig
  (`failing` wieder, wenn der Zähler fünf erreicht hatte). Ebenso hält das
  Deaktivieren einer Person oder ihr Wechsel zur Gästin ihre Konten an; Reaktivieren
  oder das Ende der Gastrolle setzt sie fort, solange der Schalter an ist. Im Audit
  einmal mit der Anzahl. Ein Konto, das sie selbst angehalten hat, bleibt dabei
  angehalten. Wird eine nie aktive Person gelöscht (abgelehnte
  Registrierung), gehen ihre Konten, Verbindungen, Konflikte, Feeds und Erinnerungen
  mit.
- **App zieht um:** Ändert die Verwaltung einen Endpunkt einer Kalender-App, verliert
  jeder Zugang über sie seine Tokens (beim alten Anbieter widerrufen); seine Konten
  werden `needs_reconnect` mit `calendar_sync.origin_moved`, die Person wird
  benachrichtigt und verbindet neu (`authorize`). Verbindungen und gespiegelte
  Kalender bleiben, so entstehen beim Neuverbinden keine Dubletten.
- **Verwaltung** (`calendar.manage`, sonst 403): `GET /api/admin/calendar/accounts`
  zeigt die Konten der Organisation ohne Inhalte (Person, Anbieter, Zustand, Fehler,
  letzter Code, Fälligkeit, Zahl der Verbindungen und Konflikte; nie Ursprung,
  Benutzername, Kalendername oder Termin). Die Kalender-Apps (Googles OAuth-Client)
  verwaltet `/api/admin/calendar/oauth-clients` wie die MCP-Apps (das Geheimnis kommt
  nie zurück; `callback_url` ist beim Anbieter einzutragen). Der Schalter bleibt
  `PUT /api/admin/calendar-settings`. Die Oberfläche beschreibt „Verbundene Kalender
  in der Oberfläche“.
- **Laufende Runde:** Jede Änderung an einem Konto oder seinen Verbindungen
  (Verbinden, Modus, Lösen, neues Passwort, Anhalten und Fortsetzen durch sie, den
  Schalter oder ihren Stand, eine umgezogene App) erhöht die Version des Kontos: eine
  Runde, die vorher begann, schreibt nichts mehr. Die Änderung gibt zugleich deren
  Lease frei und macht das Konto sofort fällig (nie vor einer Wartebitte oder
  Fehlerpause), so nimmt die nächste Runde es gleich und nicht erst nach zehn Minuten.
- **Sperren:** Alle Wege nehmen sie in einer Reihenfolge: Zugang (Connector) → Konto →
  Verbindung → Termin-Verbindung → Kalender. Trennen und ein neues Passwort sperren
  den Zugang vor dem Konto (wie der Umzug einer App und das Ende einer Zustimmung);
  das Markieren einer Änderung von hier (Outbox) sperrt das Konto vor der
  Termin-Verbindung; Lösen löscht Termine und Verbindung, bevor es den Kalender sperrt.
  So warten zwei Anfragen nie im Kreis aufeinander.

## CalDAV

Der Anbieter `caldav` (Task 15; RFC 4791, 6578, 6764) gleicht mit jedem Server ab,
der `sync-collection` kann: Nextcloud, Radicale, iCloud, Fastmail, mailbox.org und
die meisten anderen. Einladungen über den Server (Scheduling) gibt es nicht: jeder
Teilnehmer, den wir hinzufügen, trägt `SCHEDULE-AGENT=CLIENT` (RFC 6638), so verschickt
auch ein Server, der sonst einlädt, für ihn nichts (nur Google lädt ein, Entscheidung
7). Die Teilnehmerzeilen, die der Server selbst schrieb, bleiben, wie sie waren: Gäste,
die jemand über den Server einlud, lädt er weiter selbst ein, auch nach einer Änderung
von hier (Entscheidung zur Nachprüfung M10b).

- **Server finden** (`POST /api/calendar/accounts/caldav/discovery`, `url`; Person
  mit `calendar.sync`): ohne Zugangsdaten wird `/.well-known/caldav` der Adresse
  gefragt; höchstens drei Umleitungen, jede wie die Adresse selbst geprüft. Die
  Antwort nennt den gefundenen Ursprung (`origin`) und die Zahl der Umleitungen; die
  Person bestätigt ihn, erst dann gehen Zugangsdaten dorthin. Codes (422): eine
  Adresse, die kein Server sein kann `calendar_sync.origin_invalid`, http
  `calendar_sync.origin_not_https`, privat `calendar_sync.origin_private`, eine
  Umleitung dorthin `calendar_sync.redirect_blocked`, eine unbrauchbare
  `calendar_sync.redirect_invalid`, mehr als drei `calendar_sync.too_many_redirects`;
  ein Server, der nicht antwortet, 502 (`calendar_sync.unreachable`, `…tls`,
  `…timeout`, `…http_<Status>`, der Status in Worten genannt). Die Suche hat zusammen
  höchstens 60 Sekunden (`calendar_sync.timeout`), jede Antwort höchstens 64 KiB
  (`calendar_sync.too_large`). Ein Server, der seinen Dienst nur unter einem Pfad
  anbietet und weder `/.well-known/caldav` noch `/` beantwortet, wird nicht gefunden.
- **Anfragen zählen:** Server finden und das Verbinden mit CalDAV zählen wie die
  entfernten Kalender, `link` und der Wechsel zu `two_way` gegen 30 Anfragen je Person
  in 10 Minuten (429 `calendar_sync.remote_limited` mit `Retry-After`); eine
  Ablehnung fragt nichts. Die Grenze von fünf Konten wird vor der Prüfung beurteilt
  (an der Grenze wird kein Server gefragt) und danach unter einer Sperre der Person
  noch einmal (409 `calendar_sync.account_limit`, nichts gespeichert). Ohne
  `HERD_SECRET_KEY` antwortet das Verbinden 422 `secrets.key_missing`, bevor das
  Passwort zum Server geht.
- **Prüfen beim Verbinden:** Bevor der Zugang gespeichert wird, fragt die
  Installation den Server mit ihm (nach dem Ende der Transaktion der Anfrage,
  höchstens 60 Sekunden): `current-user-principal`, `calendar-home-set`,
  `calendar-user-address-set`, dann die Kalender mit `VEVENT`. Liegen ihre Kalender
  auf einem anderen Host (iCloud: `pXX-caldav.icloud.com`), antwortet das Verbinden
  409 `calendar_sync.caldav_other_host` mit `details.hosts` (höchstens drei, so
  viele Ursprünge, wie ein Konto haben kann); dieser Host wird nicht
  angesprochen, bis die Person ihn als weiteren Ursprung bestätigt und erneut
  verbindet. Ein Server ohne `sync-collection` ist 422
  `calendar_sync.caldav_no_sync_collection` (ein zweiter Abgleichweg über CTag und
  ETag-Vergleich ist bewusst nicht gebaut), ein abgelehntes Passwort 422
  `calendar_sync.not_authorized`; jeder andere Fehler 502 mit seinem Code (eine vom
  Server genannte Adresse, die kein Server sein kann: `calendar_sync.caldav_href_invalid`). Es wird
  nichts gespeichert, bevor die Prüfung bestand. Ein neues Passwort (`PUT …/access`)
  wird nicht vorab geprüft; ein falsches zeigt die nächste Runde
  (`needs_reconnect`).
- **Zugangsdaten** gehen als `Authorization: Basic <base64(Benutzer:Passwort)>` und
  nur an die bestätigten Ursprünge: jede Adresse, die der Server nennt (Kalender,
  Termine, Umleitungen), wird vor dem Senden mit ihnen verglichen; eine andere wird
  nie mit Zugangsdaten gefragt. `http://` nur für Hosts in
  `HERD_CALENDAR_ALLOWED_HOSTS` (ein Server im eigenen Netz); alle Anfragen gehen
  durch den Egress-Schutz (private Ziele nur mit Freigabe, sonst über
  `HERD_AI_EGRESS_PROXY`, wenn gesetzt), mit `User-Agent: to-herd-cats-ai/<Version>`
  und `Accept-Encoding: identity`.
- **Lesen:** `sync-collection` ab dem Token, die Termine mit `calendar-multiget`, je
  Seite 100. Ein abgelaufenes Token (403/409 mit `valid-sync-token`) liest den
  Kalender ganz neu, ohne Dubletten. Kürzt der Server die Antwort (507 auf dem
  Kalender), wird in weiteren Seiten und Runden weitergelesen. Wird schon die Liste
  größer als 8 MiB, wird die Verknüpfung `too_large` wie bei mehr als 20.000 Terminen
  (gezählt `listing_too_large`; die Person wird benachrichtigt), statt dass jede
  Runde scheitert. Eine Ressource ist ein Stammtermin mit seinen Ausnahmen; eine, die
  sich nicht lesen lässt, wird gezählt (`skipped_unreadable_remote`) und nicht
  übernommen. Gelöscht ist eine Ressource nur, wenn der Server 404 oder 410 für sie
  sagt; jeder andere Status, eine Antwort ohne ETag und Daten oder ein ETag, der die
  Regel des Headers bricht (höchstens 256 druckbare ASCII-Zeichen), lässt den Termin
  hier stehen (gezählt `member_unreadable`, `etag_invalid`). Aus der
  `calendar-multiget`-Antwort zählen nur die erfragten Ressourcen (andere:
  `member_not_asked`). Die Termine einer Seite werden zusammen in einem Kindprozess
  gelesen, mit einem gemeinsamen Arbeitsbudget und denselben Grenzen wie ein Import
  (CPU-Zeit `HERD_CALENDAR_PARSE_CPU_SECONDS`, 1 GiB Speicher); gibt er auf, gelten
  alle Termine der Seite als nicht lesbar (`page_unreadable`), nie als gelöscht.
  Adressen außerhalb des Kalenders, auf einem anderen Host oder Punktsegmente (`.`,
  `..`, auch kodiert) werden nicht gefragt und gezählt (`href_outside`,
  `href_on_another_host`). Ob die Person einen Termin organisiert, sagt `ORGANIZER`
  gegen ihre `calendar-user-address-set`.
- **Schreiben:** Die Datei heißt nach unserer Termin-ID und Generation
  (`<id>.ics`), nie nach der UID. Neu mit `If-None-Match: *`, geändert und gelöscht
  mit `If-Match`; 412 ist ein Konflikt, ebenso 404 oder 410 auf eine Anfrage mit
  `If-Match` (die Ressource ging inzwischen: der nächste Abgleich liest alles neu und
  entscheidet; ein Löschen ohne ETag, dessen Ressource fehlt, ist erledigt). Ging die Antwort auf ein Anlegen verloren,
  findet der nächste Versuch die eigene Datei (412) und schreibt sie mit ihrem ETag
  über: nichts entsteht doppelt. Lehnt der Server die UID ab, weil eine andere
  Ressource sie hält (`no-uid-conflict`), wird jene mit ihrem ETag überschrieben und
  verknüpft. Antwortet ein PUT ohne ETag (der Server speichert in eigener Form), wird
  er nachgelesen; ein Server, der den Text umschreibt, löst so keine Schleife und
  keine Benachrichtigung aus.
- **Was erhalten bleibt** (Modulprüfung M10b, B-2): Ein Termin einer `two_way`
  Verbindung behält den Text, den der Server zuletzt lieferte oder den wir schrieben
  (`calendar_event_link.remote_text`, höchstens 256 KiB je Termin und 32 MiB je
  Verbindung, `sync/text_room.py`; nie bei `busy_only`, nie für eine Kopie; geht mit der
  Verknüpfung, einem Wechsel der Art und dem Termin, steht nie in einer Antwort, einem
  Audit, einem Ereignis oder Log; nur geladen, wo ein Senden ihn braucht; Nachprüfung
  RC-M10b-7). Eine Änderung von hier
  wird in diesen Text geschrieben (`caldav/merge.py`): was wir abbilden (Zeiten, Regel,
  Titel, Ort, Text, Status, Sichtbarkeit, „belegt“, Eingeladene), kommt von hier;
  alles andere bleibt, wie der Server es hatte, mit seinen Parametern (Anhänge, Links,
  Kategorien, Konferenzdaten, `X-`Eigenschaften, Alarme, solange wir keine senden).
  Organisiert sie den Termin, behält jede Adresse, die wir weiter senden, ihre Zeile
  vom Server, wie er sie schrieb (Name, Rolle, Antwort). Ausnahmen einer Serie werden
  über den Zeitpunkt zugeordnet, den ihre RECURRENCE-ID nennt, gleich in welcher Form
  der Server ihn schrieb (UTC, eine Zone, eine Ortszeit, ein Datum; Nachprüfung
  RC-M10b-5); eine Ausnahme in einer Zone, die wir nicht beim Namen kennen und keiner
  unserer zuordnen können, lässt den Termin unzerlegbar bleiben. Die Zonen des Servers
  bleiben neben unseren. Organisiert sie den Termin nicht oder wurde er unvollständig
  gelesen, bleibt der Text des Servers ganz, wie er ist, und nur „belegt“ (`TRANSP`)
  kommt von hier (Nachprüfung RC-M10b-1, wie bei Google): kein gekürzter Text, keine
  Regel, keine Ausnahme und kein Eingeladener geht verloren; ändert sie „belegt“ für
  einen einzelnen Termin einer Serie, für den der Server keine Ausnahme hat, wird eine
  angelegt aus den Zeilen der Serie zu unseren Zeiten. Ein Termin, der vor diesem Stand
  gelesen wurde (oder dessen Text keinen Platz mehr hatte), wird vor seiner
  Änderung einmal mit `If-Match` geholt. Ein größerer Text, ein Text jenseits der 32 MiB
  der Verbindung, ein Text, den wir
  nicht zerlegen können (`calendar_sync.resource_unmergeable`, der Termin wird für die
  Runde aufgegeben), oder ein Lesen, das etwas auslassen musste, macht den Termin hier
  „unvollständig gelesen“ (nur „belegt“ zu ändern, 409 `calendar_sync.lossy_read`).
- **XML** liest ein gehärteter Parser der Standardbibliothek (`caldav_xml.py`): keine
  DOCTYPE- oder Entitätsdeklaration, höchstens 8 MiB, Tiefe 32, 250.000 Elemente,
  behaltener Text höchstens so groß wie die Antwort; sonst `calendar_sync.xml_refused`,
  `…xml_too_large`, `…xml_invalid`. Er läuft in einem Thread, nie auf der
  Ereignisschleife.
- **Geprüft** gegen einen eigenen Stub mit den Eigenheiten echter Server
  (`tests/support/caldav_stub.py`), in der CI gegen Radicale (Job `caldav`,
  `deploy/scripts/radicale-test-server.sh`; Radicale ist GPL-3.0 und läuft nur als
  Testprozess, nie im Image); von Hand gegen Nextcloud mit dem Demo-Protokoll von M10
  (`docs/demo/m10.md`, noch offen). Radicale ist auf eine Version gepinnt, seine
  Abhängigkeiten auf einen Stichtag (`RADICALE_EXCLUDE_NEWER`).
  `tests/test_caldav_compatible_server.py` läuft gegen jeden Server, wenn
  `HERD_TEST_CALDAV_URL`, `HERD_TEST_CALDAV_USER` und `HERD_TEST_CALDAV_PASSWORD`
  gesetzt sind; es braucht einen beschreibbaren Kalender und räumt hinter sich auf.

## Google Kalender

Der Anbieter `google` (Task 14, `calendars/sync/google/`) spricht die Calendar API v3
mit einem eigenen kleinen Client; kein Google-SDK.

- **App einrichten:** Die Verwaltung (`calendar.manage`) legt die Kalender-App aus der
  Vorlage an: `POST /api/admin/calendar/oauth-clients/google` mit `name`, `client_id`
  und `client_secret` (Googles „OAuth-Client-ID“ für eine Webanwendung). Endpunkte,
  Aussteller (`https://accounts.google.com`) und die zwei Bereiche setzt die Vorlage:
  `https://www.googleapis.com/auth/calendar.events` (Termine lesen und schreiben) und
  `https://www.googleapis.com/auth/calendar.calendarlist.readonly` (die Kalenderliste
  und die Kennung des Hauptkalenders); kein `openid`, keine Adresse. Die Antwort nennt
  `callback_url`, die bei Google als autorisierte Weiterleitungs-URI einzutragen ist.
  Die Zustimmung fragt `access_type=offline` und `prompt=consent`: nur so gibt Google
  ein Erneuerungstoken.
- **Netz:** Jede Anfrage geht durch den Egress-Schutz (nur öffentliche Adressen, nur
  https; mit `HERD_AI_EGRESS_PROXY` über den Proxy), nur an
  `https://www.googleapis.com` und nur, weil das Konto diesen Ursprung trägt (sonst
  `calendar_sync.origin_refused`). `User-Agent: to-herd-cats-ai/<Version>`, eine
  Antwort höchstens 8 MiB, gezählt nach dem Entpacken (`calendar_sync.too_large`;
  verlangt wird nur `gzip` oder `deflate`, mit oder ohne zlib-Kopf; eine Antwort ohne
  Inhalt ist leer, gleich welche Verpackung sie nennt; eine kaputte Verpackung ist
  `calendar_sync.encoding`), nur JSON (`calendar_sync.invalid_answer`). Den Transport
  teilt sich der Kalender seit M11 mit Google Drive (`core/google_transport.py`).
- **Token:** Läuft das Zugangstoken in der nächsten Minute ab, wird es vorher erneuert;
  lehnt Google es ab (401), wird es einmal erneuert und die Anfrage wiederholt. Zwei
  Worker, denen Google zugleich absagt, erneuern einmal (die Zeile des Zugangs ist
  dabei gesperrt; der zweite nimmt das neue Token). Lehnt Google das Erneuerungstoken
  ab (`invalid_grant`: die Person hat den Zugriff widerrufen), wird das Konto
  `needs_reconnect`; kann es gerade nicht erneuert werden, ist das ein gewöhnlicher
  Fehler (`calendar_sync.credential_unavailable`). Lässt sich das gespeicherte Token
  mit dem Schlüssel der Installation nicht mehr entschlüsseln (eine Wiederherstellung
  ohne den alten `HERD_SECRET_KEY`), wird das Konto `needs_reconnect` mit
  `calendar_sync.credential_unreadable` (Review R21-5; ebenso ein CalDAV-Passwort);
  fehlt der Schlüssel ganz, scheitert die Runde mit `calendar_sync.secret_key_missing`,
  bis der Betrieb ihn setzt. Token und Geheimnisse stehen nie in
  einem Log, einem Fehler oder einem Code.
- **Wartebitten:** 429 und 403 mit `rateLimitExceeded`/`userRateLimitExceeded`
  warten so lange, wie `Retry-After` sagt (sonst eine Minute; gehalten auf 1 s bis
  1 h, auch eine riesige Zahl), `quotaExceeded`/`dailyLimitExceeded` eine Stunde; 403
  `insufficientPermissions` macht das Konto `needs_reconnect`. 400, 404, 409 und 403
  aus anderem Grund lehnen nur den einen Termin ab (siehe „Ein abgelehnter Termin“);
  jeder andere Status ist `calendar_sync.http_<Status>`, ein gescheiterter
  Verbindungsaufbau `…timeout`, `…blocked`, `…tls` oder `…unreachable`.
- **Grenzen eines Aufrufs (Review 14, R14-1/R14-11):** Jeder Aufruf an Google (eine
  Seite lesen, einen Termin schreiben, die Liste der Kalender) braucht höchstens 50
  Anfragen und endet nach höchstens 50 Sekunden (jede Anfrage bekommt nur die Zeit,
  die bleibt); das liegt unter der Minute, die der Abgleich einem Aufruf gibt.
- **Dasselbe Konto (Review 13c):** Jede Runde fragt zuerst die Kennung des
  Hauptkalenders (`users/me/calendarList/primary`); das Konto hält davon nur einen
  verschlüsselten Fingerabdruck (`calendar_account.identity_digest`: HMAC-SHA-256 mit
  einem aus `HERD_SECRET_KEY` abgeleiteten Schlüssel, nie die Kennung oder Adresse
  selbst) und daneben den kurzen Fingerabdruck des Schlüssels, unter dem er entstand
  (`identity_key`). Die erste Runde nach dem Verbinden merkt ihn sich; stimmt die
  Person später mit einem anderen Google-Konto zu, wird das Konto `needs_reconnect`
  mit `calendar_sync.identity_changed`, bevor etwas gelesen oder geschrieben wird, und
  die Aktivität sagt es; „Kalender wählen“ antwortet dann 502 mit demselben Code.
  Stimmt sie wieder mit dem ersten Konto zu, läuft es weiter.
  - **Schlüsselwechsel:** Ein Fingerabdruck unter `HERD_SECRET_KEY_PREVIOUS` gilt noch
    und wird unter dem neuen Schlüssel neu geschrieben. Einer unter einem Schlüssel,
    der weder der jetzige noch der vorige ist (der alte Schlüssel wurde entfernt,
    bevor das Konto wieder abglich: angehalten, gescheitert, wartend), lässt sich
    nicht mehr prüfen: die nächste Runde merkt sich das Konto neu (wie beim ersten
    Mal) und schreibt `calendar.account_identity_relearned` ins Protokoll, nie
    `identity_changed`. Wer in genau dieser Lage mit einem anderen Konto zustimmt,
    wird also nicht erkannt.
  - **Ohne Schlüssel:** Fehlt `HERD_SECRET_KEY`, scheitert die Runde mit
    `calendar_sync.secret_key_missing` (auch „Kalender wählen“, 502), nie mit
    `identity_changed`.
  - **Bekannte Grenze:** Die Kennung des Hauptkalenders ist die Adresse des Kontos.
    Benennt eine Google-Workspace-Verwaltung die Adresse um, ist es für den Abgleich
    ein anderes Konto (`identity_changed`); die Person verbindet es dann neu (Konto
    trennen und neu verbinden).
- **Lesen:** `events.list` ohne Einzeltermine (eine Serie ist ihr Stammtermin mit
  Ausnahmen), 40 je Seite, mit dem `syncToken` der Verbindung; Googles 410 liest den
  Kalender ganz neu. Ein Einzeltermin kostet keine weitere Anfrage. Jede Serie, die
  eine Seite berührt, wird als ein Objekt ganz gelesen: Stammtermin und Ausnahmen in
  einer Anfrage über ihre `iCalUID` (bis 1.000, gelöschte eingeschlossen); weitere
  Seiten nur, solange der Aufruf Anfragen übrig hat (höchstens 5). Ihr ETag ist ein
  Fingerabdruck über Kennung, ETag und Status aller Teile, so ist die Änderung einer
  Ausnahme eine Änderung der Serie. Eine geänderte Ausnahme wird eine Ausnahme hier,
  eine abgesagte ein EXDATE; eine Ausnahme, die sagt, was ihre Wiederholung sagt, ist
  keine. Was sich nicht lesen lässt (kein Beginn, eine Regel außerhalb der
  unterstützten) oder was Google zu lesen ablehnt, wird übersprungen
  (`skipped_unreadable_remote`) und nie als gelöscht genommen.
  - **Einladung zu einem einzelnen Termin einer fremden Serie (R14-9):** Eine Ausnahme,
    deren Serie nicht in ihrem Kalender liegt, ist ein Einzeltermin unter ihrer eigenen
    Kennung (gezählt `calendar_sync.lone_instance`), nie eine Löschung.
  - **Gezählte Grenzen (R14-13):** Ausnahmen über das Gelesene hinaus
    (`calendar_sync.exceptions_cut`, die Serie gilt dann als verlustbehaftet), eine
    Ausnahme, die Google beim Schreiben nicht kennt (`calendar_sync.instance_missing`),
    eine Kalenderliste über 20 Seiten zu 250 (`calendar_sync.calendar_list_cut`):
    jede steht in `herd_calendar_sync_events_total{kind}`.
  - **Kalender bei Google weg (R14-10):** Antwortet Google auf die Liste eines
    verknüpften Kalenders 404 (gelöscht, nicht mehr freigegeben), wird nur diese
    Verbindung `gone` (gezählt `calendar_sync.calendar_gone`): sie wird nicht mehr
    gelesen, die Termine hier bleiben, die Person erfährt es in der Aktivität („… ist
    dort gelöscht oder nicht mehr freigegeben …“); die anderen Verbindungen und das
    Konto laufen weiter. Ein Moduswechsel liest sie neu.
- **Was übernommen wird:** Titel, Ort, Text (ohne Steuerzeichen, auf die Längen
  gekürzt), Status, `private`/`confidential` als privat, `transparent` als frei,
  Erinnerungen nur, wenn der Termin eigene nennt, die Zeitzone des Termins (sonst die
  des Kalenders), unsere UID (`extendedProperties.private.herdUid`, sonst Googles
  `iCalUID`). Teilnehmende sind Adressen; Ressourcen (Räume) bleiben dort und kommen
  nicht herein. Ihre Antwort ist der Eintrag mit der Adresse des Kontos (der Kennung
  ihres Hauptkalenders, R14-4), nie eine Adresse: er wird ihre Teilnehmerzeile hier
  (als Person) und geht als ihre Antwort zurück. `self` zählt dafür nicht: es nennt
  den Kalender, in dem die Kopie liegt, in einem von einem Kollegen geteilten Kalender
  also ihn; sein Eintrag bleibt dort eine gewöhnliche Adresse. `organizer.self` sagt,
  ob sie den Termin organisiert (I12); einer, den sie nicht organisiert, ist hier nur
  zum Lesen (409 `event.organised_elsewhere`) bis auf ihre Antwort, Erinnerungen und
  „belegt“.
- **Verlustbehaftet gelesen (R14-3):** Hält Google mehr, als hier gelesen wird (mehr
  als 100 Teilnehmende oder einer ohne lesbare Adresse, ein Titel über 300, ein Ort
  über 500, ein Text über 20.000 Zeichen, eine Ausnahme, die sich nicht lesen lässt,
  mehr als 1.000 Ausnahmen oder mehr, als ein Aufruf liest), ist der Termin hier nur
  zum Lesen wie einer, den sie nicht organisiert: jede Änderung außer „belegt“ und
  ihrer Antwort ist 409 `calendar_sync.lossy_read`. Gesendet werden nur diese beiden;
  Google prüft es bei jedem Schreiben am Stand dort erneut, so geht nie etwas
  Gekürztes zurück. Liest eine spätere Runde ihn wieder ganz, ist er wieder frei.
- **Schreiben:** Ein neuer Termin wird mit unserer eigenen Kennung angelegt (Hex der
  Termin-ID plus Generation). Antwortet Google 409, wird gelesen: ist der Termin dort
  gelöscht (Google nimmt eine gelöschte Kennung nie wieder), steigt die Generation und
  er wird neu angelegt; besteht er, war es der eigene frühere Versuch eines verlorenen
  Workers und wird aktualisiert, nie doppelt. Eine Änderung prüft zuerst den ETag der
  Serie (sonst Konflikt wie in „Abgleich“), dann `If-Match` mit dem ETag des
  Stammtermins (412: Konflikt). Ausnahmen gehen an ihre Instanz
  (`<Kennung>_<Beginn in UTC>`), ein EXDATE sagt eine dort gehaltene Ausnahme ab, eine
  aufgegebene Ausnahme kehrt zu ihrer Wiederholung zurück; geschrieben wird nur, was
  sich von Googles Ausnahmen unterscheidet (R14-6), eine unveränderte nie wieder.
  Jede Änderung, die Teilnehmende betrifft, bittet Google, sie zu benachrichtigen
  (`sendUpdates=all`); „belegt“ allein geht mit `sendUpdates=none`. An Google gehen
  nur Adressen, nie Personen oder Agenten des Systems (Entscheidung 15).
  - **In Teilen und nach einem Abbruch (R14-1):** Braucht ein Termin mehr Anfragen,
    als ein Aufruf hat (viele Ausnahmen), geht der Rest in der nächsten Runde, die
    sofort fällig ist. Jedes Senden merkt sich an der Termin-Verbindung, dass es
    begann (`partial`), und erst eine vollständige Antwort löscht das: bricht ein
    Senden ab (eine Wartebitte, ein Fehler, die Zeit), liest die nächste Runde den
    neuen ETag und sendet den Stand von hier noch einmal; der eigene halbe Stand dort
    gilt nie als Änderung bei Google und wird nie ein Konflikt. Eine Ausnahme, die
    Google nicht kennt, lässt die Verbindung ebenso ungesendet und wird jede Runde
    noch einmal versucht.
  - **Abgesagt (R14-2):** Google kennt keinen abgesagten Termin, der sichtbar bleibt:
    sagt sie einen eigenen Termin hier ab, wird er bei Google gelöscht und die
    Termin-Verbindung merkt sich das (`withdrawn`); hier bleibt er abgesagt, Googles
    Grabstein löscht ihn nicht. Findet er wieder statt, wird er bei Google unter der
    nächsten Generation neu angelegt. Ein Termin, der schon abgesagt war, bevor er je
    gesendet wurde, wird gar nicht gesendet.
  - **Nicht von ihr organisiert (I12, R14-7):** Es gehen nur ihre Antwort (ihr eigener
    Teilnehmereintrag) und „belegt“ als `transparency` ihrer Kopie.
- **Ein abgelehnter Termin (R14-10):** Lehnt Google das Schreiben oder Lesen eines
  einzelnen Termins ab (400, 403, 404), wird dieser Termin in dieser Runde aufgegeben
  (gezählt `refused` und `calendar_sync.http_<Status>`) und die Runde geht weiter;
  die nächste Runde versucht ihn wieder. Nur Absagen an das Konto (401 nach dem
  Erneuern, ein widerrufener Zugriff) beenden die Runde.
- **Echte Probe (J6):** Gegen echtes Google wurde noch nicht geprüft; offen sind vor
  allem die Liste mit `iCalUID` und `showDeleted` (Stammtermin samt abgesagten
  Ausnahmen in einer Antwort), das Leeren von `recurrence`, das Löschen der anderen
  Zeitform per PATCH, `transparency` einer Teilnehmerin auf ihrer Kopie und eine
  Einladung zu einem einzelnen Termin einer fremden Serie.

## Spiegelkopien und Einladungen über den Abgleich

Damit eine Person ihre Termine auch in ihrem verbundenen Kalender sieht (Task 16,
Entscheidung 15, I17), wählt sie je Konto ein **Ziel für Einladungen**: einen
Kalender dieses Kontos, der in beide Richtungen abgeglichen wird.

- **Ziel wählen** (`PUT /api/calendar/accounts/<id>/copy-target` mit `link_id` oder
  `null` und der gelesenen `version` des Kontos; 409
  `calendar_sync.account_version_conflict`). Das Ziel muss eine Verbindung desselben
  Kontos sein (sonst 422 `calendar_sync.copy_target_invalid`, auch für eine fremde
  oder unbekannte), `two_way` (sonst 409 `calendar_sync.copy_target_not_two_way`) und
  `ok` (409 `calendar_sync.copy_target_unavailable` mit `details.state` für eine
  Verbindung `too_large` oder `gone`, dorthin wird nichts gesendet). Wird das Ziel
  `too_large` oder `gone`, löst die Runde es (im Audit mit `reason`) und gibt seine
  Kopien auf. Ein Ziel zu wählen verlangt `calendar.sync`, es zu lösen nicht. Die Antwort ist das
  Konto (`copy_link_id`); die Änderung erhöht seine Version, macht es sofort fällig
  und steht im Audit (`calendar.copy_target_set` mit der Verbindungs-ID, `null` beim
  Lösen; ebenso, wenn das Ziel mit seiner Verbindung oder seinem Konto geht).
- **Das Ziel bleibt `two_way`:** Den Modus der Ziel-Verbindung zu ändern ist 409
  `calendar_sync.copy_target_mode` („Wähle zuerst ein anderes Ziel für die
  Einladungen“). Erst ein anderes Ziel oder keines, dann der Modus.
- **Was kopiert wird:** jeder Termin (Serie oder einzelner Termin), den sie
  organisiert oder zu dem sie eingeladen ist und nicht abgesagt hat, den sie nach der
  Regel der Listen ganz sieht (nie durch Admin-Rechte), der stattfindet, vor höchstens
  einem Jahr endete, in keinem Kalender dieses Kontos liegt und dessen UID kein
  Termin des Ziel-Kalenders schon trägt (etwa eine Einladung, die per Mail dort
  ankam: eine Kopie daneben wäre doppelt). Ist sie nur zu einem Vorkommen einer Serie
  eingeladen (einer Ausnahme, die sie weder organisiert noch deren Serie sie
  eingeladen ist), wird dieses Vorkommen als einzelner Termin kopiert, unter eigener
  Kennung und eigener UID; wird sie später zur ganzen Serie eingeladen, tritt die
  Kopie der Serie an seine Stelle. Eine Kopie zeigt den Termin, wie sie ihn sieht: ein
  Vorkommen, das sie nicht ganz sieht (eine private Ausnahme, zu der sie nicht
  eingeladen ist), geht als ausgelassenes Datum (EXDATE), nie mit Inhalt. Eine Kopie
  trägt keine Eingeladenen, keine Antwort, keine fremde Organisatorin und keine
  Erinnerungen; ist `HERD_PUBLIC_URL` gesetzt, steht am Ende ihres Textes die Adresse
  des Termins hier (`/calendar?event=<id>`, siehe „Betrieb“). Eine Kopie zählt nicht
  zu den Terminen ihrer Verbindung (`MAX_LINK_EVENTS`).
- **Eine Kennung je Konto** (Modulprüfung M10b, B-1): Eine Kopie geht unter einer
  Kennung, die Konto und Termin nennt (`v` und ein Digest in base32hex, dann die
  Generation; `sync/remote_ids.py`), nie unter der des Termins selbst: verknüpfen
  mehrere Personen einen Kalender (ein Teamkalender), hält jede ihre eigene Kopie, und
  keine fällt mit dem Objekt des Termins zusammen. Sie trägt die Marke ihres Kontos
  (Google: `extendedProperties.private.herdCopy`, CalDAV: `X-HERD-COPY`, ein Digest,
  nie eine ID). Ältere Kopien behalten ihre Kennung bis zu ihrer nächsten Generation;
  eine gemerkte Löschung unter einer Kennung, die wieder vergeben wird, wird vergessen.
- **Nur nach außen:** Die Kopie folgt dem Termin hier und wird immer ganz geschrieben.
  Eine Änderung dort wird in der nächsten Runde überschrieben; zurückgelesen wird eine
  Kopie nie zum Termin des gespiegelten Kalenders und nie zum Konflikt, auch nicht die
  Kopie eines anderen Kontos (gezählt `skipped_foreign_copy`). Hält der Anbieter unter
  der Kennung einer Kopie schon ein Objekt, wird es gelesen: trägt es die Marke dieses
  Kontos, ist es die eigene Kopie (eine verlorene Antwort oder eine Kopie, deren
  Löschung noch wartete, als sie wieder fällig wurde) und wird mit ihrem ETag
  überschrieben (bei CalDAV seit der Nachprüfung RC-M10b-2); ein Objekt, das nicht
  unsere Marke trägt, wird nie überschrieben (gezählt `calendar_sync.copy_id_taken`); hält ein CalDAV-Server unter
  der UID der Kopie schon ein anderes Objekt, ebenso nicht (gezählt
  `calendar_sync.copy_uid_taken`).
- **Dort gelöscht:** Löscht eine Eingeladene ihre Kopie beim Anbieter, gilt das als
  Absage (die Organisatorin erfährt es wie bei jeder Absage), und es kommt keine neue
  Kopie, aber nur, solange die Kopie in diesem Ziel noch fällig ist: ist sie es nicht
  mehr (abgesagt, ausgeladen, das Ziel gewechselt), geht nur ihre Verknüpfung. Lehnt
  das System die Absage ab (etwa eine fehlende Sicht), wird das gezählt
  (`copy_decline_refused`) und die Verknüpfung geht; die nächste Runde legt die Kopie
  wieder an. Schrieb gleichzeitig jemand den Termin (409), bleibt alles, wie es war,
  und die nächste Runde liest die Löschung erneut (`copy_decline_later`). Löscht die
  Organisatorin ihre Kopie, bleibt sie gelöscht, bis sich der Termin hier ändert; dann
  wird sie neu angelegt (unter der nächsten Generation der Kennung).
- **Gelöscht werden Kopien immer, nie vergessen:** Was eine Kopie hier wegnimmt,
  merkt sich zuerst ihr Objekt beim Anbieter in der Tabelle `calendar_remote_deletion`
  (das Konto, der entfernte Kalender, die entfernte Kennung und das letzte ETag; je
  Löschung eine Anweisung, gleich wie viele Termine), weckt das Konto über das
  Outbox-Ereignis `calendar_sync.copies_withdrawn` (nur Konto-IDs; der Handler
  `calendar_sync_wake` holt die Konten vor, nie vor `not_before`), und die nächste
  Runde des Kontos löscht es beim Anbieter: am Anfang und am Ende jeder Runde
  höchstens 100, mit `If-Match` des ETags, wo eines bekannt ist (dort geändert: die
  Löschung steht trotzdem), ein 404/410 gilt als erledigt. Lehnt der Anbieter das
  Löschen für dieses Objekt ab (bei CalDAV 403, 405 oder 423, etwa ein Kalender, der
  für sie nur noch lesbar ist), wird die Zeile aufgegeben und gezählt
  (`remote_deletion_refused`; das Objekt bleibt dort); eine vorübergehende Störung
  (der Anbieter nicht erreichbar, eine Wartezeit, die Zeit) lässt sie und die übrigen
  für die nächste reguläre Runde (`remote_deletion_waiting`). Keines von beiden lässt
  die Runde scheitern oder hält sie davon ab, die Verbindungen zu lesen und zu
  senden. Das gilt, wenn der Termin
  ganz gelöscht wird (auch beim Leeren eines verbundenen Kalenders), wenn sein
  Grabstein nach 30 Tagen geht (eine Kopie hält nie einen Grabstein), wenn sein
  Kalender archiviert wird, wenn sie absagt, die volle Sicht verliert, ausgeladen
  wird, der Termin abgesagt wird (`copy_no_longer_due`: die Runde, die es bemerkt,
  löscht die Kopie noch selbst) und wenn das Ziel gelöst oder gewechselt wird (sofort,
  solange die Verbindung noch schreibt). Eine gemerkte Löschung bleibt höchstens 30
  Tage (`core/retention.py`); was bis dahin nicht gelöscht werden konnte, bleibt beim
  Anbieter.
- **Verbindung lösen, Konto trennen:** Wird die Ziel-Verbindung gelöst, gehen ihre
  Kopien sofort in die Tabelle, und die nächste Runde des Kontos löscht sie (das
  Konto bleibt ja). Wird das Konto getrennt, gibt es zuerst seine Kopien auf (das
  Ziel gelöst und im Audit, alle Kopien in die Tabelle, ihre Verknüpfungen weg) und
  speichert das, bevor etwas gesendet wird; dann löscht die Anfrage sie beim
  Anbieter, solange der Zugang noch geht: höchstens 50, alle zusammen (der Zugang
  samt Erneuern eingeschlossen) innerhalb der 60 Sekunden eines Anbieter-Aufrufs,
  nur wenn die Grenze ihrer Anfragen an Anbieter (30 in 10 Minuten) noch eine zulässt
  (sie zählt als eine), ohne offene Transaktion; eine Kopie, deren Löschen der
  Anbieter für sie ablehnt, wird übergangen. Bricht das Trennen danach ab, bleibt das
  Konto mit den gemerkten Löschungen, und seine nächste Runde löscht den Rest; nie
  liest sie eine Kopie als von ihr gelöscht (keine Absage). Geht das Konto, geht es
  in jedem Fall jetzt: was dabei nicht gelöscht wird (mehr als 50, eine Störung, die
  Zeit, die Grenze, ein Anbieter, den diese Installation nicht bedient), bleibt beim
  Anbieter stehen, und hier kann es niemand mehr löschen.
- **Bekannte UID:** Liest eine Runde im Ziel (nur dort) einen neuen Termin, dessen
  UID einen Termin außerhalb ihrer verbundenen Kalender nennt, an dem sie teilnimmt
  (z. B. eine Einladung, die per Mail schon dort ankam), wird er als ihre Kopie
  verknüpft statt als zweiter Termin angelegt. So ein Termin gehört nicht uns (die
  Verknüpfung merkt sich das, `copy_ours` falsch): er wird nie geschrieben oder dort
  gelöscht, nur verknüpft gehalten, solange sie teilnimmt; nimmt sie nicht mehr teil
  oder ist die Verbindung kein Ziel mehr, geht die Verknüpfung, und die nächste Runde
  liest ihn als gewöhnlichen Termin des Kalenders. Löscht sie ihn dort, geht nur die
  Verknüpfung (keine Absage); nimmt sie weiter teil, legt die nächste Runde dann
  unsere eigene Kopie an seine Stelle. Google gibt einer per `sendUpdates` verschickten
  Einladung meist eine eigene UID; die Verknüpfung greift vor allem bei CalDAV und
  Importen.
- **Einladungen an Adressen (Entscheidung 7):** Liegt ein Termin in einem
  Google-Kalender ihres persönlichen Bereichs, den sie in beide Richtungen
  abgleicht, gehen seine Adressen mit `sendUpdates=all` zu Google, und Google lädt sie
  ein. `delivery` ist `provider` („über Google zugestellt“), solange das Konto
  aktiv ist und Google den Termin hält (seine Verknüpfung abgeglichen); `pending`
  („wird über Google zugestellt“, ohne den Rat, den Termin selbst weiterzugeben), solange
  die nächste Runde ihn erst senden wird (ein neuer oder geänderter Termin); hat die
  Runde ihn gesendet, meldet sie den Termin, und ein offener Termin-Dialog zeigt
  „über Google zugestellt“ (M10b-C-2). Sonst, bei CalDAV (verschickt keine
  Einladungen) und in einem nur gelesenen Kalender bleibt es bei `not_sent` mit dem
  Link auf die `.ics`-Datei.
- **Wann:** Jede Änderung eines Termins weckt die Konten mit Ziel aller Beteiligten
  (Organisatorin und eingeladene Personen, auch die einer Ausnahme) sofort; eine Runde
  legt höchstens so viele Kopien an, wie neben den eigenen Änderungen in ihre 200
  passen, und läuft sonst gleich weiter.

### Betrieb der Spiegelkopien

- Ohne `HERD_PUBLIC_URL` tragen Kopien keinen Verweis auf den Termin hier: die
  Adresse lässt sich nicht bilden. Eine Installation, in der Personen Ziele für
  Einladungen wählen, setzt sie, und zwar dort, wo die Kopien entstehen: beim
  **Worker** (Rolle `all` und der Docker-Server-Stack haben sie ohnehin; `compose.nodes.yml`
  reicht sie dem Dienst `worker` durch, der Chart mit `publicUrl` auch dem
  Worker-Deployment). Wird sie später gesetzt, ändert sich der Text jeder Kopie, und
  jede wird einmal neu gesendet.
- Kopien und gemerkte Löschungen laufen in den Runden des Workers
  (`HERD_CALENDAR_SYNC_MINUTES`); ein Konto mit gemerkten Löschungen ist sofort
  fällig, außer eine scheiterte in dieser Runde vorübergehend (dann zur nächsten
  regulären Runde). Die Runden zählen `herd_calendar_sync_events_total{kind}` u. a.
  mit `copy`, `copy_withdrawn`, `remote_deletion_refused`, `remote_deletion_waiting`,
  `copy_no_longer_due`, `copy_declined`, `copy_decline_later` und
  `copy_decline_refused`.
- Eine ganze Löschung hier (eine Runde, die einen dort gelöschten Termin löscht, das
  Leeren eines Kalenders) sperrt zuerst die Verknüpfungen der Kopien des Termins,
  dann den Termin, wie es auch die Runden der Eingeladenen tun; so warten beide
  nicht im Kreis. Beendet PostgreSQL doch einmal eine von zwei Transaktionen, scheitert
  diese Runde einmal und gelingt bei der nächsten.
