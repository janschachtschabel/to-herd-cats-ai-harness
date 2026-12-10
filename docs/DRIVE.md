# Google Drive

Mit Google Drive verbinden Personen ihre eigene Ablage oder die eines Bereichs, damit
später Dateien an Seiten, Aufgaben und Bereichen verwiesen und gelesen werden können.
Diese Datei wächst mit M11 mit; bisher gebaut sind die Grundlagen (Task 1: Zugänge,
Rechte, Schalter), der nur lesende Drive-Client (Task 2) und die **Verbindungen**
(Task 3). Verweise, Vorschau und die Oberfläche folgen.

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
  ausgeschaltet ist.
- **Benachrichtigung**: Muss eine Verbindung neu verbunden werden, erfährt es ihre
  Person, bei einem Bereich alle, die ihn gerade moderieren, einmal in der Aktivität.
  Die Meldung nennt den Namen der Verbindung und ihren Zustand jetzt.

## Für die Verwaltung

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

Für Entwickler: `backend/app/modules/drive/` (`accounts.py`, `ending.py`,
`notifications.py`, `consent.py`), `oauth/purpose_hooks.py`; Abschnitt „Nachschlagen“.

## Betrieb

- Keine neue Einstellung. Die Identität eines Google-Kontos wird nur als HMAC unter
  `HERD_SECRET_KEY` gespeichert (mit dem Fingerabdruck des Schlüssels; nach einem
  Schlüsselwechsel gilt auch `HERD_SECRET_KEY_PREVIOUS`, ein unbekannter Schlüssel lernt
  das Konto beim nächsten Verbinden neu). Ohne Schlüssel scheitert das Verbinden
  (`failed`).
- Beim Verbinden fragt der Server einmal `GET https://www.googleapis.com/drive/v3/about`
  (`fields=user(permissionId)`) über den Egress-Schutz, ohne offene Transaktion.
- Aufbewahrung: Eine Verbindung bleibt, bis sie getrennt wird oder ihre Person bzw. ihr
  Bereich geht (dann vorher bei Google widerrufen).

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
- Rückkehr von Google: `/drive/connected?status=connected|denied|failed|invalid|issuer_mismatch|other_account`.
  `other_account`: die Zustimmung kam von einem anderen Google-Konto; nichts wird
  gespeichert, die neuen Tokens werden sofort widerrufen.
- Audit (nur IDs, Gründe, Zahlen): `drive.connected` (`ownership`, `first`,
  `space_id`), `drive.renamed`, `drive.disconnected` (`reason`: `disconnected`,
  `by_admin`, `user_deleted`, `space_deleted`), `drive.paused`/`drive.resumed`
  (`reason`, `count`, `ids`).
- Benachrichtigung `drive_reconnect` (Ziel `notification.drive_account_id`, eine je
  Person und Verbindung, erneuert): bei einer verweigerten Zustimmung von Google
  (`last_code` ein `google.*`-Code) und bei verlorenem Zugang (`drive.access_lost`),
  nur beim Wechsel aus *aktiv*. Die Aktivität zeigt sie der Person der Verbindung bzw.
  denen, die den Bereich jetzt moderieren (`drive_account`: `id`, `label`,
  `space_id`, `state`).
- Sperrreihenfolge: Schalter → `drive_account` → Zugang.
