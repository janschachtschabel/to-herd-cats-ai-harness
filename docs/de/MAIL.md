# Postfächer

[English](../MAIL.md) · **Deutsch**

Mit einem Postfach lesen Personen und Agenten Mails eines Kontos im System und
schreiben Entwürfe, die erst nach einer Freigabe gesendet werden. Gebaut mit M11
(abgeschlossen am 17.12.2026; Gmail gegen echtes Google noch nicht geprüft, Frage J1;
vorgeführt in [`demo/m11.md`](../demo/m11.md)): die Grundlagen (Task 1: Zugänge, Rechte,
Schalter), das Lesen von Mails in einem eigenen Prozess (Task 8), der Weg zu IMAP/SMTP (Task 9)
und zur Gmail-API (Task 10), die Mail-Apps der Verwaltung (Task 10), die
**Postfächer selbst** (Task 11: verbinden, prüfen, ändern, trennen) und der
**Posteingang** (Task 12: auflisten, suchen, eine Mail lesen, einen Anhang laden, über
die API), **Entwürfe und Senden** (Task 13, über die API), das **Übernehmen** einer
Mail (Task 14) und der **Eingang eines Team-Postfachs** (Task 15b: der Worker macht
aus neuer Post Aufgaben) und die **Oberfläche** dafür (Task 16); Agenten lesen das
eigene Postfach (Task 18), entwerfen Mails und senden sie nach einer Freigabe (Task 19).

![Der Posteingang eines Team-Postfachs mit geöffneter Mail einer Kundin und den Knöpfen zum Antworten und Übernehmen](../images/tour/de/26-mail.webp)

![Ein Ticket, das der E-Mail-Eingang aus dieser Mail gemacht hat, mit dem Original unter „Aus E-Mail“](../images/tour/de/27-ticket-from-mail.webp)

## Für Personen

- **Ein eigenes Postfach**: Wer im Unternehmen Mail nutzen darf (alle aktiven Personen
  außer Gästen, solange die Verwaltung Mail eingeschaltet hat), verbindet bis zu
  **drei** eigene Postfächer. Zwei Arten gibt es:
  - **IMAP** (jeder übliche Mailanbieter): Adresse, Benutzername (sonst die Adresse),
    Passwort (meist ein App-Passwort) und die Server für Lesen (IMAP) und Senden
    (SMTP). Das System fragt beide Server **vor** dem Speichern; antwortet einer nicht
    oder nimmt das Passwort nicht an, wird nichts gespeichert und die Seite sagt, an
    welchem Server es lag.
  - **Gmail** über eine Google-App der Verwaltung: Google fragt nach der Zustimmung;
    erst danach kennt das Postfach seine Adresse und ist **aktiv**.
- **Das Postfach eines Bereichs**: Wer einen Team- oder offenen Bereich moderiert,
  verbindet bis zu drei Postfächer für den Bereich. Ein persönlicher Bereich hat keine
  (dafür gibt es die eigenen).
- **Die Adresse ändert sich nie.** Eine andere Adresse ist ein neues Postfach. Name,
  Ablage gesendeter Mails, Benutzername, Passwort und Server lassen sich ändern; wer
  einen Server, Port oder die Verschlüsselung ändert, gibt das Passwort noch einmal ein,
  und die neuen Angaben werden erst gefragt, dann gespeichert.
- **Prüfen** fragt die Server mit dem gespeicherten Zugang und zeigt das Ergebnis als
  Zustand; ein nach Fehlern angehaltenes Postfach läuft danach wieder. Solange Mail
  ausgeschaltet ist, prüft niemand. Höchstens zehn Prüfungen (auch beim Verbinden und
  Ändern) je Person in zehn Minuten.
- **Neu verbinden** behält das Postfach und alles, was an ihm hängt: bei IMAP mit dem
  Passwort, bei Gmail über eine neue Zustimmung, die vom **selben Konto** kommen muss
  (ein anderes ändert nichts, die Seite sagt es). Wie „Prüfen“ lässt es ein nach
  Fehlern angehaltenes Postfach wieder laufen.
- **Zustände**: *aktiv*; *neu verbinden* (die Zustimmung fehlt noch, der Server nimmt
  das Passwort nicht mehr an, oder die Verwaltung hat die Google-App umgestellt);
  *pausiert* (die Verwaltung hat Mail ausgeschaltet, das Konto der Person ist
  deaktiviert, oder das Postfach scheiterte mehrmals).
- **Wenn ein Postfach ruht**: Nimmt der Server oder Google den Zugang nicht mehr an
  oder hat die Verwaltung die Google-App umgestellt, sagt es die Aktivität (Grund
  „Postfach ruht“, `mail_paused`): der Person ihr eigenes, den Moderierenden eines
  Bereichs das des Bereichs, einmal je Wechsel, ohne Adresse (ein Postfach ohne eigene
  Bezeichnung heißt dort „Dein Postfach“ bzw. „Postfach des Bereichs“). Der Eintrag zeigt den
  Zustand, wie er jetzt ist, und verschwindet mit dem Postfach oder, für eine
  Moderatorin, sobald sie den Bereich nicht mehr moderiert. Wartet ein Postfach nach
  dem Einschalten von Mail oder einer Person auf einen neuen Zugang, kommt der Eintrag
  dann.
- **Was eine Liste zeigt**: die eigenen Postfächer und die der Bereiche, in denen man
  Mails lesen darf, mit Adresse, Servern und Zustand; nie ein Passwort oder Token. Ein
  eigenes Postfach sieht und nutzt nur seine Person, auch die Verwaltung nicht, und
  nur, solange sie Mail nutzen darf: Wird sie zum Gast, ruht ihr Postfach für sie (sie
  kann es noch trennen), wie bei Google Drive.
- **Trennen** entfernt das Postfach und seinen Zugang (Gmail: vorher bei Google
  widerrufen). Trennen geht auch, wenn Mail ausgeschaltet ist, aber nicht, solange
  gerade eine Mail des Postfachs gesendet wird (auch nicht für die Verwaltung): dann
  kurz warten und noch einmal versuchen.
- **Der Posteingang**: Wer ein Postfach nutzen darf (das eigene; das eines Bereichs
  mit Autorenrechten dort), sieht dessen Posteingang, die neuesten Mails zuerst, je
  Seite höchstens 50, und sucht in den Mails des letzten Jahres nach einem Text. Nichts
  davon liegt im System: Jede Liste, jede Suche und jede Mail fragt den Mailserver
  neu, und das System ändert dort nichts (keine Mail wird dadurch „gelesen“).
- **Eine Mail** erscheint immer als Text: Absender immer mit Adresse, Bilder und
  Formatierungen nie, eine Mail nur aus HTML als daraus gewonnener Text. Ein Absender,
  dessen Name gegen die Regeln geschrieben ist (`a@b.example <a@b.example>`,
  `Meier, Eva <…>` ohne Anführungszeichen), zeigt die Adresse in den letzten spitzen
  Klammern und alles davor als Namen; bleibt es mehrdeutig (zwei Adressen in spitzen
  Klammern), sagt die Mail, dass Adressen fehlen können. Kommt der Text
  in mehreren Teilen (etwa vor und nach einem Bild), erscheinen alle nacheinander; bringt
  eine Mail ihren Text einfach und als HTML mit, die einfache Fassung, oder die aus HTML,
  wenn die einfache leer ist. Von einer
  großen Mail wird nur der Anfang geholt (2 MiB, einstellbar); die Seite sagt dann,
  dass sie gekürzt ist und vielleicht nicht alle Anhänge nennt. Bei Gmail zeigt eine
  solche Mail nur ihre Kopfzeilen und nennt keinen Anhang. Eine Mail über der
  Höchstgröße (25 MiB) zeigt nur ihre Kopfzeilen.
- **Anhänge** gibt es nur zum Herunterladen, nie als Vorschau, und nur die, die die
  Ansicht der Mail nennt; ist ein Virenscanner eingerichtet, prüft er jeden Anhang
  vorher (ein Fund wird nicht ausgeliefert). Eine Person lädt höchstens zwei Anhänge
  zugleich.
![Eine Antwort auf die Mail einer Kundin als Entwurf, mit Empfängerin, Betreff und der zitierten Mail](../images/tour/de/45-mail-draft.webp)

- **Entwürfe**: Wer aus einem Postfach senden darf (das eigene; das eines Bereichs mit
  Autorenrechten dort), schreibt dort Entwürfe: eine neue Mail oder eine **Antwort**
  auf eine Mail des Posteingangs (Empfänger, Betreff „Re: …“ und die zitierte Mail
  sind dann schon eingetragen; „allen antworten“ nimmt die übrigen Empfänger dazu;
  wären es mehr als 50, legt das System keinen Entwurf an und sagt es, statt still
  Empfänger wegzulassen).
  Entwürfe liegen nur im System, nie beim Mailanbieter. Die Entwürfe eines Bereichs-
  Postfachs sehen alle, die dort senden dürfen. Höchstens 50 Empfänger in An und
  höchstens 50 in Kopie, keiner doppelt, nur reiner Text; ein Postfach hält höchstens
  200 offene Entwürfe.
- **Senden**: Absender ist immer die Adresse des Postfachs. Eine Mail geht **einmal**:
  Ist sie gesendet, steht sie auf *gesendet*; lehnt der Server sie ab, steht sie auf
  *fehlgeschlagen* mit dem Grund und lässt sich ändern und noch einmal senden. Während
  sie hinausgeht, steht sie auf *wird gesendet*; dann lässt sie sich weder erneut
  senden noch verwerfen. Weiß das System nicht, ob sie ankam (die Verbindung riss nach
  dem Absenden ab, oder das Senden brach ab und ist seit zwei Minuten vorbei), steht
  sie auf *Ausgang unbekannt*: Niemand sendet sie von selbst noch einmal; „Erneut
  senden“ schickt sie bewusst ein zweites Mal mit derselben Kennung, „Verwerfen“ gibt
  sie auf (das steht im Protokoll). Jeder Versuch zählt zur Tagesgrenze des Postfachs,
  auch ein erneuter.
  Ist beim Postfach die Ablage eingeschaltet, legt das System eine Kopie in den
  Ordner „Gesendet“; misslingt nur das, ist die Mail trotzdem gesendet und die Seite
  sagt es. Gmail legt die Kopie selbst ab. Gesendete und verworfene Entwürfe
  verschwinden nach 30 Tagen.
- **Mail übernehmen**: Wer eine Mail lesen darf, macht aus ihr eine **Aufgabe** in
  einem Bereich, in dem sie Aufgaben anlegen darf, oder eine **Nachricht** in einem
  Kanal oder Faden eines Bereichs, in dem sie schreiben darf (nicht in eine
  Direktnachricht). Das ist eine Kopie, bewusst gemacht: Titel ist der Betreff (ohne
  Betreff „(ohne Betreff)“), darunter Absender mit Adresse und Datum, der Text der
  Mail als Zitat in einem Codeblock und die Namen der Anhänge (die Anhänge selbst
  bleiben im Postfach). Was in der Mail steht, wirkt nie: keine Erwähnung, keine
  Benachrichtigung, keine Aufgabenkarte, kein Link, keine Überschrift. Zu lange Texte
  werden gekürzt und sagen es („gekürzt, Original im Postfach“). Aus einer Mail macht
  ein Postfach nur **eine** Aufgabe; beim zweiten Mal sagt das System, dass es sie
  schon gibt, und nennt ihren Schlüssel nur, wer die Aufgabe lesen darf. Die Aufgabe
  merkt sich, aus welcher Mail sie kam: Wer auch das Postfach lesen darf, öffnet von
  dort das Original und antwortet; wer nur die Aufgabe lesen darf, sieht die Kopie und
  erfährt nicht, in welchem Postfach die Mail liegt.
- **Eingang eines Team-Postfachs**: Wer einen Bereich moderiert, schaltet beim
  Postfach des Bereichs den **Eingang** ein (anfangs aus; ein eigenes Postfach hat
  keinen). Ab dann macht das System aus jeder **neuen** Mail eine Aufgabe im Bereich,
  gemeldet vom „E-Mail-Eingang“, mit derselben Form wie beim Übernehmen von Hand; was
  vor dem Einschalten ankam, bleibt liegen. **Alle, die den Bereich lesen, lesen diese
  Aufgaben** und damit die Post des Postfachs: Nur einschalten, wo das gewollt ist.
  Antwortet jemand auf eine Mail, aus der eine Aufgabe wurde, auf eine Mail, die im
  Faden einer Aufgabe steht (vom Eingang dorthin gelegt oder von Hand übernommen),
  oder auf eine Antwort, die aus der Aufgabe gesendet wurde, landet die Antwort als
  Mail-Nachricht im Faden dieser Aufgabe, nicht in einer neuen, solange die Aufgabe
  im Bereich des Postfachs liegt. Hat jemand eine Mail von Hand in eine Aufgabe eines **anderen** Bereichs
  übernommen, werden Antworten darauf hier zu neuen Aufgaben: Der Eingang schreibt nie
  in einen anderen Bereich. Die eigene gesendete Post des Postfachs wird
  übergangen; jede Mail wird nur einmal übernommen, auch wenn sie zugleich jemand von
  Hand übernimmt. Das System **antwortet nie** auf eine Mail. Höchstens 60 Einträge je
  Postfach in der Stunde, neue Aufgaben und Antworten in Fäden zusammen; was darüber
  ankommt, folgt in der nächsten Stunde, und die Moderation erfährt es einmal in der
  Aktivität. Der Eingang fragt etwa alle fünf Minuten; scheitert er, wartet er 5, 10,
  20 und 40 Minuten, und scheitert er fünfmal in Folge (bei den Standardwerten nach
  gut einer Stunde), hält er an und sagt es der Moderation; „Prüfen“ oder „Neu
  verbinden“ setzt ihn fort. Bekommt das Postfach einen anderen IMAP-Server, Port oder
  Benutzernamen, liest der Eingang dort nur, was ab dann ankommt, wie nach dem
  Einschalten. Ein Agent kann
  loslegen, sobald der Eingang eine Mail übernommen hat (Aufgabe „Bei Änderungen“,
  Ereignis `mail.received` nur mit der ID des Tickets, [`AGENTEN.md`](AGENTEN.md)); ein
  persönliches Postfach löst nie etwas aus, eine automatische Antwort (Abwesenheit,
  unzustellbar) auch nicht.
  Eine Mail, die sich dreimal nicht lesen oder schreiben lässt, wird übersprungen;
  ist der Server gestört, zählt das nicht gegen die Mail.
- **Grenzen beim Senden**: höchstens 10 Mails je Postfach in zehn Minuten und 200
  (einstellbar) in 24 Stunden; Mails, deren Ausgang offen ist, zählen mit. Während eine
  Mail gesendet wird, lassen sich Server und Zugang des Postfachs nicht ändern und
  das Postfach nicht trennen.
- **Grenzen**: höchstens 120 Anfragen an Posteingänge je Person in zehn Minuten;
  antwortet ein Mailserver dreimal in Folge nicht, fragt das System ihn eine Minute
  lang nicht, und bittet ein Anbieter zu warten, wartet es so lange. Ein
  Anwendungsprozess spricht mit höchstens acht Mailservern zugleich, vier Anfragen
  warten bis zu zehn Sekunden; darüber hinaus lautet die Antwort, es seien gerade zu
  viele Anfragen.
  Gemessen (Steckbrief, „E-Mail (M11)“): Öffnen 20 Personen zugleich ihren
  Posteingang, bekommen acht von ihnen beim ersten Mal diese Antwort; hängen acht
  Mailserver, sind bis zu 15 Sekunden lang alle anderen Postfächer dieses Prozesses
  blockiert. Der Eingang holt 100 Teampostfächer mit je 5 neuen Mails in rund einer
  Minute ab; immer acht zugleich, und jede Achtergruppe wartet auf ihr langsamstes
  Postfach: Mit acht langsamen Servern darunter dauert ein Durchgang rund neun Minuten.

- **Wo man es findet**: Die eigenen Postfächer verbindet, prüft, ändert und trennt man
  im **Profil** („E-Mail“), die eines Bereichs auf der **Seite des Bereichs** (nur wer
  ihn moderiert; dort auch der Schalter für den Eingang, der vor dem Einschalten sagt,
  wer die Aufgaben dann liest). Gmail kommt nach Googles Zustimmung auf eine eigene
  Seite zurück, die sagt, wie es ausging, und zur Ausgangsseite zurückführt. Den
  Menüpunkt **„E-Mail“** unter „Arbeit“ sieht nur, wer ein Postfach lesen kann; dort
  liegen Posteingang, Suche, eine Mail (mit „Antworten“, „Allen antworten“, „In
  Ticket übernehmen“ und „In Unterhaltung übernehmen“) und die Entwürfe. Die Liste
  lässt sich mit den Pfeiltasten, Pos1 und Ende bedienen. Vor dem Senden zeigt die
  Seite die Empfänger, wie sie gespeichert sind, und fragt; hat jemand den Entwurf
  inzwischen geändert, lädt sie die neue Fassung und behält das Getippte zum
  Übernehmen. Ein Entwurf mit unbekanntem Ausgang bietet nur „Erneut senden …“ (mit
  Warnung) und „Verwerfen“. Eine Aufgabe aus einer Mail zeigt den Abschnitt **„Aus
  E-Mail“** mit „Original öffnen“ und „Antworten“, wo man das Postfach öffnen darf; eine
  Aufgabe des Eingangs nennt als Meldenden „E-Mail-Eingang“. „Öffnen“ beim Eintrag
  „Postfach ruht“ führt ins Profil bzw. zum Bereich. Ein Posteingang, eine Suche und
  eine Mail werden nur auf Knopfdruck oder beim Öffnen gefragt und nie von selbst
  wiederholt; antwortet der Server gerade nicht oder ist die Grenze erreicht, sagt die
  Seite es und bietet „Erneut versuchen“.
- **Was sich von selbst aktualisiert**: Ändert sich ein Postfach (Zustand, Name,
  Server, Eingang, Prüfen, Trennen), kommt eine Mail über den Eingang oder eine
  Übernahme in eine Aufgabe, oder ändert sich ein Entwurf eines Bereichspostfachs,
  laden die Listen der Postfächer, die Entwürfe dieses Postfachs und „Aus E-Mail“ neu,
  bei allen, die das Postfach lesen dürfen (das eigene nur bei seiner Person; ein
  Bereich nur bei seinen Mitgliedern mit Autorenrechten, nie über Verwaltungsrechte).
  Posteingang, Suche und Mails fragen den Server dadurch nie von selbst. Listen zeigen
  einen Absender immer mit Adresse.

- **Das eigene Postfach für die eigenen Agenten**: Im Profil lässt sich ein eigenes
  Postfach mit „Für Agenten öffnen …“ für die eigenen Agenten öffnen (nach einer
  Rückfrage; Standard: geschlossen, „Für Agenten schließen“ wirkt sofort). Ein Agent
  sucht und liest dann darin, aber nur, wenn man ihn in der Direktnachricht allein mit
  ihm fragt oder in einer eigenen Automatisierung, nie für jemand anderen und nie im
  Lauf einer Ereignisregel. Was er dort liest, bleibt bei der Person: Alles, was er
  danach anderswo schreiben will, wartet auf ihre Freigabe genau dieses Textes. Ein
  **Team-Postfach lässt sich nie öffnen**; seine Post erreicht Agenten nur als Tickets
  und Nachrichten, die jemand oder der Eingang übernommen hat. Was ein Agent von außen
  liest (eine Mail, ein Ticket aus einer Mail, eine Mail-Nachricht), markiert seinen
  Lauf „von außen“: jedes Werkzeug, das schreibt (gleich welcher Stufe), und jedes, das
  nach außen geht, wartet danach auf eine Bestätigung (außer der Agent [arbeitet
  selbstständig](AGENTEN.md#agenten-die-selbstständig-arbeiten)); nur Vorschläge bleiben frei
  ([`AGENTEN.md`](AGENTEN.md#mail-lesen-und-die-marke-von-außen-seit-m11)).
- **Agenten entwerfen, Menschen geben frei**: Ein Agent kann einen Entwurf in ein
  Postfach schreiben, aus dem die fragende Person senden darf (ihr eigenes, für ihre
  Agenten geöffnetes, oder ein Team-Postfach, in dem sie Autorin ist), auch als Antwort
  auf eine Aufgabe aus einer Mail. Der Entwurf erscheint unter „Entwürfe“ wie ein
  eigener und wird dadurch nicht gesendet. Senden kann nur ein Agent auf Stufe 4,
  und jedes Senden wartet auf eine Freigabe (eine Ausnahme steht darunter): Die Karte zeigt der gefragten
  Person genau die Mail, die hinausginge (Absender, Empfänger, Betreff, Text). Ändert
  sich danach der Entwurf oder der Server, das Passwort oder der Zugang des Postfachs,
  sendet die Freigabe nichts. Freigeben darf beim eigenen Postfach nur die Person
  selbst, bei einem Team-Postfach nur, wer dort senden darf. Ist unklar, ob eine Mail
  hinausging, sendet der Agent sie nie ein zweites Mal; der Entwurf steht dann auf
  „unbekannt“ und kann von Hand erneut gesendet werden
  ([`AGENTEN.md`](AGENTEN.md#mail-entwerfen-und-senden-seit-m11)).

- **Senden ohne Nachfrage**: Wem ein Postfach gehört (beim Team-Postfach: wer es moderiert),
  der kann dort „Senden ohne Nachfrage erlauben …“ drücken. Die App warnt zuerst: Dann gehen
  E-Mails hinaus, die vorher kein Mensch gelesen hat, sie lassen sich nicht zurückholen, und
  Fremde können den Agenten mit einer geschickt geschriebenen E-Mail verleiten. Danach senden
  Agenten, die [selbstständig arbeiten](AGENTEN.md#agenten-die-selbstständig-arbeiten) und auf
  Stufe 4 stehen, daraus ohne Karte, aber nur Entwürfe, die sie selbst geschrieben haben und
  niemand geändert hat, und höchstens drei E-Mails in 24 Stunden an dieselbe Adresse; darüber
  hinaus fragen sie. Das eigene Postfach muss dafür zuerst für Agenten geöffnet sein; wird es
  geschlossen, endet auch das Senden. „Wieder nachfragen lassen“ nimmt es sofort zurück.

## Für die Verwaltung

Wie man die Google-App für Gmail bei Google anlegt, Schritt für Schritt:
[Google einrichten](GOOGLE.md).

- Den Schalter für Mail gibt es unter den Integrationen; er ist anfangs **aus**.
  Ausschalten pausiert jedes Postfach, auch eines, das nach Fehlern angehalten war;
  Einschalten setzt genau die fort, die der Schalter pausiert hat (das einer
  deaktivierten Person bleibt pausiert, bis sie wieder aktiv ist). Ein zuvor nach
  Fehlern angehaltenes Postfach läuft dann wie die anderen wieder an; scheitert es
  weiter, hält es der Abruf erneut an.
- Wer Mail verwaltet, sieht in der Übersicht **alle** Postfächer mit Person oder
  Bereich, Server und Zustand, nie Inhalte und nie die Adresse eines eigenen Postfachs,
  und kann jedes trennen (protokolliert als durch die Verwaltung getrennt). Nutzen kann
  die Verwaltung ein fremdes Postfach nicht; nutzt eine Administratorin das Postfach
  eines Bereichs, in dem sie nicht Mitglied ist, wird das protokolliert.
- **Mail-Apps**: Für Gmail legt die Verwaltung eine Google-App aus der Vorlage an
  (nur Name, Client-ID und Geheimnis; Googles Adressen und die Berechtigungen „Mails
  lesen“ und „Mails senden“ setzt das System). Die Seite zeigt die Rückruf-Adresse,
  die bei Google einzutragen ist; das Geheimnis zeigt sie nie wieder. Wer Mail nutzen
  darf, sieht die Apps nur mit ihrem Namen.
- **Drei Rückruf-Adressen:** Jede Google-App hat ihre eigene Rückruf-Adresse
  (`https://<Domain>/api/ai/oauth/<App-ID>/callback`). Wer Kalender, Drive und Gmail
  über Google anbindet, legt drei Apps an (oder eine Google-Cloud-App mit drei
  Einträgen) und trägt bei Google **alle drei** Adressen als autorisierte
  Weiterleitungs-URIs ein: die der Kalender-App (Kalender verwalten), der Drive-App
  und der Mail-App (Integrationen). Eine fehlende Adresse lässt die Zustimmung bei
  Google scheitern. Ob Googles Prüfung der App (für `gmail.readonly` eine
  eingeschränkte Berechtigung) für den eigenen Betrieb nötig ist, klärt die
  Verwaltung mit Google; mit echtem Google ist das noch zu bestätigen (J1).
- **IMAP und SMTP:** Ein Postfach nennt Server, Port und Sicherheit selbst (TLS von
  Anfang an oder STARTTLS; üblich IMAP 993 mit TLS, 143 mit STARTTLS, SMTP 465 mit TLS,
  587 mit STARTTLS). Ohne TLS verbindet sich das System nie; Zertifikat und Name werden
  immer geprüft, angemeldet wird nur mit `PLAIN` im verschlüsselten Kanal. Andere
  Ports und Server im eigenen Netz nur, wenn `HERD_MAIL_ALLOWED_HOSTS` sie nennt
  (siehe „Betrieb“). Die Adresse eines Postfachs steht nach dem Verbinden fest; eine
  andere Adresse ist ein neues Postfach.
- **Microsoft-Postfächer** (Exchange Online, Outlook.com, Microsoft 365) gehen nicht:
  Microsoft nimmt dort für IMAP und SMTP kein Passwort mehr an, und eine Anmeldung über
  OAuth (XOAUTH2) bietet das System nicht.
- **Eingang eines Team-Postfachs:** Ist er an, liest jede Person, die den Bereich
  lesen darf, die eingehenden Mails als Aufgaben und Antworten. Und jeder Lauf eines
  Agenten, der eine solche Aufgabe liest, gilt als „von außen“: Seine schreibenden
  Werkzeuge warten auf eine Freigabe, außer der Agent arbeitet selbstständig (Entscheidung 20, [`AGENTEN.md`](AGENTEN.md)).
- Ändert die Verwaltung die Endpunkte einer Mail-App, gehen deren Zugänge verloren:
  Die Postfächer bleiben und stehen auf *neu verbinden*. Neu verbinden geht dann über
  eine Mail-App.
- Unter **Integrationen** zeigt die Seite mit dem Recht, Mail zu verwalten, die
  Google-Apps für Gmail (anlegen aus der Vorlage, Rückruf-Adresse kopieren, entfernen;
  eine App, über die noch Postfächer laufen, lässt sich erst entfernen, wenn diese
  getrennt sind) und die Übersicht aller Postfächer mit „Trennen“.

Für Entwickler: `backend/app/modules/mail/` (`mailboxes.py`, `mailbox_changes.py`,
`mailbox_check.py`, `access.py`, `ending.py`, `gmail_consent.py`, `apps.py`, `gmail/`, `inbox.py`,
`attachments.py`, `backoff.py`, `cursors.py`, `drafts.py`, `draft_texts.py`,
`sending.py`, `transmitting.py`, `takeover.py`, `intake.py`, `intake_switch.py`,
`polling.py`, `poll_work.py`, `outcome.py`; der Worker `backend/app/worker/mail_poll.py`),
`oauth/purpose_hooks.py`; Oberfläche `frontend/src/features/mail/` und
`features/admin/integrations/`; Abschnitt „Nachschlagen“.

## Betrieb

- `HERD_MAIL_ALLOWED_HOSTS` (API und Worker) lässt Mailserver im eigenen Netz oder auf
  anderen Ports als 993, 143 (IMAP) und 465, 587 (SMTP) zu. Neu mit dem Posteingang
  (Task 12), gelesen von **API und Worker** (der Eingang und die Lesewerkzeuge der
  Agenten holen und lesen Mails wie der Posteingang): `HERD_MAIL_TEXT_FETCH_BYTES`
  (Standard 2 MiB, 64 KiB bis 8 MiB), so viel einer Mail wird geholt, um sie zu
  zeigen; `HERD_MAIL_MAX_BYTES` (die größte Mail, die gelesen und deren Anhang geladen
  wird) und `HERD_MAIL_PARSE_CPU_SECONDS` (die Rechenzeit des Kindprozesses, der eine
  Mail liest). Beide Rollen müssen dieselben Werte bekommen; Compose setzt sie für
  API und Worker gleich, der Chart aus `mail.allowedHosts`, `mail.textFetchBytes`,
  `mail.maxBytes` (1 MiB bis 30 MiB) und `mail.parseCpuSeconds` (1 bis 300).
- `HERD_MAIL_SEND_PER_DAY` (API und seit Task 19 Worker, Standard 200, 1–10.000;
  Task 13): so viele Mails sendet ein Postfach in 24 Stunden, ob eine Person oder ein
  Agent sie sendet; daneben fest 10 in zehn Minuten. Chart: `mail.sendPerDay`.
- `HERD_MAIL_MAX_SENDS_PER_RUN` (nur Worker, Standard 5, 1–100; Task 19): so viele
  Mails sendet ein Lauf eines Agenten höchstens; danach `mail.sends_exhausted`. Jede
  begonnene Sendung zählt, auch eine, die das Postfach oder der Server ablehnt. Der
  Worker braucht für solche Läufe den Weg zu den SMTP-Servern und zu Gmail. Chart:
  `mail.maxSendsPerRun`.
- `HERD_MAIL_MAX_READS_PER_RUN` (nur Worker, Standard 50, 1–1.000; Task 18): so oft
  fragt ein Lauf eines Agenten ein Postfach mit `search_mail` und `read_mail`
  höchstens; danach `mail.reads_exhausted`. Jeder Aufruf zählt außerdem gegen die
  Grenze der Person für ihren Posteingang (120 in zehn Minuten) und wartet den Rückzug
  des Postfachs ab wie ihr eigenes Lesen. Der Worker braucht für solche Läufe den Weg
  zu den Mailservern wie die API. Chart: `mail.maxReadsPerRun`.
- **Uhren der API-Knoten:** Ein Senden, das länger als `SEND_STALE` (2 Minuten) als
  `sending` steht, gilt als `unknown` und darf erneut gesendet werden. Jeder Knoten
  urteilt mit seiner eigenen Uhr über einen Zeitpunkt, den ein anderer schrieb: Die
  Uhren der API-Knoten (seit Task 19 auch der Worker, der für Agenten sendet) müssen
  auf wenige Sekunden übereinstimmen (NTP), sonst könnte ein zweites Senden beginnen,
  während das erste noch läuft.
- Ein Anhang wird als ganze Mail in eine Datei unter `HERD_DATA_DIR/tmp` geschrieben
  (0600; gelöscht, sobald der Anhang daraus herausgeschnitten ist; was ein Absturz
  liegen lässt, entfernt der nächste Start), nie im Speicher gehalten. **Platz unter
  `HERD_DATA_DIR/tmp` je API-Prozess** (`HERD_MAIL_MAX_BYTES` = M, Standard 25 MiB):
  bis zu 12 Mails im Holen (8 Aufrufe und 4 wartende des Tors), bis zu 10 im
  Schneiden (2 Kindprozesse und 8 wartende), deren 2 laufende je eine zweite Datei
  bis M schreiben, und je offenem Download ein Anhang bis M, je Person höchstens 2:
  grob (24 + 2 × Personen, die gerade laden) × M, bei 25 MiB und zehn ladenden
  Personen gut 1 GiB. Mit
  `HERD_CLAMAV_ADDRESS` wird jeder Anhang vorher geprüft (ein Fund 422
  `attachment.rejected_by_scan`, Scanner nicht erreichbar 503
  `attachment.scan_unavailable`).
- Metriken (API): `herd_mail_provider_calls_total{provider,op,outcome}` (`provider`
  `imap`/`gmail`, `op` `list`, `search`, `fetch_text`, `fetch_to`; `outcome` `ok`,
  `busy` oder der Code ohne `mail.`) und `herd_mail_parse_total{outcome}` (`read`,
  `partial`, `head`, `attachment`, `attachment_missing`, `too_costly`, `busy`) und
  `herd_mail_sends_total{outcome}` (`sent`, `failed`, `unknown`, `limited`; Task 13;
  `unknown` nur, wenn ein laufender Prozess den Ausgang so vermerkt, nicht ein Senden,
  dessen Prozess vorher verloren ging);
  `op` kennt dazu `send` und `file_sent`. Nie ein
  Host, eine Adresse, ein Betreff oder eine Kennung in einem Label.
- **Eingang** (Task 15b): eine eigene Schleife im Worker neben der Fälligkeitsschleife
  (`mail_poll.py`), bis zu 8 Postfächer zugleich, je Postfach höchstens 60 s und
  50 Mails einer Runde, keine Transaktion und keine Verbindung aus dem Pool, während
  ein Server antwortet: bis zu 9 Datenbankverbindungen. `HERD_MAIL_POLL_MINUTES` (nur
  Worker, Standard 5, 1–1.440, Chart `mail.pollMinutes`): so oft fragt der Eingang ein
  Postfach. In der Wartung ruht er. Ein Mailserver, der nicht
  antwortet, hält keine Erinnerung und keine Automatisierung auf. Eine Runde wartet
  aber auf ihr langsamstes Postfach (bis zu 60 s), bevor sie die nächsten nimmt: Bei
  vielen Team-Postfächern mit langsamen Servern kann ein Postfach später als nach
  `HERD_MAIL_POLL_MINUTES` drankommen; `herd_mail_poll_lag_seconds` zeigt das (gemessen
  mit 100 Postfächern in M11 Task 23). Rückzug nach einem
  Fehler: 5 Minuten, verdoppelt bis zum Intervall oder einer Stunde, was länger ist
  (5, 10, 20, 40 Minuten beim Standard); der fünfte in Folge hält das Postfach an
  (`paused`, `failures`), beim Standard also frühestens 75 Minuten nach dem ersten.
  Setzt der Mail-Schalter ein so angehaltenes Postfach fort, beginnt die Zählung neu.
  Übersprungene Mails protokolliert der Worker als `mail.intake_skipped` (IDs und
  Code). Die Uhren der Worker müssen wie die der API auf
  wenige Sekunden stimmen (die Lease von 10 Minuten).
- Metriken des Eingangs (Worker): `herd_mail_intake_total{outcome}` (`ticket`,
  `id_reused`, `reply`, `own`, `duplicate`, `limited`, `skipped`, `failed`, `paused`,
  `throttled`, `busy`), `herd_mail_provider_calls_total` mit `op` `news`, die Messwerte
  `herd_mailboxes{state}` und `herd_mail_poll_lag_seconds` (wie lange das am längsten
  wartende Postfach schon fällig ist, ohne dass ein Worker es nimmt; in der Wartung 0).
  Fehler protokolliert der Worker nur mit IDs und Codes (`mail.intake_poll_failed`,
  `mail.intake_refused`, `mail.intake_round_failed`).
- `herd_mail_gate_waiting` (API und Worker, Gauge, Summe der Prozesse): wie viele
  Aufrufe gerade auf einen Platz im Tor zu den Mailservern warten (8 je Prozess, bis zu
  4 wartend, je höchstens 10 s, sonst 429 `mail.busy`). Steht er lange über 0, sind die
  Server langsam oder zu viele fragen zugleich.
- **Netz (Chart):** Mit `networkPolicy.enabled` erreichen API und Worker die
  Mailserver über `mail.egress` (Standard: jede Adresse auf den TCP-Ports 993, 143, 465
  und 587; mit `to` auf die eigenen Server eingrenzbar, eine leere Liste nimmt die
  Regel weg) und Gmail und Drive über `networkPolicy.aiEgress` (HTTPS, wie die
  KI-Anbieter). IMAP und SMTP gehen nie über `HERD_AI_EGRESS_PROXY`. Im
  Docker-Server-Stack (`docker-compose.yml` im Wurzelverzeichnis) stehen keine
  Mail-Einstellungen; dort gelten die Standards.
- **Alarme** (`files/prometheus-rules.yaml` des Charts, mit
  `metrics.prometheusRule.enabled`):

  | Alarm | Wann |
  |---|---|
  | `HerdMailPollLagging` | ein Team-Postfach wartet über 30 Minuten über seine Zeit hinaus auf den Eingang (`herd_mail_poll_lag_seconds` > 1.800, 10 Minuten lang) |
  | `HerdMailboxesFailing` | mindestens 3 Postfächer `failing` oder mindestens die Hälfte der laufenden (30 Minuten lang) |
  | `HerdMailSendUnknown` | in 24 Stunden ging mindestens ein Senden mit unklarem Ausgang aus (`unknown`): jemand muss nachsehen, ob die Mail ankam, bevor sie erneut gesendet wird. Gezählt wird nur, was ein laufender Prozess als unklar vermerkt: ging der API-Prozess oder Worker zwischen Beginn und Vermerk verloren (oder lief der Vermerk in eine Zeitgrenze der Datenbank), steht der Entwurf nach zwei Minuten ebenfalls auf „unbekannt“, ohne dass dieser Alarm feuert; solche Entwürfe zeigt nur die Mail-Ansicht |
  | `HerdMailIntakeSkipping` | der Eingang übersprang in der letzten Stunde eine Mail (dreimal gescheitert); das Protokoll `mail.intake_skipped` nennt das Postfach |

- Passwörter liegen nur als `enc:` unter `HERD_SECRET_KEY`; ohne Schlüssel scheitert
  das Verbinden (422 `secrets.key_missing`), bevor ein Server gefragt wird.
- Beim Verbinden, Ändern und Prüfen fragt die API die Server ohne offene Transaktion;
  bei Gmail fragt sie nach der Zustimmung einmal `GET
  https://gmail.googleapis.com/gmail/v1/users/me/profile` (`emailAddress`) über den
  Egress-Schutz. Jede Anfrage an Gmail geht über `HTTPS` an
  `gmail.googleapis.com` durch den Egress-Schutz und, wenn gesetzt,
  `HERD_AI_EGRESS_PROXY` (wie Drive und Google Kalender); IMAP und SMTP nie über den
  Proxy.
- Bei Google braucht eine Mail-App die Gmail-API und die Berechtigungen
  `gmail.readonly` und `gmail.send`; IMAP über OAuth (XOAUTH2) nutzt das System nicht.
- Aufbewahrung: Ein Postfach bleibt, bis es getrennt wird oder seine Person bzw. sein
  Bereich geht (Gmail dann vorher bei Google widerrufen). Seine Entwürfe gehen mit ihm;
  ein gesendeter oder verworfener Entwurf geht 30 Tage danach (die Aufräumrunde des
  Workers). Danach erkennt der Eingang eine Antwort, die nur diese gesendete Mail nennt
  (`In-Reply-To` ohne `References` auf die erste übernommene Mail), nicht mehr als
  Antwort und legt ein neues Ticket an; die meisten Mailprogramme senden `References`
  mit, die weiter über den Verweis der übernommenen Mail passen (Gesamt-Review G3-6).

## Nachschlagen: die Regeln im Einzelnen

- Live (`mail/live.py`, Handler `mail_live`): das Outbox-Ereignis `mail.changed` trägt
  nur `mailbox_id` und bei einem eigenen Postfach `user_id`, bei einem Bereich dessen
  `space_id`; es geht nach Verbinden, Ändern, Prüfen, Neu verbinden, Trennen, Pause und
  Fortsetzen (Schalter, Person), Verlust des Zugangs, einem Wechsel des gezeigten
  Zustands beim Abholen, jeder Aufgabe oder Antwort des Eingangs, jeder Übernahme und
  jedem Anlegen, Speichern, Verwerfen und Senden eines Entwurfs eines
  Bereichspostfachs (eigene Entwürfe nicht). Zugestellt als `mail.changed` (Schlüssel
  `i`): einem eigenen Postfach an seine Person, einem Bereich an Mitglieder mit
  `mail.read` dort (`live_repository._holds`, ohne Verwaltungsmacht, wie die Liste);
  die Oberfläche lädt dann nur die Postfachlisten, die Entwürfe dieses Postfachs und
  „Aus E-Mail“ neu, nie eine Anbieterfrage. Beweis: `tests/test_mail_live.py`,
  `tests/test_private_path_mail_live.py`.
- Tabelle `mailbox` (Migration `e8b4d2f6a9c1`): `owner_id` oder `space_id`, `kind`
  (`imap`, `gmail`), `address` (≤ 254, bei Gmail bis zur Zustimmung leer), `label`
  (1–120), `connector_id` (beim Löschen des Zugangs `NULL`, angezeigt als
  `needs_reconnect`), `username`, `imap_host|port|security`, `smtp_host|port|security`
  (nur IMAP), `file_sent` (Standard an, aus für Googles Hosts), `state` (`active`,
  `failing`, `needs_reconnect`, `paused`), `pause_code` (`switch_off`,
  `user_deactivated`, `failures`), `last_code`, `route_version` (steigt mit jedem
  neuen Server, Port, jeder neuen Sicherung, jedem neuen Benutzernamen oder Passwort
  und mit „Neu verbinden“; eine Freigabe zum Senden bindet sie), `version`. Höchstens
  3 je Person und 3 je Bereich, gezählt unter der Advisory-Sperre `mailboxes:<id>`
  (409 `mailbox.limit`).
- `mailbox.ai_access` (Migration `a9d4e2f6c8b1`, Standard aus, Check
  `ck_mailbox_ai_access_personal`: nur mit `owner_id`): `PATCH /api/mailboxes/{id}`
  mit `ai_access` setzt es, für ein eigenes Postfach nur die Person selbst (wie jede
  Änderung daran); bei einem Team-Postfach 422 `mailbox.ai_access_personal_only`. Was
  ein Lauf davon kennt, ist eine Regel (`mail/agent_access.py`): eigene Postfächer der
  fragenden Person mit `ai_access`, nur wo der Lauf allein für sie arbeitet
  (`agents/own_things.person_of`) und als sie handelt, solange sie `mail.connect`
  hält, das Postfach nutzbar ist und die KI-Richtlinie ihres persönlichen Bereichs den
  Datenort des Laufs zulässt; nie ein Team-Postfach (J6). Alles andere antwortet wie
  eine unbekannte ID. Die Werkzeuge beschreibt [`AGENTEN.md`](AGENTEN.md#mail-lesen-und-die-marke-von-außen-seit-m11).
- Entwürfe von Agenten (Task 19, Migration `c5e7a9b1d3f6`): `mail_draft.run_id` nennt
  den Lauf, der ihn schrieb (Index nur über gesetzte Werte; zählt die 10 Entwürfe je
  Lauf), Verfasser ist der Agent. Wohin ein Lauf schreiben darf, sagt
  `AgentMail.sendable()`/`writable()`: das eigene Postfach unter den Bedingungen des
  Lesens und Team-Postfächer im Schreibbereich des Laufs mit `mail.send` der fragenden
  Person, nutzbar und mit Adresse. `send_mail` sendet über `sending.begin`,
  `transmitting.transmit` und `sending.finish` wie die Route, mit `route_version` der
  Freigabe (anders: 409 `mail.draft_stale`, im Lauf ein Werkzeugfehler); was
  `GET /api/approvals/{id}` der gefragten Person als `mail` zeigt, liest
  `mail/approval_view.for_draft` (Entwurf in genau der gebundenen Version, sonst
  `stale`; Rechte nur als Mitglied, nie Admin-Macht; `reply_ticket` der Schlüssel des
  Tickets, auf dessen Mail der Entwurf antwortet, wenn sie es liest). Der Ausgang
  (`sending.finish`, Metrik nach dem Commit, Audit `mail.sent` mit `run_id` und
  `agent_id`) wird gleich nach dem Aufruf in einer eigenen Transaktion geschrieben,
  vor jeder Prüfung des Laufs (`agents/outside_sending.py`, Review R19M-1). Beweis:
  `tests/test_agent_mail_writing.py`, `_drafting.py`, `_release.py`,
  `_fixes19.py`, `tests/test_review_m11_task19.py`.
- Server (`mail/endpoints.py`): Host in IDNA, ≤ 253 Zeichen (422
  `mailbox.host_invalid`); Port IMAP 993/143, SMTP 465/587, sonst nur für einen Host
  aus `HERD_MAIL_ALLOWED_HOSTS` (422 `mailbox.port_refused`). Adresse 422
  `mailbox.address_invalid`, Benutzername 422 `mailbox.username_invalid`.
- Routen (alle `COUNTED`):
  - `GET|POST /api/mailboxes`, `POST /api/spaces/{id}/mailboxes`: verbinden braucht
    `mail.connect` (der Schalter wird `FOR SHARE` gehalten), für einen Bereich
    `mail.moderate` dort (ein persönlicher Bereich 422 `connector.space_invalid`).
    Antwort 201 mit `mailbox` und `authorization_url` (nur Gmail).
  - `PATCH /api/mailboxes/{id}` (`version`; `address` ist kein Feld, 422); ein neuer
    Server, Port oder eine neue Sicherung ohne `password` 422
    `mailbox.secret_required`; Server eines Gmail-Postfachs 422 `mailbox.imap_only`.
  - `DELETE /api/mailboxes/{id}?version=` (204), `POST …/{id}/check`, `POST
    …/{id}/reconnect` (`version`; IMAP `password`, sonst 422
    `mailbox.secret_required`; Gmail `oauth_client_id` nur, wenn der Zugang verloren
    ging, sonst 422 `mailbox.app_required`).
  - `GET /api/admin/mailboxes`, `POST /api/admin/mailboxes/{id}/disconnect`
    (`mail.manage`).
  - Ein fremdes eigenes Postfach, auch für die Verwaltung, und das eines Bereichs, den
    man nicht liest: 404 `mailbox.not_found`; ändern braucht `mail.moderate` (403);
    falsche `version`: 409 `mailbox.version_conflict` mit `details.current_version`.
- Server fragen (`mail/checking.py`): 10 je Person in 10 Minuten (Schlüssel
  `long:mail-check:<principal>`, 429 `mail.check_limited`). Ein abgewiesenes Passwort,
  ein blockierter Host, TLS-Fehler, fehlendes TLS oder keine passende Anmeldung: 422 mit
  dem `mail.*`-Code und `details.part` (`imap` oder `smtp`); alles andere 502
  `mail.unavailable`. Bei „Prüfen“ wird der Code der Zustand (`last_code`); ein
  abgewiesenes Passwort setzt *neu verbinden*. „Prüfen“ und „Neu verbinden“ brauchen
  `mail.connect` (sonst 403; der Schalter wird vor dem Postfach `FOR SHARE` gehalten,
  beim Prüfen auch vor dem Schreiben des Ergebnisses: Review R11-2, R11-4).
- Ausschalten (`ending.pause`, `switch_off`) übernimmt auch eine Pause wegen Fehlern
  (`failures`) eines Bereichs-Postfachs oder einer aktiven Person; Einschalten setzt
  sie wie alle `switch_off` fort (Review R11-2). Ohne Bezeichnung heißt ein Postfach wie
  seine Adresse, gekürzt auf 120 Zeichen (R11-3); die Aktivität gibt eine solche
  Bezeichnung nicht heraus (`ActivityOut.mailbox.label` null, Groß- und Kleinschreibung
  egal, Review R15a-2).
- Ein Postfach nutzen (`access.for_use`, die eine Stelle, die einen Zugang herausgibt):
  ein eigenes nur seine Person und nur, solange sie `mail.connect` hält (sonst 404
  `mailbox.not_found`, wie Drives eigene Verbindungen, R11-5); das eines Bereichs mit
  dem Recht jetzt (eine
  Administratorin ohne Mitgliedschaft protokolliert); pausiert oder ohne Zugang 409
  `mailbox.unavailable` mit `details.state`; ein Gmail-Zugang, der sich nicht lesen
  lässt (Schlüssel fehlt oder passt nicht, falscher Zweck), 409
  `mailbox.needs_reconnect`. „Prüfen“ eines Gmail-Postfachs fragt `labels/INBOX`;
  ein von Google abgewiesener Zugang setzt *neu verbinden*.
- Mail-Apps (`mail/apps.py`, `app_router.py`, `gmail/preset.py`): `GET|POST(/google)|
  GET|PATCH|DELETE /api/admin/mail/oauth-clients…` über `ClientService(session,
  Purpose.MAIL)` (`mail.manage`, protokolliert als `oauth_client.*`, nie das
  Geheimnis; die Vorlage: Googles Endpunkte und Aussteller aus
  `core/google_oauth.py`, Scopes `gmail.readonly gmail.send`, der Zweck fügt
  `access_type=offline` und `prompt=consent` an); `GET /api/mail/apps`
  (`mail.connect`, nur `id` und `name`, seitenweise).
- Gmail (`mail/gmail/`, ohne SDK; `GmailProvider` hinter demselben `MailProvider` wie
  IMAP, `mail/providers.PROVIDERS`): jede Anfrage über `core/google_api.call` an
  `https://gmail.googleapis.com/gmail/v1` (nur die Ursprünge des Zugangs, ein 401
  einmal erneuert); höchstens 8 Anfragen gleichzeitig und `call_seconds` (30) für
  einen Aufruf, danach `mail.timeout`. Liste und Suche: `messages.list` nur mit
  `labelIds=INBOX`, Köpfe über `messages.get?format=metadata` (fünf Felder); die
  Suche schickt den Text als Phrase in Anführungszeichen (Gmails Operatoren gelten
  nicht) und `after:` ein Jahr zurück. Text: `format=raw` nur, wenn Googles
  Größenschätzung ins Budget passt, sonst die Kopfzeilen allein (`complete` falsch);
  sind schon die Kopfzeilen größer als 1 MiB, gilt die Schätzung aus
  `format=minimal`, und ohne Rohmail bleibt der Kopf leer (Review R10-6). Die Rohmail
  steckt in Googles JSON-Antwort: Sie wird in deren Bytes gefunden und stückweise in
  einem Thread dekodiert und gespoolt, nie auf der Ereignisschleife, und die Antwort
  ist die eine Kopie im Speicher (bei 25 MiB rund 33 MiB; Review R10-2).
  Neues: `history.list` ab der gemerkten `historyId` (Cursor `h.<id>`); bleiben nach
  vier Seiten noch Seiten (Gmail filtert nach dem Blättern, eine Seite kann leer sein
  und doch weiterführen), trägt der Cursor Googles nächste Seite (`h.<id>.<seite>`,
  gleich weiterlesen; eine Seite, die Google nicht mehr annimmt, liest ab `<id>` neu,
  Review R10-3); bei 404 der Gang über die Liste ab dem Stichtag (`r.<id>.<seite>`);
  `remote_ids.news_under_way` sagt, ob ein Cursor gleich weiterzulesen ist. Senden:
  `messages.send` mit der fertigen Mail und bei einer Antwort der `threadId`; Absender
  nur die Adresse des Postfachs, Empfänger genau To und Cc, kein Bcc; dafür wird der
  ganze Kopf gelesen: jede Zeile ein Feld, From, To, Cc und Bcc je höchstens einmal,
  To und Cc ganz (Review R10-1, R10-4); 2xx gesendet, 4xx außer 408 und 429 sicher
  nicht (`SendRefused`), alles andere (5xx, 408, 429, auch 1xx und 3xx, Review R10-5)
  und ein abgebrochener Transport „vielleicht gesendet“ (`SendUnknown`). Die Ablage gesendeter Mails übernimmt Gmail selbst. Codes:
  Googles Fehler werden zu `mail.*` (neu `mail.account_refused`: Google hat das Konto
  gesperrt oder Gmail ist dafür aus), nie Googles Text.
- Rückkehr von Google: `/mail/connected?status=connected|denied|failed|invalid|issuer_mismatch|other_account`.
  `other_account`: die Zustimmung kam von einer anderen Adresse; nichts wird
  gespeichert, die neuen Tokens werden nur vergessen, nie widerrufen: Google nimmt mit
  einem Widerruf die ganze Freigabe von Konto und App zurück, auch den laufenden Zugang
  (Review M11 R3-2; mit echtem Google bei J1 zu bestätigen). Eine Antwort ohne gültige
  Adresse ist `failed`.
- Passwörter: `enc:` des Base64 ihres UTF-8 (`connectors/credentials.password_ref`,
  `password_for`), so dass auch Leerzeichen und Umlaute gehen; leer oder NUL 422
  `connector.secret_invalid`.
- Audit (nur IDs, Art, Hosts, Gründe, Zahlen; nie die Adresse): `mail.connected`
  (`ownership`, `kind`, Hosts, `space_id`; Gmail `first`; erneut `again`),
  `mail.changed` (Feldnamen), `mail.disconnected` (`reason`: `disconnected`,
  `by_admin`, `user_deleted`, `space_deleted`; `ownership`, `space_id`, `imap_host`),
  `mail.paused`/`mail.resumed` (`reason`, `count`, `ids`).
- Ändert die Verwaltung die Endpunkte einer Mail-App, werden deren Zugänge widerrufen
  und gelöscht; nutzbare Postfächer stehen auf `needs_reconnect` mit `last_code`
  `mail.access_lost` und neuer `version`.
- Posteingang (`mail/inbox.py`, `inbox_router.py`, Task 12; alle `COUNTED`, Guard
  `session`, Antworten `Cache-Control: no-store`):
  - `GET /api/mailboxes/{id}/messages` (`limit` ≤ 50 wirksam, `cursor`), `GET
    …/messages/search?q=` (1–200 Zeichen, sonst 422; ein Steuerzeichen
    darin 422 `mail.search_invalid`; IMAP als Literal mit `SINCE` ein Jahr zurück, Gmail als
    Phrase mit `after:`), `GET …/messages/{remote_id}` (`MailOut`: Kopf, ein Text,
    `truncated`, `from_html`, Anhänge mit `index`, `attachments_complete`, `problems`
    als `mail.*`-Codes) und `GET …/messages/{remote_id}/attachments/{index}`
    (`application/octet-stream`, `Content-Disposition: attachment`,
    `X-Content-Type-Options: nosniff`).
  - Eine Kennung, die keine der festen Formen hat (IMAP `<uidvalidity>-<uid>`, Gmail
    `[0-9a-f]{1,32}`, Anhang 0–99), ist an der Route 404 `mail.not_found`, bevor
    etwas gezählt oder gefragt wird; die Form der Art des Postfachs prüft der Dienst
    noch einmal.
  - Reihenfolge: gezählt (120 je Person in 10 Minuten, Schlüssel
    `long:mail:<principal>`, 429 `mail.limited` mit `Retry-After`), das Postfach mit
    `mail.read` erreicht (`access.for_use`), die Pause gefragt, dann die Transaktion
    beendet: Während der Anbieter antwortet, hält die Anfrage keine Transaktion und
    keine Verbindung aus dem Pool. Das Tor (`gate.calling`) lässt 8 Aufrufe je
    Prozess, 2 je Postfach und 2 je Person zu (429 `mail.busy`, `Retry-After: 5`);
    der Anteil der Person (`gate.person`) gilt auch für den Kindprozess, der die
    Mail liest, und für das Schneiden und Prüfen eines Anhangs, und eine Person hält
    höchstens 2 offene Downloads (`gate.download`, frei, wenn der Strom endet; Review
    M11 R12-2).
  - Cursor (`mail/cursors.py`): der Cursor des Anbieters, versiegelt mit HMAC-SHA-256
    unter einem aus `HERD_SECRET_KEY` abgeleiteten Schlüssel über Postfach, Liste und
    Suchtext; jeder andere 422 `validation_failed`. Ein Listen-Cursor einer anderen
    UIDVALIDITY 409 `mail.cursor_stale`.
  - Lesen: höchstens `HERD_MAIL_TEXT_FETCH_BYTES` der Mail (IMAP `BODY.PEEK[]<0.N>`,
    Gmail `format=raw` nur innerhalb des Budgets), gelesen im Kindprozess
    (`mime_bounded.read_bounded`); über `HERD_MAIL_MAX_BYTES` oder vom Kindprozess
    aufgegeben: nur der Kopf (`problems` `mail.too_large` bzw. `mail.too_costly`).
    `inbox.read_for(ref, access, remote_id)` liest ohne Sitzung (für Tasks 14, 15b,
    18).
  - Anhang: zuerst wird die Mail geholt wie zum Lesen. Kam sie ganz (innerhalb von
    `HERD_MAIL_TEXT_FETCH_BYTES`), wird der Anhang aus diesen Bytes geschnitten. Sonst
    gibt es nur einen Anhang, den die Ansicht nennt (sonst 404
    `mail.attachment_not_found`, bevor die ganze Mail geholt wird; ein Kopf allein
    nennt keinen, Review M11 R12-3); dann schreibt der Anbieter die ganze Mail (über
    `HERD_MAIL_MAX_BYTES` 422 `mail.too_large`, bevor sie geholt wird) in eine Datei,
    der Kindprozess schneidet den Anhang in eine zweite (ein fehlender Index 404),
    dann Virenprüfung, dann Strom.
  - Fehler als Codes: eine Mail, die es nicht mehr gibt, 404 `mail.not_found`; zu
    groß oder Suche zu breit 422; ein Anbieter, der warten lässt, 503 `mail.throttled`
    mit `Retry-After`; alles andere 502 mit seinem Code (`details.part`). Ein
    abgewiesener Zugang setzt ein nutzbares Postfach auf `needs_reconnect`, außer
    sein Weg (`route_version`) änderte sich seit Beginn des Aufrufs.
  - Pause (`mail/backoff.py`, Migration `a3d7f1c9e5b2`: `mailbox.timeouts`,
    `mailbox.not_before`): nach drei Fristabläufen in Folge eine Minute lang, nach
    `Throttled` so lange wie verlangt (höchstens eine Stunde) antwortet ein Postfach
    sofort 503 `mail.backing_off` mit `Retry-After`; jede andere Antwort des
    Anbieters setzt zurück, aber nur auf einen Aufruf, der nach dem Setzen der Pause
    begann (ein früher begonnener lässt Pause und Zählung stehen, Review M11 R12-1). Diese Schreibzugriffe laufen in eigenen kurzen
    Transaktionen und heben `mailbox.version` nie.
- Entwürfe (`mail/drafts.py`, `draft_router.py`, `draft_reach.py`, `draft_texts.py`,
  Task 13; Migration `b9e4c2a7d5f1`; alle Routen `COUNTED`, Guard `session`, Antworten
  `Cache-Control: no-store`):
  - Tabelle `mail_draft`: `mailbox_id` (mit dem Postfach gelöscht), `author_type`/
    `author_id`, `to`/`cc` (JSON, je ≤ 50 aus `name` und `address`), `subject` (≤ 500),
    `text`, `in_reply_to`, `references` (≤ 20), `thread` (Gmails Faden einer Antwort),
    `message_id` (beim Anlegen auf der Domain des Postfachs gemacht), `state` (`draft`,
    `sending`: ein Senden läuft, `sent`, `failed`, `unknown`: es kann hinausgegangen
    sein, `discarded`; Migration `c4f8a2d6e1b9`, Review R13-1), `sending_at`,
    `ended_at` (gesendet oder verworfen; 30 Tage danach gelöscht,
    `core/retention.py`), `last_code`, `version`. Ein `sending`-Entwurf, dessen
    `sending_at` `SEND_STALE` (2 Minuten, länger als jedes Senden: Wartezeit des Tors,
    Senden und Ablage) zurückliegt, gilt beim Lesen als `unknown`
    (`draft_models.state_at`; sein Worker ging verloren).
  - Tabelle `mail_send_attempt` (Review R13-3): eine Zeile je begonnenem Senden
    (`mailbox_id`, `at`), auch je erneutem; die Tagesgrenze zählt sie; nach zwei Tagen
    gelöscht.
  - `POST /api/mailboxes/{id}/drafts` (201), `POST …/messages/{remote_id}/reply`
    (`all`; die Mail gelesen wie vom Posteingang, mit `mail.read`, gezählt wie dort),
    `GET /api/mailboxes/{id}/drafts` (ohne verworfene, neueste zuerst, `limit`,
    `cursor`), `GET|PATCH /api/mail/drafts/{id}`, `DELETE …/{id}?version=` (204),
    `POST …/{id}/send` und `POST …/{id}/resend` (je `version`; Antwort der Entwurf).
  - Rechte (`draft_reach.py`): das Postfach mit `mail.send` (`access.reached`; ein
    eigenes nur seine Person, solange sie `mail.connect` hält; eine Administratorin
    ohne Mitgliedschaft protokolliert). Ein Postfach, das man so nicht erreicht, 404
    `mailbox.not_found`, ein solcher Entwurf wie ein unbekannter 404
    `mail.draft_not_found`.
  - Ändern nur `draft` und `failed` (sonst 409 `mail.draft_state` mit
    `details.state`), bei `version` (409 `mail.draft_version_conflict` mit
    `details.current_version`); jede Änderung hebt `version` und macht einen
    fehlgeschlagenen wieder zum Entwurf. Verwerfen geht für alles außer `sent` und
    `discarded`, auch `unknown` (Audit `mail.unknown_discarded`, nur IDs), nie während
    ein Senden läuft (`sending`, nicht abgelaufen: 409 `mail.draft_sending`, Review
    R13-2). Höchstens 200 offene (`draft`, `failed`, `sending`, `unknown`) je Postfach
    (409 `mail.draft_limit`). Ein Gmail-Postfach vor der Zustimmung (ohne
    Adresse) nimmt keinen (409 `mailbox.unavailable`).
  - Prüfungen beim Speichern: > 50 Empfänger je Feld 422 `mail.recipients_too_many`,
    eine Adresse doppelt (ohne Groß- und Kleinschreibung) 422 `mail.recipient_twice`,
    NUL im Text 422 `mail.text_invalid`, sonst die Prüfungen des Schreibens
    (`mime/writing.check`: `mail.header_invalid`, `mail.address_unsupported`). Eine
    Antwort wird ungeprüft vorbefüllt (Adressen und Kennungen aus der Mail, nur gültige
    Kennungen, die letzten 20 Verweise, das Zitat in fester Form) und beim Senden
    geprüft; mehr als 50 Empfänger („allen antworten“, auch ein langes `Reply-To`)
    422 `mail.recipients_too_many`, nie still gekürzt.
- Senden (`mail/sending.py`, `transmitting.py`, Entscheidung 15): drei Schritte.
  - `begin` (eine Transaktion): `mailbox`, dann `mail_draft` gesperrt; eine von einer
    Freigabe gebundene `route_version`, die nicht mehr gilt, 409 `mail.draft_stale`
    (Task 19); Zustand (`send` aus `draft`/`failed`, `resend` aus `unknown`, `failed`
    oder einem abgelaufenen `sending`, nie während ein Senden läuft; sonst 409
    `mail.draft_state` mit `details.state`), `version`, ein nutzbares Postfach (409
    `mailbox.unavailable`), seine Pause (503), die Mail aus der Adresse des Postfachs
    (`compose`, kein Empfänger 422 `mail.recipients_missing`), dann die Grenzen:
    `HERD_MAIL_SEND_PER_DAY` in 24 Stunden über `mail_send_attempt` (jeder Versuch
    zählt, unbekannte und erneute auch) und
    10 in 10 Minuten (`RateLimiter` `long:mail-send:<mailbox>`, Wanduhr), sonst 429
    `mail.send_limited` mit `Retry-After`. Der Entwurf wird `sending` (`sending_at`,
    `version` + 1), der Versuch wird geschrieben, beides **vor** dem Senden
    festgeschrieben.
  - `transmit` ohne Transaktion durch das Tor: gesendet, sicher abgelehnt
    (`SendRefused`, auch `mail.busy` des Tors) oder unbekannt (`SendUnknown` und jeder
    andere Fehler); danach, wenn `file_sent`, die Ablage (ein Fehler dort nur
    `last_code` `mail.sent_copy_failed`).
  - `finish` (eine Transaktion): zuerst das Postfach (`backoff.after_call`; eine
    abgewiesene Anmeldung `needs_reconnect`), dann der Entwurf, nur solange er noch
    `sending` mit der Version aus `begin` und nicht abgelaufen ist: `sent` (`ended_at`,
    Audit `mail.sent` mit Postfach und Zahl der Empfänger), `failed` mit dem Code oder
    `unknown` mit dem Code; `version` + 1. `resend` schickt dieselbe Mail mit derselben
    `Message-ID`. Ein abgebrochener Aufruf zwischen den Schritten lässt `sending`
    stehen, nach `SEND_STALE` gelesen als `unknown`; nichts sendet sie von selbst noch
    einmal.
  - Gmail: eine Antwort trägt den `threadId` der beantworteten Mail (`mail_draft.thread`).
  - Solange ein Senden des Postfachs läuft (ein Entwurf `sending`, nicht abgelaufen),
    sind ein neuer Weg (`PATCH` mit Server, Port, Sicherung, Benutzername oder
    Passwort), „Neu verbinden“ und das Trennen (`DELETE /api/mailboxes/{id}` wie
    `POST /api/admin/mailboxes/{id}/disconnect`, `mailbox_rules.not_sending`; Review
    M11b MB-3) 409 `mailbox.sending`; ein `unknown` hält nichts auf.
- Übernehmen (`mail/takeover.py`, `takeover_router.py`, `quoting.py`,
  `ref_repository.py`, Task 14, Entscheidung 16; Migration `d7a3f9c1b5e2`; alle Routen
  `COUNTED`, Guard `session` bzw. für die Liste der der Aufgabe, Antworten
  `Cache-Control: no-store`):
  - Tabelle `mail_ref`: `mailbox_id` (beim Löschen des Postfachs `NULL`: die Kopie
    bleibt), `remote_id`, `message_id` (≤ 998, die `Message-ID` der Mail; fehlt sie,
    `NULL`), `message_id_hash` (SHA-256 der `Message-ID`, fehlt sie, von
    `remote:<remote_id>`), genau eines von `ticket_id` und `message_id_row` (Check
    `ck_mail_ref_target`, beide mit ihrem Ziel gelöscht), immer `space_id`,
    `created_at`. Eindeutig `(mailbox_id, message_id_hash)` für Aufgaben. Gelöscht mit
    der Aufgabe, der Nachricht oder dem Bereich (`core/retention.py`).
  - `POST /api/mailboxes/{id}/messages/{remote_id}/ticket` (`space_id`; 201
    `TakenOut` mit `ref`, `ticket_number`, `ticket_key`): zuerst `ticket.create` im
    Bereich (403/404, bevor der Mailserver gefragt wird), dann die Mail gelesen wie vom
    Posteingang (`mail.read`, gezählt, keine Transaktion während der Anbieter
    antwortet), dann das Postfach nach den Rechten von jetzt gesperrt, die Aufgabe und
    `mail_ref` in einem Savepoint. Ein zweites Mal aus derselben Mail 409
    `mail.already_taken`, `details.key` und `details.number` nur für eine Person, die
    die Aufgabe lesen darf; wer am eindeutigen Index verliert, behält keine Aufgabe und bekommt
    dieselbe Antwort.
  - `POST …/{remote_id}/thread` (`conversation_id`, `thread_root_id`; 201 `TakenOut`
    mit `message_id`, `conversation_id`): ein Kanal eines Bereichs, in dem sie
    schreiben darf, geprüft vor dem Mailserver; eine Direktnachricht 422
    `mail.thread_invalid`. Die Nachricht ist ihre (`MessageService.post`, ohne
    Erwähnungen), höchstens 20.000 Zeichen.
  - Form (`quoting.py`, rein): Titel ≤ 200 (`NO_SUBJECT` „(ohne Betreff)“, länger mit
    „…“), Beschreibung ≤ 100.000: `Von <Code-Spanne> am <UTC>`, `Hinweise:` mit den
    Codes des Lesens, der Text im Zaun (länger als jede Backtick-Folge im Text),
    `Anhänge:` mit den Namen als Code-Spannen; Namen, Adressen und Betreff als
    Code-Spannen (länger als jede Backtick-Folge, gepolstert); gekürzt mit dem Vermerk
    „(gekürzt, Original im Postfach)“ hinter dem Zaun. Die Oberfläche liest
    Erwähnungs-Tokens, Aufgabenschlüssel und Links nicht in Code (`MessageMarkdown`,
    `mentionsIn`, `ticketRefs`).
  - `GET /api/tickets/{number}/mail-refs` (wer die Aufgabe liest, sonst 404
    `ticket.not_found`; älteste zuerst, `limit`, `cursor`): `MailRefOut` mit `kind`,
    `space_id`, `created_at` und `can_open` (sie liest das Postfach jetzt,
    `access.may_read`); nur dann `mailbox_id` und `remote_id`.
  - Antworten aus der Aufgabe: `POST …/messages/{remote_id}/reply` mit `mail_ref_id`
    (ein Verweis einer Aufgabe, die sie liest, auf genau diese Mail, sonst 404
    `mail.ref_not_found`; trägt die Mail dort eine andere `Message-ID`, 409
    `mail.ref_moved`); der Entwurf merkt ihn sich (`mail_draft.mail_ref_id`,
    `DraftOut.mail_ref_id`, beim Löschen des Verweises `NULL`).
  - Audit `mail.taken_over` (Ziel `mail_ref`) mit Postfach, Bereich, Aufgabe oder
    Nachricht, nur IDs; die Ereignisse von Aufgabe und Nachricht tragen IDs wie immer.
- Für den Eingang (M11 Task 15a, Migration `f1c5a9e3d7b4`, noch ohne Schreiber; der
  Eingang selbst ist Task 15b):
  - `tickets/intake.create_from_outside(session, org_id, space_id, *, title,
    description_md)` legt eine Aufgabe mit dem System als Meldendem an
    (`work_item.reporter_type` `system`, ID `UUID(int=0)`): Art `task`, Priorität
    `normal`, der erste offene Status des Bereichs, Ereignis `ticket.created` und
    Audit `ticket.created` wie sonst; ein Titel über 200 oder mit NUL ist ein
    `ValueError`. Ausgaben nennen den Meldenden als `{type: system}`; `read_ticket`
    und `/mcp` schreiben „system“, die Oberfläche „E-Mail-Eingang“. Das System bekommt
    nie eine Benachrichtigung; sein Ereignis ist niemandes eigenes (keine `run_id`).
  - `messaging/mail_messages.post_mail(session, conversation, *, body, client_id)`
    schreibt eine Nachricht der Art `mail` (`author_type` `system`, ohne Autor) in
    den Faden einer Aufgabe: nur ein Text, dessen Inhalt ganz in einem Zaun steht
    (wie `mail/quoting.py` ihn schreibt, geprüft von `fenced_body`; sonst `ValueError`),
    ohne Erwähnungen, Karten oder Auslöser;
    derselbe `client_id` schreibt einmal (in einem anderen Gespräch `ValueError`).
    Sie zählt als ungelesen, benachrichtigt Zuständige und Meldende mit
    `ticket_comment` (nur IDs) und wird gefunden (Index `ix_message_search_text`);
    löschen kann sie, wer moderiert, bearbeiten niemand.
  - `mail/notifications.py`: `notification.mailbox_id` (Löschen mit dem Postfach),
    Grund `mail_paused`, einmal je Person und Postfach (neu geschrieben bei jedem
    Wechsel), angekündigt als das System. Gesagt wird beim Wechsel eines nutzbaren
    Postfachs auf `needs_reconnect` (ein verweigerter Zugang beim Lesen oder Senden,
    nur zur `route_version` des Aufrufs; „Prüfen“ mit verweigertem Passwort; eine
    umgestellte Mail-App) und beim Fortsetzen eines Postfachs, das auf einen Zugang
    wartet. Die Aktivität zeigt `ActivityOut.mailbox` (`id`, `label`, `space_id`,
    `state` wie jetzt, `last_code`), nie die Adresse (`messaging/activity_mail.py`;
    Beweis `tests/test_private_path_mail_activity.py`).
- Der Eingang (M11 Task 15b, Entscheidung 17, Migration `b6f2d8a4c1e7`):
  - `mailbox` dazu: `intake` (nur mit `space_id` und `intake_since`, Check
    `ck_mailbox_intake_team`), `intake_since`, `poll_cursor` (der Zeiger des Anbieters,
    ≤ 512), `last_polled_at` (Beginn des letzten Abrufs, der alles las), `next_poll_at`,
    `leased_until`, `failures`, `stuck_remote_id`, `stuck_tries`, `poll_skipped`
    (Migration `e5b1c7d3f9a2`: die im offenen Stapel übersprungenen Remote-IDs, ≤ 50,
    vergessen, sobald der Zeiger rückt). `PATCH
    /api/mailboxes/{id}` nimmt `intake` (`mail.moderate`; ein eigenes Postfach 422
    `mailbox.intake_team_only`; Einschalten setzt `intake_since` auf jetzt und vergisst
    Zeiger, Fehler und hängende Mail, Ausschalten nimmt `next_poll_at`; auditiert als
    `mail.changed` mit dem Feld `intake`). Eine Änderung und „Prüfen“ machen das
    Postfach fällig, nie vor `not_before`, und lassen eine laufende Lease los
    (`intake_switch.changed`, bei jeder Änderung, die `version` hebt: ein Worker, der
    mit ihr starb, hält nichts auf); „Prüfen“ und eine neue Gmail-Zustimmung setzen ein
    nach Fehlern angehaltenes Postfach fort und die Fehler zurück
    (`mailbox_check.settle`; Review M11b MB-2), lassen `mail.intake_limited` aber
    stehen (`forget_code`, MB-4). Ein neuer IMAP-Host, -Port oder Benutzername
    (`intake_switch.moved`, MB-5) vergisst Zeiger, `last_polled_at`, hängende und
    übersprungene Mail und setzt bei eingeschaltetem Eingang `intake_since` auf jetzt:
    Der neue Server wird ab dem Umzug gelesen, nie mit dem Zeiger des alten.
    `MailboxOut` zeigt `intake`, `intake_since`, `last_polled_at`.
  - Fällig (`Mailbox.due`): Eingang an, Bereich, `active` oder `failing`, ein Zugang,
    der Mail-Schalter der Organisation an, `next_poll_at` erreicht, kein `not_before`
    offen. `lease_repository.claim` (`SKIP LOCKED`, Lease 10 Minuten, nur Arten, die
    der Worker bedient). Je Postfach eine kurze Transaktion, die kopiert, was der
    Abruf braucht (`poll_reading.to_poll`: nichts bei anderer Version), dann
    `news(cursor, floor)` (Boden: IMAP `intake_since`, Gmail das spätere von
    `intake_since` und `last_polled_at` minus einer Stunde, `FLOOR_MARGIN`: Gmail
    datiert eine Mail bei der Annahme, die Uhr des Workers kann vorgehen), je Mail `fetch_text` und das Lesen im Kind
    ohne Transaktion; je Mail eine Transaktion mit Savepoint, nur für Lease und Version
    des Beginns (eine Änderung der Moderation dazwischen gewinnt: die Lease geht, nichts
    wird geschrieben; eine verlorene Lease schreibt nichts). Der Zeiger rückt erst nach
    einem ganz gelesenen Stapel; ein abgebrochener Stapel wird neu gelesen, und was
    schon übernommen ist, wird vor dem Holen an Message-ID und Remote-ID erkannt
    (`duplicate`). Ein Abruf endet nach `SHARE` (60 s), `PER_ROUND` (50 Mails) oder
    `MARGIN` (2 Minuten) vor dem Ende der Lease und ist dann sofort wieder fällig.
  - `intake.take` (Sperrreihenfolge 4: `mailbox` → Aufgabe → `mail_ref`): `own`,
    `duplicate`, `reply` (über `mail_ref.message_id_hash` oder `mail_draft.message_id`
    → `mail_ref_id`, nur dieses Postfachs und nur auf eine Aufgabe im Bereich des
    Postfachs, sonst eine neue Aufgabe; ein Verweis auf eine Nachricht,
    `message_id_row`, führt über ihren Faden zu dessen Aufgabe, nur bei einem Faden
    einer Aufgabe, `IntakeRepository.tickets_by_hash`, Review M11b MB-1; `post_mail` mit einer `client_id` aus
    Postfach, Kennung der Mail und Faden; ein `mail_ref` auf die Nachricht), `ticket`
    (`create_from_outside`, `quoting.as_ticket`; zu große oder unlesbare Mails mit dem
    Kopf als Titel und dem Code statt Text), `id_reused` (dieselbe Message-ID von einer
    anderen Mail: eine Aufgabe unter dem SHA-256 ihrer Bytes; eine IMAP-Mail einer
    anderen UIDVALIDITY ist die schon übernommene nur, wenn ihr INTERNALDATE unbekannt
    ist oder nicht nach `created_at` des Verweises plus einer Stunde liegt,
    `RENUMBERED_MARGIN`), `limited` (60 Aufgaben und Antworten zusammen in der Stunde,
    gezählt an den `mail_ref` des Eingangs, `written_since`, vor einer Antwort wie vor
    einer Aufgabe: nichts geschrieben, der Zeiger bleibt, `last_code`
    `mail.intake_limited`, einmal `mail_paused` an die Moderation; die Aktivität sagt
    es so; den Code löscht nur der Abruf, wenn er wieder schreibt oder alles liest,
    nie ein anderer beantworteter Aufruf). Eine Mail ohne Message-ID gilt unter dem
    SHA-256 der Bytes, die `fetch_text` lieferte (dieselben nach jeder Neunummerierung);
    ein Verweis von Hand unter `remote:<remote_id>` zählt weiter.
  - Fehler: scheitert eine Mail selbst (`mail.not_found`, `mail.too_large`, ihr
    Schreiben, oder `mail.protocol`/`mail.timeout`, nachdem im selben Abruf eine andere
    Mail geholt wurde) → `stuck_remote_id`/`stuck_tries`, nach drei Versuchen wird sie
    übersprungen (`skipped`, in `poll_skipped` bis der Zeiger rückt). Alles andere
    (`Throttled`, `NotAuthorized`, `mail.unreachable`, `blocked`, `tls`, ein Timeout
    ohne solchen Erfolg) ist ein Fehler des Postfachs und zählt nie gegen die Mail.
    Ein Abruf, der scheitert: `failures` + 1, `failing`, Rückzug 5 Minuten verdoppelt
    bis zu `max(Intervall, 1 Stunde)`; der
    fünfte `paused` mit `pause_code` `failures`, `version` + 1, `mail_paused` an die
    Moderation. `Throttled` setzt `not_before` (ein „Prüfen“ fragt davor nicht);
    verweigerter Zugang `needs_reconnect` (wie beim Lesen). Beweise:
    `tests/test_mail_intake.py`, `test_mail_poll_loop.py`, `test_mail_poll_real.py`,
    `test_mail_intake_switch.py`, `test_mail_intake_metrics.py`,
    `test_private_path_mail_intake.py`, `test_mail_intake_fixes.py`, die Beweise des
    Reviews `test_review_m11_task15b.py`, `test_review_m11_task15b_gmail.py`.
- Sperrreihenfolge: Schalter → Advisory-Sperre → `mailbox` → Zugang; `mailbox` →
  `mail_draft`; `mailbox` → Aufgabe → `mail_ref`.
