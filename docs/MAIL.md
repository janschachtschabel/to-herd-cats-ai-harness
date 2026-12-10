# Postfächer

Mit einem Postfach lesen Personen und Agenten später Mails eines Kontos im System und
schreiben Entwürfe, die erst nach einer Freigabe gesendet werden. Diese Datei wächst mit
M11 mit; bisher gebaut sind die Grundlagen (Task 1: Zugänge, Rechte, Schalter), das
Lesen von Mails in einem eigenen Prozess (Tasks 6 bis 9) und die **Postfächer selbst**
(Task 11: verbinden, prüfen, ändern, trennen). Posteingang, Entwürfe, Senden und die
Oberfläche folgen.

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
  (ein anderes ändert nichts, die Seite sagt es).
- **Zustände**: *aktiv*; *neu verbinden* (die Zustimmung fehlt noch, der Server nimmt
  das Passwort nicht mehr an, oder die Verwaltung hat die Google-App umgestellt);
  *pausiert* (die Verwaltung hat Mail ausgeschaltet, das Konto der Person ist
  deaktiviert, oder das Postfach scheiterte mehrmals).
- **Was eine Liste zeigt**: die eigenen Postfächer und die der Bereiche, in denen man
  Mails lesen darf, mit Adresse, Servern und Zustand; nie ein Passwort oder Token. Ein
  eigenes Postfach sieht und nutzt nur seine Person, auch die Verwaltung nicht, und
  nur, solange sie Mail nutzen darf: Wird sie zum Gast, ruht ihr Postfach für sie (sie
  kann es noch trennen), wie bei Google Drive.
- **Trennen** entfernt das Postfach und seinen Zugang (Gmail: vorher bei Google
  widerrufen). Trennen geht auch, wenn Mail ausgeschaltet ist.

## Für die Verwaltung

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
- Ändert die Verwaltung die Endpunkte einer Mail-App, gehen deren Zugänge verloren:
  Die Postfächer bleiben und stehen auf *neu verbinden*. Neu verbinden geht dann über
  eine Mail-App.

Für Entwickler: `backend/app/modules/mail/` (`mailboxes.py`, `mailbox_changes.py`,
`access.py`, `ending.py`, `gmail_consent.py`), `oauth/purpose_hooks.py`; Abschnitt
„Nachschlagen“.

## Betrieb

- Keine neue Einstellung. `HERD_MAIL_ALLOWED_HOSTS` (API und Worker) lässt Mailserver
  im eigenen Netz oder auf anderen Ports als 993, 143 (IMAP) und 465, 587 (SMTP) zu;
  sie steht noch in keiner Compose-Datei und nicht im Chart (M11 Task 21).
- Passwörter liegen nur als `enc:` unter `HERD_SECRET_KEY`; ohne Schlüssel scheitert
  das Verbinden (422 `secrets.key_missing`), bevor ein Server gefragt wird.
- Beim Verbinden, Ändern und Prüfen fragt die API die Server ohne offene Transaktion;
  bei Gmail fragt sie nach der Zustimmung einmal `GET
  https://gmail.googleapis.com/gmail/v1/users/me/profile` (`emailAddress`) über den
  Egress-Schutz.
- Aufbewahrung: Ein Postfach bleibt, bis es getrennt wird oder seine Person bzw. sein
  Bereich geht (Gmail dann vorher bei Google widerrufen).

## Nachschlagen: die Regeln im Einzelnen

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
  seine Adresse, gekürzt auf 120 Zeichen (R11-3).
- Ein Postfach nutzen (`access.for_use`, die eine Stelle, die einen Zugang herausgibt):
  ein eigenes nur seine Person und nur, solange sie `mail.connect` hält (sonst 404
  `mailbox.not_found`, wie Drives eigene Verbindungen, R11-5); das eines Bereichs mit
  dem Recht jetzt (eine
  Administratorin ohne Mitgliedschaft protokolliert); pausiert oder ohne Zugang 409
  `mailbox.unavailable` mit `details.state`; Gmail bis Task 10 409
  `mailbox.provider_unavailable`.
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
- Sperrreihenfolge: Schalter → Advisory-Sperre → `mailbox` → Zugang.
