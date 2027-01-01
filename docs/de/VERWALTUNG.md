# Die App für ein Team einrichten

[English](../ADMINISTRATION.md) · **Deutsch**

Diese Anleitung ist für die Eigentümerin und die Administratoren einer Installation. Sie
geht die Verwaltung einmal durch, in der Reihenfolge, in der eine neue Installation sie
braucht: Personen, Anmeldung, Bereiche, KI und Agenten, Kalender, Drive und E-Mail,
Sicherungen und der Blick auf das Ganze. Jeder Schritt nennt, wo er in der Oberfläche
liegt, und verweist auf das Dokument mit den Einzelheiten. Wie man die App selbst
installiert, steht in der [Installation](INSTALLATION.md); was Personen mit der App tun,
in der [Benutzung](BENUTZUNG.md).

- [Wer was darf](#wer-was-darf)
- [1. Die erste Person und „Erste Schritte“](#1-die-erste-person-und-erste-schritte)
- [2. Personen und Gruppen](#2-personen-und-gruppen)
- [3. Anmeldung](#3-anmeldung)
- [4. Bereiche](#4-bereiche)
- [5. KI und Agenten](#5-ki-und-agenten)
- [6. Kalender, Google Drive, E-Mail und Obsidian](#6-kalender-google-drive-e-mail-und-obsidian)
- [7. Dateien: PDF, Office und Suche nach Bedeutung](#7-dateien-pdf-office-und-suche-nach-bedeutung)
- [8. Sicherungen und Demo-Daten](#8-sicherungen-und-demo-daten)
- [9. Den Überblick behalten](#9-den-überblick-behalten)
- [Auf einen Blick](#auf-einen-blick)

![Die Übersicht der Verwaltung: eine Karte für jede Seite, die die Person öffnen darf](../images/tour/de/34-administration.webp)

## Wer was darf

Jede Person hat in der Installation eine Rolle:

| Rolle | Was sie darf |
|---|---|
| **Eigentümer** | alles, auch Sicherungen, Wiederherstellen und die Demo-Daten; die erste Person ist Eigentümer |
| **Administrator** | die Verwaltung außer den Sicherungen: Personen, Teams und Gruppen, Anmeldung, KI, Agenten, Kalender-Einstellungen, Integrationen, Protokoll |
| **Mitglied** | arbeitet in den Bereichen, zu denen es gehört, und im eigenen persönlichen Bereich |
| **Gast** | nur die Bereiche, in die er eingeladen ist; verbindet keine Kalender, kein Drive und keine Postfächer |

In jedem Bereich hat eine Person oder Gruppe eine eigene Rolle: **Leser**, **Autor**,
**Moderator** oder **Verwalter**. Die Rolle im Bereich entscheidet, was jemand dort tun
darf; die Rolle in der Installation verleiht keine Rechte in einem Bereich, nur können
Administratoren einen Bereich, dem sie nicht angehören, erreichen, indem sie ihn benennen,
und dieser Zugriff steht im Protokoll.

Jede Rolle im Bereich hat alles der Rolle über ihr in dieser Tabelle:

| Rolle im Bereich | Was sie dazu darf |
|---|---|
| **Leser** | liest Seiten, Tickets und Kalender; schreibt und reagiert in den Kanälen des Bereichs; öffnet Drive-Dateien über die Verbindung des Bereichs |
| **Autor** | schreibt und bearbeitet Seiten (auch Entwürfe) und Tickets, nimmt sich ein freies Ticket, legt Termine an und ändert sie; liest und sendet aus dem Team-Postfach |
| **Moderator** | veröffentlicht Entwürfe anderer, legt Seiten in den Papierkorb und holt sie zurück, pflegt die Tags und Skills des Bereichs; verwaltet Kanäle und löscht Beiträge anderer; weist Tickets zu; legt Kalender an, importiert und archiviert sie; verbindet Drive und Team-Postfach des Bereichs und schaltet dessen Eingang |
| **Verwalter** | Einstellungen und Mitglieder des Bereichs: wer mit welcher Rolle dazugehört, die KI-Richtlinie, die Schreibregel für Agenten, die Prüffrist |

Mitglieder und Administratoren lesen jeden **offenen** Bereich (wie „Allgemein“) als Leser,
ohne hinzugefügt zu sein; Gäste sehen nur die Bereiche, zu denen sie gehören. Jede neue
Person hat außerdem einen eigenen persönlichen Bereich. Agenten bekommen Rollen in
Bereichen wie Menschen, zusätzlich zu ihrer eigenen Stufe ([AGENTEN.md](AGENTEN.md)).

Die Verwaltung ist der Eintrag **Verwaltung** unten in der Seitenleiste. Sie zeigt nur die
Seiten, die die Person öffnen darf, geordnet nach Themen: Personen und Zugang, Künstliche
Intelligenz, Verbundene Dienste, Inhalte und Kontrolle, Betrieb. Solange Sie dort sind,
führt die Seitenleiste diese Seiten auf; „Zurück zur App“ ganz oben bringt Sie dorthin,
wo Sie herkamen.

## 1. Die erste Person und „Erste Schritte“

Eine frische Installation öffnet die **Einrichtung**: der Einrichtungscode aus der Ausgabe
des Starts, der Name der Organisation und das eigene Konto
([Anmeldung](ANMELDUNG.md#die-erste-person)). Ihre letzte Seite, **„Erste Schritte“**,
bleibt als erste Karte der Verwaltung erreichbar. Sie listet die Schritte unten und hakt
jeden ab, sobald die App ihn erledigt sieht (eine zweite Person, ein Anmeldeanbieter, der
eigene zweite Faktor, eine KI-Verbindung, eine Sicherung).

**Zuerst das eigene Konto schützen:** im Menü oben rechts, **Profil und Einstellungen**,
den zweiten Faktor (eine Authenticator-App) einrichten und die Wiederherstellungscodes
aufbewahren ([Zweiter Faktor](ANMELDUNG.md#zweiter-faktor-totp)).

## 2. Personen und Gruppen

**Verwaltung → Personen** zeigt alle mit Rolle, Zustand und letzter Anmeldung.

![Verwaltung → Personen: die Personen mit ihrer Rolle, ihrem Zustand und ihrer letzten Anmeldung](../images/tour/de/41-people.webp)

- **„Person anlegen“**: Name, E-Mail-Adresse, ein erstes Passwort und die Rolle. Sagen
  Sie der Person ihr Passwort auf einem anderen Weg; sie ändert es in ihrem Profil.
- **„Bearbeiten“** ändert Name, Rolle oder Passwort. Im Menü „Weitere Aktionen“ neben
  der Person beendet **„Überall abmelden“** ihre Sitzungen, und **„Deaktivieren“** sperrt
  das Konto (ihre Inhalte bleiben, Verbindungen ruhen).
- **„Wartet auf Freigabe“** zeigt Konten, die Personen selbst über Google oder einen
  anderen Anbieter angelegt haben. Sie kommen erst hinein, wenn ein Administrator sie
  freigibt ([Selbstregistrierung](ANMELDUNG.md#selbstregistrierung-und-freigabe)).
- Wer den zweiten Faktor verloren hat, bekommt ihn unter „Bearbeiten“ zurückgesetzt.
- Jede Person stellt sich selbst vor: Bild, Name, Position und Vorstellung ändert sie
  unter **Profil und Einstellungen**, und die Seite **„Personen“** zeigt sie allen außer
  Gästen ([Dein Profil](BENUTZUNG.md#dein-profil)). Das Protokoll hält einen
  geänderten Namen vorher und nachher fest, beim Übrigen nur, dass es sich geändert hat.

**Verwaltung → Teams und Gruppen** fasst Personen zusammen.

Ein **Team** ist ein Teil Ihrer Firma, etwa „IT“ oder „Marketing“. **„Team anlegen“**
erledigt alles in einem Schritt: ein Name, die Personen und der Bereich, in dem sie
gemeinsam arbeiten, mit allem, was ein Bereich hat (Seiten, Tickets, Kanäle, Kalender).
Statt eines neuen Bereichs kann das Team auch einen vorhandenen nehmen oder vorerst keinen.
Sie wählen außerdem, was die Personen des Teams dort dürfen.

- Wer ins Team kommt, hat sofort Zugang zu seinen Bereichen; wer es verlässt, verliert ihn.
  Beides geschieht auf der Seite des Teams.
- Ein Team kann mehrere Bereiche haben. Seine Seite zeigt sie und legt weitere an; einem
  vorhandenen Bereich geben Sie das Team in seinen **„Einstellungen“**.
- Die Seite **„Bereiche“** und die Seitenleiste zeigen die Bereiche unter ihrem Team. Die
  Seite **„Personen“** zeigt, wer zu welchem Team gehört, und lässt sich auf eines eingrenzen.
- Löschen Sie ein Team, bleiben seine Bereiche mit ihrem Inhalt. Wer nur über das Team
  Zugang hatte, sieht sie nicht mehr.

Eine **Gruppe** regelt nur den Zugang, etwa „Betriebsrat“ oder „Frühschicht“: Sie kann mit
einer Rolle Mitglied eines Bereichs sein, aber nichts wird nach ihr geordnet, und die Seite
„Personen“ zeigt nicht, wer dazugehört. Den Namen einer Gruppe findet, wer Mitglieder in einen
Bereich aufnehmen kann. Aus einer Gruppe wird ein Team und aus einem Team wieder eine
Gruppe mit **„Als Team führen“** unter **„Bearbeiten“**; alle behalten ihren Zugang.

## 3. Anmeldung

Ohne weiteres melden sich Personen mit E-Mail-Adresse und Passwort an, und jede kann einen
zweiten Faktor hinzufügen. **Verwaltung → Anmeldung** fügt Anbieter hinzu:

- **„Google hinzufügen“** für die Anmeldung mit einem Google-Konto; die Schritte bei
  Google stehen in [Google einrichten](GOOGLE.md).
- **„Anderen Anbieter hinzufügen“** für jeden OpenID-Connect-Anbieter (Microsoft Entra
  ID, Keycloak, Authentik und andere) ([Allgemeiner Anbieter](ANMELDUNG.md#allgemeiner-anbieter)).

Für jeden Anbieter entscheiden Sie, ob sich Personen ohne Konto selbst registrieren dürfen
und nur mit welchen E-Mail-Domains. Jedes solche Konto wartet auf Ihre Freigabe
(Schritt 2).

![Verwaltung → Anmeldung: noch kein Anbieter; „Google hinzufügen“ und „Anderen Anbieter hinzufügen“](../images/tour/de/49-sign-in-providers.webp)

## 4. Bereiche

Ein Bereich enthält Wiki, Tickets, Board, Kalender, Dateien und Kanäle eines Teams.
„Allgemein“ gibt es von Anfang an; weitere legt jede Person außer Gästen auf der Seite
**Alle Bereiche** an (Seitenleiste, am Ende von „Bereiche“; „Bereich anlegen“): einen
**Team**-Bereich für benannte Mitglieder oder einen **offenen** Bereich, den jedes Mitglied der Installation lesen kann. Außerdem hat
jede Person von Anfang an einen persönlichen Bereich („Mein Bereich“) für eigene Notizen
und Dateien; außer ihr können ihn nur Administratoren sehen.

Auf der Seite des Bereichs zeigt **„Mitglieder und Einstellungen“** denen, die ihn verwalten, die
Mitglieder und die eigenen Einstellungen des Bereichs:

![Mitglieder und Einstellungen eines Bereichs: die Mitglieder mit ihren Rollen, ein Mitglied hinzufügen, die Tags des Bereichs, die Ticket-Status und das Google Drive des Bereichs](../images/tour/de/42-space-settings.webp)

- **Mitglieder**: Personen oder Gruppen mit einer Rolle hinzufügen, ändern oder
  entfernen. Die App fragt, bevor sie jemanden entfernt, bevor sie jemanden zum Verwalter
  macht und bevor Sie Ihre eigene Rolle senken.
- **„Einstellungen“**:
  - die **KI-Richtlinie**: ob KI diesen Bereich überhaupt lesen darf („Keine KI“), nur
    über Verbindungen mit gewählten Datenorten oder über jede Verbindung
    ([KI-Richtlinie](KI.md#ki-richtlinie-je-bereich-und-ki-sperre));
  - was **Agenten** hier schreiben dürfen: direkt oder nur als Vorschläge, die jemand
    annimmt;
  - die **Prüffrist** für Seiten: nach welcher Zeit eine Seite als veraltet gilt und
    ihr Autor erinnert wird.
- **Tags** des Bereichs und die **Ticket-Status** (die Spalten des Boards; die Kategorie
  jedes Status entscheidet, was als offen, in Arbeit oder erledigt gilt).
- Für Team- und offene Bereiche: die **Google-Drive**-Verbindung des Bereichs und seine
  **Team-Postfächer** (Schritt 6).

Jedes Mitglied sieht die KI-Richtlinie, die Schreibregel für Agenten und die
Prüffrist seines Bereichs; so muss niemand raten, was KI dort lesen darf.

Jeder Bereich bietet **Whiteboards** zum Sammeln von Ideen; „Verwaltung → Whiteboards“ schaltet
sie für alle aus ([Whiteboards](WHITEBOARDS.md#für-die-verwaltung)).

## 5. KI und Agenten

Die App funktioniert ohne KI: Wiki, Tickets, Nachrichten, Kalender und Suche laufen auch
ohne sie. Für KI:

1. **Verwaltung → KI-Einstellungen → Verbindungen**: „Verbindung einrichten“ mit Adresse und Schlüssel
   des Anbieters (OpenAI, ein OpenAI-kompatibler Dienst oder ein lokaler), seinem
   **Datenort** (wo der Anbieter die Daten verarbeitet) und auf Wunsch seinen Preisen.
   „Modelle abrufen“. Der Schlüssel wird verschlüsselt gespeichert oder als
   Umgebungsvariable benannt ([Schlüssel](KI.md#schlüssel)).
2. **Zuordnung**: ein Modell als Standard der Organisation wählen, bei Bedarf weitere je
   Gruppe oder Person. Nur Personen mit zugewiesenem Modell nutzen überhaupt KI
   ([Wer nutzt welches Modell](KI.md#wer-nutzt-welches-modell-apiaiassignments-aimanage)).
3. **Verbrauch und Limits**: eine Grenze je Tag für die Organisation, eine Person oder einen Agenten
   ([Budgets](KI.md#budgets-apiaibudgets-aimanage)) und was schon verbraucht
   wurde.
4. **Verwaltung → KI-Chat**: Der Chat, den alle mit einem Modell ohne Agenten nutzen
   können, ist von Anfang an ein; hier schalten Sie ihn ab oder legen je Gebiet fest, ob er liest, nach Rückfrage ändert oder gleich
   ([KI-Chat](CHAT.md#für-die-verwaltung)). Was KI nicht sehen darf, sperren Sie an Ort und
   Stelle: einen Bereich, eine Seite mit allem darunter, eine Datei ([Wissen vor KI
   schützen](CHAT.md#wissen-vor-ki-schützen)).
5. **Verwaltung → Agenten**: „Agent anlegen“ fragt Name, Beschreibung und Status; alles
   andere steht danach auf der Seite des Agenten: Anweisungen, die **Wissensbereiche**, die
   er sieht (auch, ob er die offenen Bereiche liest), Autonomiestufe (lesen, vorschlagen,
   schreiben) und Werkzeuge, Skills, wann er aktiv wird, und das Modell ([Einen Agenten
   einrichten](AGENTEN.md#einen-agenten-einrichten)). Ein Agent wird
   wie eine Person Mitglied von Bereichen, mit einer Rolle im Bereich. Schreibende
   Werkzeuge, die das Haus verlassen (Personen von außen einladen, einen externen
   Server aufrufen), warten immer auf die Freigabe einer Person. Das gilt auch für das
   Senden einer E-Mail, es sei denn, die Person, der das Postfach gehört, hat es ohne Nachfrage erlaubt ([Stufen und
   Werkzeugfreigaben](AGENTEN.md#stufen-und-werkzeugfreigaben)). „Arbeitet selbstständig“,
   anfangs aus, lässt einen Agenten seine Stufe nutzen, ohne jedes Mal zu fragen; lesen Sie
   vorher [das Risiko](AGENTEN.md#agenten-die-selbstständig-arbeiten). „Von KI pflegen
   lassen …“ im Menü eines Bereichs richtet einen Agenten für sein Wiki ein; Sie müssen
   dafür Mitglied des Bereichs sein ([KI-Pflege](WIKI-PFLEGE.md)).
6. **Verwaltung → Skills**: Anleitungen, die Agenten nutzen können. **„Aus Bibliothek …“**
   bietet 40 fertige Skills (Besprechungsnotizen, Reviews, Recherche und mehr) zum
   Übernehmen an.
7. **MCP** (wenn Sie es nutzen), in den KI-Seiten der Verwaltung: Zugang für Claude Code,
   Codex und andere Programme, externe Server, deren Werkzeuge Agenten aufrufen dürfen,
   und Verbindungen ([MCP](MCP.md)). Ein eigener Schalter, anfangs aus, lässt Personen
   aus einem solchen Programm [Agenten
   beauftragen](MCP.md#agenten-beauftragen); das verbraucht KI-Budget.

![Verwaltung → KI-Einstellungen: eine Verbindung mit ihrem Datenort und ihren Modellen](../images/tour/de/36-ai-connections.webp)

![Verwaltung: der KI-Chat mit seinem Schalter und dem, was er je Gebiet darf](../images/tour/de/65-ai-chat-settings.webp)

So sieht eine Freigabe für die Person aus, die den Agenten gefragt hat:

![Ein Agent fragt zuerst: die Freigabekarte im Gespräch mit „Freigeben“ und „Ablehnen“](../images/tour/de/46-agent-release.webp)

## 6. Kalender, Google Drive, E-Mail und Obsidian

Alle sind zu Beginn ausgeschaltet, weil mit ihnen Daten das Haus verlassen.

- **Verwaltung → Kalender-Einstellungen**: „Eigene Kalender verbinden“ (Google Kalender
  und CalDAV-Server wie Nextcloud) und „Feeds für andere Kalender-Apps“. Für Google
  Kalender legen Sie dort eine Google-App an
  ([Kalender](KALENDER.md#für-die-verwaltung-eine-google-app-einrichten)).
- **Verwaltung → Integrationen**: die Schalter „Google Drive“ und „E-Mail“, die
  Google-Apps für Drive und für Gmail und die Übersichten aller Verbindungen und Postfächer
  ([Drive](DRIVE.md#für-die-verwaltung), [E-Mail](MAIL.md#für-die-verwaltung)). Postfächer
  über IMAP und SMTP brauchen keine Google-App.
- **„Obsidian“** auf derselben Seite: Personen dürfen einen Ordner ihres Obsidian-Vaults mit
  einem Bereich verbinden. Ausschalten beendet jede Verbindung für immer; die Notizen bleiben
  auf beiden Seiten ([Obsidian](OBSIDIAN.md#für-die-verwaltung)).

Alle Google-Teile können sich ein Projekt und einen Client bei Google teilen; wie man ihn
einrichtet und was Googles Prüfung für den Zugriff auf Drive und Gmail für Sie bedeutet,
steht in [Google einrichten](GOOGLE.md).

Die Verwaltung sieht Verbindungen mit ihrem Zustand, nie ihre Inhalte: keine Titel
persönlicher Termine, keine Dateinamen, keine E-Mails.

![Verwaltung → Integrationen: die Schalter für Drive und E-Mail, die Google-Apps und die Verbindungen](../images/tour/de/35-integrations.webp)

## 7. Dateien: PDF, Office und Suche nach Bedeutung

Den Text angehängter PDF-, Word-, Excel- und PowerPoint-Dateien liest die App ohne jede
Einstellung, und er ist durchsuchbar. Zwei Teile sind zunächst aus. Den ersten schaltet ein,
wer die Installation betreibt; den zweiten installieren Sie in der Regel in der Oberfläche:

- **Scans und Tabellen in PDFs** brauchen Texterkennung und mehr Speicher, in einem
  zusätzlichen Container, der Rolle `convert`
  ([PDF- und Office-Dateien](WIKI.md#pdf--und-office-dateien-die-rolle-convert)). Ohne ihn
  bleibt ein gescanntes PDF ein einfacher Download, und eine Tabelle in einem PDF wird als
  Textzeilen gelesen.
- Die **Suche nach Bedeutung** braucht ein lokales Modell (313 MB). Installieren
  Sie es unter **Verwaltung → KI-Einstellungen → Semantischer Index** mit „Modell installieren“: Die
  Seite sagt vorher, was von huggingface.co geladen wird und ob der Server den Speicher
  hat (etwa 1 GB frei), und zeigt den Fortschritt; der Index baut sich danach von
  selbst auf. Mit ihm findet die Suche auch Seiten, Tickets und Dateien, die dasselbe mit
  anderen Worten sagen ([Der semantische Index](KI.md#der-semantische-index)). Die Seite
  zeigt auch, wie weit der Index ist; „Neu indexieren“ baut einen neuen neben dem, der in
  Gebrauch ist. In einer Installation aus mehreren Prozessen holt der Betrieb das Modell,
  und die Seite sagt es.

Keiner der beiden schickt Ihre Inhalte an einen Dienst außerhalb: beide laufen auf Ihrem eigenen
Server.

## 8. Sicherungen und Demo-Daten

**Verwaltung → Sicherung** (nur Eigentümer):

![Verwaltung → Sicherung: der Plan, die Sicherungen, die Archive und die Demo-Daten](../images/tour/de/47-backup.webp)

- Der **Plan** kommt aus den Einstellungen der Installation: ohne weiteres jeden Tag um
  02:30 UTC, aufbewahrt werden 7 tägliche, 4 wöchentliche und 6 monatliche Archive. Eine
  Kopie an einem anderen Ort (Offsite) richtet ein, wer die Installation betreibt
  ([Zeitplan, Aufbewahrung, Offsite](SICHERUNG.md#zeitplan-aufbewahrung-offsite)).
- **„Jetzt sichern“** legt sofort ein Archiv an; **„Herunterladen“** holt eines. Bewahren
  Sie ab und zu eines außerhalb des Servers auf, zusammen mit dem Schlüssel der
  Installation: ohne den Schlüssel lassen sich die gespeicherten Geheimnisse eines Archivs
  nicht mehr lesen.
- **„Kopien in Google Drive“** kopiert jede neue Sicherung von selbst verschlüsselt in ein
  Google-Konto. Bewahren Sie den Wiederherstellungsschlüssel dazu nicht auf dem Server auf
  ([Kopien in Google Drive](SICHERUNG.md#kopien-in-google-drive)).
- **„Archiv hochladen“** und das Wiederherstellen ersetzen alles in der Installation durch
  den Stand des Archivs; die App sichert vorher den jetzigen Stand
  ([In der Verwaltung](SICHERUNG.md#in-der-verwaltung)).
- **Demo-Daten** füllen eine Testinstallation mit einer kleinen Firma: sechs
  Personen und die Teams „Team Nord“ und „Kundenservice“. Lassen Sie sie auf einer Installation mit echten Daten weg
  ([Demo-Daten](SICHERUNG.md#demo-daten)).

## 9. Den Überblick behalten

- **Verwaltung → Protokoll**: wer was wann geändert hat, das Neueste zuerst, nach Person
  und Aktion gefiltert. Inhalte (Nachrichten, Seitentext, E-Mails) stehen nie darin, nur
  was getan wurde und die IDs.

  ![Verwaltung → Protokoll: Zeit, Person, Aktion, was sie betrifft und die Einzelheiten](../images/tour/de/48-audit.webp)

- **Verwaltung → Einsicht in Direktnachrichten**: ein Administrator darf ein direktes
  Gespräch für 60 Minuten lesen, nur mit einer Begründung; jede Einsicht steht mit ihrer
  Begründung im Protokoll, und die Beteiligten sehen, dass und wann sie geschah
  ([Einsicht](NACHRICHTEN.md#einsicht-in-direktnachrichten)).
- **Verwaltung → System**: die Version und die Einstellungen der Installation, wie dieser
  Prozess sie liest; von Geheimnissen nur, ob sie gesetzt sind
  ([Konfiguration](KONFIGURATION.md)).
- Benachrichtigungen in der **Aktivität** sagen den richtigen Personen, wenn eine
  Verbindung sie braucht: ein Kalender- oder Drive-Konto ist neu zu verbinden, ein
  Postfach hat aufgehört, ein Kalender-Abo scheitert immer wieder.

## Auf einen Blick

| Aufgabe | Wo | Wer |
|---|---|---|
| Personen anlegen, Selbstregistrierungen freigeben | Verwaltung → Personen | Administratoren |
| Teams und Gruppen | Verwaltung → Teams und Gruppen | Administratoren |
| Anmeldung über Google oder einen anderen Anbieter | Verwaltung → Anmeldung | Administratoren |
| Bereich anlegen, Mitglieder, KI-Richtlinie | „Alle Bereiche“ in der Seitenleiste, „Mitglieder und Einstellungen“ des Bereichs | alle außer Gästen / die Verwalter des Bereichs |
| KI-Verbindung, Modelle, Budgets | Verwaltung → KI-Einstellungen | Administratoren |
| Agenten und Skills | Verwaltung → Agenten, Skills | Administratoren |
| KI-Chat und Whiteboards ein- oder ausschalten | Verwaltung → KI-Chat, Whiteboards | Administratoren |
| Tags für die ganze Organisation | Verwaltung → Tags | Administratoren |
| Kalenderabgleich und Feeds | Verwaltung → Kalender-Einstellungen | Administratoren |
| Drive, E-Mail und Obsidian | Verwaltung → Integrationen | Administratoren |
| Suche nach Bedeutung | Verwaltung → KI-Einstellungen → Semantischer Index (mit gesetztem `HERD_MODEL_DIR`: Einstellungen der Installation) | Administratoren |
| Scans und PDF-Tabellen (Rolle `convert`) | Einstellungen der Installation | Betrieb |
| Sicherungen, Wiederherstellen, Demo-Daten | Verwaltung → Sicherung | Eigentümer |
| Direktnachrichten einsehen, mit Begründung und protokolliert | Verwaltung → Einsicht in Direktnachrichten | Administratoren |
| Protokoll, System | Verwaltung → Protokoll, System | Administratoren |
