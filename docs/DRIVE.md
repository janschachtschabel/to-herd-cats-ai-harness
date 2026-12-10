# Google Drive

Mit Google Drive verbinden Personen ihre eigene Ablage oder die eines Bereichs, damit
später Dateien an Seiten, Aufgaben und Bereichen verwiesen und gelesen werden können.
Diese Datei wächst mit M11 mit; bisher gebaut sind die Grundlagen (Task 1: Zugänge,
Rechte, Schalter), der nur lesende Drive-Client (Task 2), die **Verbindungen**
(Task 3) und die **Verweise** an Seiten, Aufgaben und Bereichen (Task 4, nur über die
Schnittstelle). Durchsuchen, Vorschau und die Oberfläche folgen.

## Für Personen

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
- **Trennen** einer Verbindung lässt ihre Verweise mit ihrem Titel stehen. Verbindet
  die Moderation den Bereich neu, übernimmt die neue Verbindung die Verweise, die über
  die alte Bereichsverbindung entstanden waren; wer eine solche Datei erneut anhängt,
  bindet den alten Verweis neu, statt einen zweiten zu machen.

## Für die Verwaltung

- **Drive-Apps**: Die Verwaltung trägt eine Google-App für Drive ein (Name, Client-ID,
  Geheimnis; Endpunkte und der Umfang „Drive lesen“ kommen aus der Vorlage) und meldet
  die angezeigte Rückruf-Adresse bei Google an. Personen wählen beim Verbinden unter
  diesen Apps; sie sehen nur deren Namen.
- Den Schalter für Drive gibt es unter den Integrationen; er ist anfangs **aus**.
  Ausschalten pausiert jede Verbindung, Einschalten setzt genau die fort, die der
  Schalter pausiert hat (die einer deaktivierten Person bleibt pausiert, bis sie wieder
  aktiv ist).
- Wer Drive verwaltet, sieht in der Übersicht **alle** Verbindungen mit Person oder
  Bereich, Name und Zustand, nie Inhalte, und kann jede trennen (protokolliert als
  durch die Verwaltung getrennt). Über eine fremde Verbindung lesen kann die Verwaltung
  nicht; liest eine Administratorin über die Verbindung eines Bereichs, in dem sie
  nicht Mitglied ist, wird das protokolliert.
- Ändert die Verwaltung die Endpunkte einer Drive-App, gehen deren Zugänge verloren:
  Die Verbindungen bleiben, stehen auf *neu verbinden* und ihre Personen bzw.
  Moderationen werden benachrichtigt. Neu verbinden geht dann über eine Drive-App.

- Verwaltungsmacht öffnet keinen Verweis über die Verbindung einer anderen Person;
  Listen über mehrere Ziele zeigen nur Verweise aus Bereichen, in denen man Mitglied
  ist. Wer ein Ziel nicht lesen kann, erfährt nichts über seine Verweise.

Für Entwickler: `backend/app/modules/drive/` (`accounts.py`, `ending.py`,
`notifications.py`, `consent.py`; Verweise: `links.py`, `details.py`, `link_store.py`,
`attaching.py`, `sight.py`), `oauth/purpose_hooks.py`; Abschnitt „Nachschlagen“.

## Betrieb

- Keine neue Einstellung. Die Identität eines Google-Kontos wird nur als HMAC unter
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
  Autorin also mehr Anfragen an dessen Google-Kontingent stellen als beim Öffnen.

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
