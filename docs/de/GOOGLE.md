# Google einrichten

[English](../GOOGLE.md) · **Deutsch**

Die App kann Google an fünf Stellen nutzen: **Anmelden** mit einem Google-Konto,
**verbundene Kalender**, **Google Drive**, **Gmail**-Postfächer und **Kopien der Sicherungen**. Jede davon braucht bei
Google einen OAuth-Client, den die Verwaltung in der App einträgt. Diese Anleitung richtet
alle fünf in einem Google-Cloud-Projekt ein, Schritt für Schritt. Du kannst nach jedem Teil
aufhören, den du brauchst: Jeder Teil funktioniert für sich.

Die Einzelheiten jedes Teils stehen in seinem Dokument: [Anmeldung](ANMELDUNG.md#google-einrichten),
[Kalender](KALENDER.md#für-die-verwaltung-eine-google-app-einrichten),
[Drive](DRIVE.md#für-die-verwaltung), [E-Mail](MAIL.md#für-die-verwaltung) und
[Kopien der Sicherungen](SICHERUNG.md#kopien-in-google-drive).

**Hinweis zum Test:** Die Seite der App ist gegen nachgebildete Google-Dienste geprüft. Die
Schritte in der Google Cloud Console folgen Googles Dokumentation (Dezember 2026); Google
benennt seine Menüs ab und zu um, ein Name kann also leicht abweichen.

- [Bevor du anfängst](#bevor-du-anfängst)
- [1. Ein Projekt und seine APIs](#1-ein-projekt-und-seine-apis)
- [2. Der Zustimmungsbildschirm](#2-der-zustimmungsbildschirm)
- [3. Der Client](#3-der-client)
- [4. Die App hier eintragen und ihre Rückruf-Adresse bei Google](#4-die-app-hier-eintragen-und-ihre-rückruf-adresse-bei-google)
- [5. Ausprobieren](#5-ausprobieren)
- [Eingeschränkter Zugriff: Drive und Gmail](#eingeschränkter-zugriff-drive-und-gmail)
- [Wenn etwas nicht geht](#wenn-etwas-nicht-geht)

![Verwaltung → Integrationen: die Schalter für Drive und E-Mail, die Google-Apps und die Übersicht der Verbindungen](../images/tour/de/35-integrations.webp)

## Bevor du anfängst

- Die Installation hat ihre **öffentliche Adresse** (`HERD_PUBLIC_URL`, im Docker-Server-Stack die
  `DOMAIN`): Google schickt die Leute dorthin zurück, sie muss also die Adresse sein, die
  alle benutzen, mit `https://`.
- Die Installation hat ihren **Schlüssel** (`HERD_SECRET_KEY`; im Docker-Server-Stack und mit
  Compose erzeugt ihn der Start). Ohne ihn lehnt die App ein Client-Secret ab und kann die
  Tokens, die Google ausgibt, nicht aufbewahren.
- Du bist Eigentümerin oder Verwalter der App.
- Du hast ein Google-Konto, das in der Google Cloud Console Projekte anlegen darf. Arbeitet
  deine Organisation mit Google Workspace, nimm ein Konto daraus: Dann kannst du die
  Zielgruppe **Intern** wählen (siehe unten), was dir Googles Prüfung erspart.
- Für Kalender, Drive und E-Mail ist der passende Schalter an: **Verwaltung →
  Kalender-Einstellungen** „Eigene Kalender verbinden“, **Verwaltung → Integrationen**
  „Google Drive“ und „E-Mail“. Die Anmeldung und die Kopien der Sicherungen
  brauchen keinen Schalter; die Kopien richtet eine Inhaberin oder ein Inhaber ein.

## 1. Ein Projekt und seine APIs

1. Öffne die [Google Cloud Console](https://console.cloud.google.com/) und lege ein Projekt
   an (oder wähle eines), zum Beispiel „To Herd Cats“.
2. Aktiviere unter **APIs & Dienste → Bibliothek** die APIs der Teile, die du nutzt:

   | Teil | Zu aktivierende API |
   |---|---|
   | Anmelden | keine |
   | Kalender | **Google Calendar API** |
   | Drive | **Google Drive API** |
   | Gmail | **Gmail API** |
   | Kopien der Sicherungen | **Google Drive API** |

## 2. Der Zustimmungsbildschirm

Google zeigt den Leuten einen Zustimmungsbildschirm, bevor sie der App Zugriff geben. Er wird
unter **Google Auth Platform** eingerichtet (früher „OAuth-Zustimmungsbildschirm“):

1. **Branding**: der Name der App, wie die Leute ihn sehen (etwa der Name deiner
   Organisation und „Workspace“), eine Support-Adresse und unter „Autorisierte Domains“ die
   Domain deiner Installation (`herd.example.com` → `example.com`).
2. **Zielgruppe** (Audience):
   - **Intern**, wenn alle, die sich anmelden oder verbinden, zu deiner eigenen
     Google-Workspace-Organisation gehören. Andere weist Google ab. Interne Apps prüft
     Google nicht.
   - **Extern** sonst. Die App beginnt im **Test**: Nur die dort eingetragenen Testnutzer
     können zustimmen, und Google beendet ihren Zugriff nach **sieben Tagen** (die
     Verbindung hier zeigt dann „Muss neu verbunden werden“). Für die dauerhafte Nutzung
     stellst du die App auf **In Produktion**; für Drive und Gmail verlangt Google dann
     vorher eine Prüfung (siehe [Eingeschränkter Zugriff](#eingeschränkter-zugriff-drive-und-gmail)).
3. **Datenzugriff** (Data Access): Füge die Bereiche (Scopes) der Teile hinzu, die du
   nutzt. Die App fragt genau diese an:

   | Teil | Bereiche |
   |---|---|
   | Anmelden | `openid`, `email`, `profile` |
   | Kalender | `…/auth/calendar.events`, `…/auth/calendar.calendarlist.readonly` |
   | Drive | `…/auth/drive.readonly` (nur lesen) |
   | Gmail | `…/auth/gmail.readonly`, `…/auth/gmail.send` |
   | Kopien der Sicherungen | `…/auth/drive.file` (nur Dateien, die die App selbst angelegt hat) |

   `…` steht für `https://www.googleapis.com`. Mehr fragt die App nie an: Sie ändert in
   Drive nur die Sicherungskopien, die sie selbst angelegt hat, und ändert, beschriftet oder löscht keine Mail.

## 3. Der Client

1. Wähle unter **Google Auth Platform → Clients** „Client erstellen“.
2. Anwendungstyp **Webanwendung**, ein beliebiger Name (zum Beispiel „To Herd Cats“).
3. Lass „Autorisierte Weiterleitungs-URIs“ vorerst leer: Die App zeigt die Adressen erst,
   wenn du den Client dort eingetragen hast (nächster Schritt).
4. Erstellen. Google zeigt die **Client-ID** und das **Client-Secret**. Kopiere beides
   jetzt (oder lade die JSON-Datei herunter): Google zeigt das Secret womöglich nicht noch
   einmal.

Ein Client kann alle fünf Teile bedienen: Du trägst dieselbe Client-ID und dasselbe Secret
in jedem Teil ein und hinterlegst die Rückruf-Adresse jedes Teils bei diesem einen Client.
Du kannst auch einen Client je Teil anlegen, etwa um Drive zu widerrufen, ohne die Anmeldung
anzufassen. Für die Sicherungskopien ist ein eigener Client am besten: Wird ein Teil getrennt,
widerruft Google den Zugang des Kontos für den ganzen Client. Mit einem gemeinsamen hörten die
Kopien also auf, wenn jemand mit demselben Konto einen Kalender trennt, und umgekehrt. Behalte
diesen Client auf Dauer: Nur der Client, der eine Kopie angelegt hat, sieht sie wieder.

## 4. Die App hier eintragen und ihre Rückruf-Adresse bei Google

Für jeden Teil, den du nutzt: Client-ID und Secret in der App eintragen, die Rückruf-Adresse
kopieren, die sie dann zeigt, und bei Google unter den **Autorisierten Weiterleitungs-URIs**
des Clients hinzufügen. Jeder Teil hat seine eigene Adresse, und Google lehnt eine
Zustimmung ab, deren Adresse fehlt.

| Teil | Wo in der App | Knopf | Die Rückruf-Adresse |
|---|---|---|---|
| Anmelden | **Verwaltung → Anmeldung** | „Google hinzufügen“ | auf der Karte des Anbieters und unter „Bearbeiten“ |
| Kalender | **Verwaltung → Kalender-Einstellungen**, „Google-Apps“ | „Google-App anlegen …“ | „Weiterleitungs-URI kopieren“ an der App |
| Drive | **Verwaltung → Integrationen**, „Google-Apps für Drive“ | „Google-App anlegen …“ | „Rückruf-Adresse kopieren“ an der App |
| Gmail | **Verwaltung → Integrationen**, „Google-Apps für Gmail“ | „Google-App anlegen …“ | an der App als „Rückruf-Adresse für Google“ |
| Kopien der Sicherungen | **Verwaltung → Sicherung**, „Kopien in Google Drive“ | „Google-App eintragen …“ | dort „Weiterleitungsadresse kopieren“ |

Der Name, den du einer App hier gibst, ist der, den die Leute beim Verbinden sehen; gibt es
nur eine App, müssen sie nie wählen. Das Client-Secret wird verschlüsselt gespeichert und nie
wieder angezeigt.

Für die Anmeldung entscheidest du im Dialog des Anbieters außerdem, ob sich Leute ohne Konto
selbst registrieren dürfen (nur mit den Domains, die du nennst; jedes solche Konto wartet auf
die Freigabe durch die Verwaltung), und schaltest den Anbieter **ein**, sobald Google die
Adresse kennt. Einzelheiten: [Anmeldung](ANMELDUNG.md#google-einrichten).

![Verwaltung → Anmeldung: die Anbieter, mit „Google hinzufügen“ für die Anmeldung mit einem Google-Konto](../images/tour/de/49-sign-in-providers.webp)

## 5. Ausprobieren

- **Anmelden**: Melde dich ab; die Anmeldeseite zeigt jetzt „Mit Google anmelden“.
- **Kalender**: Im Kalender das Menü „Kalender verwalten“ → „Verbundene Kalender …“ → ein
  Google-Konto verbinden, bei Google zustimmen, dann einen Kalender verknüpfen
  ([Kalender](KALENDER.md#google-kalender-verbinden-für-personen)).
- **Drive**: Im Profil unter „Google Drive“ das Konto verbinden; die Moderation eines
  Team-Bereichs verbindet den Bereich auf seiner Seite ([Drive](DRIVE.md#für-personen)).
- **Gmail**: Im Profil unter „E-Mail“ ein Gmail-Postfach hinzufügen; die Moderation
  eines Team-Bereichs fügt eines auf seiner Seite hinzu ([E-Mail](MAIL.md#für-personen)).
- **Kopien der Sicherungen**: Unter Verwaltung → Sicherung „Mit Google verbinden“ drücken; die
  neueste Sicherung wird sofort kopiert ([Kopien in Google Drive](SICHERUNG.md#kopien-in-google-drive)).

Die Übersichten der Verwaltung (Kalender-Einstellungen, Integrationen) führen die Verbindung
dann mit ihrem Zustand. Inhalte zeigen sie nie.

## Eingeschränkter Zugriff: Drive und Gmail

Google zählt `drive.readonly` und `gmail.readonly` zu den **eingeschränkten** Bereichen
(restricted scopes). Daraus folgt:

- Mit der Zielgruppe **Intern** (nur deine eigene Workspace-Organisation) gibt es keine
  Prüfung. Das ist für ein Unternehmen mit Google Workspace der einfachste Weg.
- Mit **Extern** und **Test** können die eingetragenen Testnutzer verbinden, müssen aber alle
  sieben Tage neu verbinden.
- Mit **Extern** und **In Produktion** verlangt Google seine Verifizierung und für
  eingeschränkte Bereiche eine Sicherheitsprüfung durch eine von Google benannte Stelle,
  bevor Leute außerhalb der Testnutzer zustimmen können. Das dauert und kann Geld kosten;
  plane es ein, bevor du Drive oder Gmail Leuten außerhalb deiner Organisation zusagst.

Kalender, Anmeldung und die Kopien der Sicherungen nutzen keine eingeschränkten Bereiche. Eine externe App mit
Kalenderzugriff kann Google trotzdem prüfen, wenn du sie in Produktion stellst.

E-Mail ohne Google (IMAP und SMTP mit einem App-Passwort) braucht nichts davon: siehe
[E-Mail](MAIL.md#für-personen).

## Wenn etwas nicht geht

| Was du siehst | Wahrscheinliche Ursache |
|---|---|
| Google meldet `redirect_uri_mismatch` | die Rückruf-Adresse des Teils fehlt am Client, oder die öffentliche Adresse der Installation weicht von der ab, die die Leute benutzen |
| Google meldet, die App sei gesperrt, oder „Zugriff verweigert“ für eine Person | Zielgruppe Intern und die Person gehört nicht zur Organisation, oder Zielgruppe Extern im Test und die Person ist kein Testnutzer |
| Eine Verbindung zeigt nach einer Woche „Muss neu verbunden werden“ | Zielgruppe Extern im Test: Google beendet den Zugriff von Testnutzern nach sieben Tagen |
| Die App speichert das Client-Secret nicht und nennt den fehlenden Schlüssel | der Betrieb hat `HERD_SECRET_KEY` nicht gesetzt |
| Profil, Bereich oder Kalender sagen, das Verbinden sei ausgeschaltet | der Schalter für diesen Teil ist aus (Kalender-Einstellungen, Integrationen) |
| Google meldet, eine API sei nicht aktiviert | Schritt 1: die API des Teils ist in diesem Projekt nicht aktiviert |

Die Zustände einzelner Verbindungen und was eine Person dann tut, stehen im Dokument jedes
Teils: [Kalender](KALENDER.md), [Drive](DRIVE.md), [E-Mail](MAIL.md), [Sicherung](SICHERUNG.md#kopien-in-google-drive).
