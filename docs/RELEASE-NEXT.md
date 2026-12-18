# to-herd-cats-ai: nächste Freigabe (noch nicht veröffentlicht)

Diese Notiz sammelt, Aufgabe für Aufgabe, was nach [`RELEASE-1.1.0.md`](RELEASE-1.1.0.md)
(Alembic-Revision `f9d5b3a7c1e4`, `backend/alembic/RELEASED`) dazukommt, bis zum
nächsten Tag; dann wird daraus die Notiz der nächsten Freigabe. Was bis 1.1.0 hier
stand, ist in `RELEASE-1.1.0.md` aufgegangen (die Einzelheiten je Aufgabe stehen in der
Geschichte des Repositorys).

Jede Revision nach `f9d5b3a7c1e4` ist nur erweiternd (`scripts/check_migrations.py`);
ein Zurückbau braucht `contract_of` einer freigegebenen Revision
([`BETRIEB.md`](de/BETRIEB.md#freigaben-und-updates)).

## Was neu ist

Was vor dem Tag `v1.1.0` kam, steht auch in
[`RELEASE-1.1.0.md`](RELEASE-1.1.0.md#zweisprachige-dokumente-rundgang-und-hostinger-stack-nach-dem-assistenten):

- Dokumente auf Englisch mit deutscher Kopie, der Rundgang in Bildern
  ([`TOUR.md`](TOUR.md), [`RUNDGANG.md`](de/RUNDGANG.md)), Demo-Daten auf Englisch
  oder Deutsch; alle Dokumente als Website (GitHub Pages, englisch und deutsch).
- Jedes Themendokument mit Bildern aus dem Rundgang, „Die App auf einen Blick“
  ([`FEATURES.md`](FEATURES.md), [`FUNKTIONEN.md`](de/FUNKTIONEN.md)); die
  Architekturgrafiken einmal, englisch beschriftet (`docs/architecture/`).
- Hostinger-Stack: Image `latest` als Standard, Profile `caddy` und `port`.
- Oberfläche nach der Prüfung gegen „unslop“ geglättet
  ([Bericht](superpowers/reviews/2026-12-18-unslop.md)).

## Einstellungen

Keine neuen.

## Hinweise zum Update

Keine.

## Bekannte Grenzen

Wie in [`RELEASE-1.1.0.md`](RELEASE-1.1.0.md#bekannte-grenzen), dazu:

- Ein Ticket aus dem E-Mail-Eingang beginnt seine Beschreibung immer deutsch („Von …
  am …“), auch in einer englischen Installation; ebenso heißen der offene Bereich
  „Allgemein“ und sein Kanal `#allgemein` immer so.
- Eine erste Person aus `HERD_BOOTSTRAP_*` hat keine gespeicherte Sprache; die Demo lädt
  für sie deutsch, bis sie im Profil Englisch wählt (der Assistent fragt die Sprache).
- Die Monatsansicht des Kalenders zeigt einen laufenden Sprint an jedem Tag als eigenen
  Eintrag; ein durchgehender Balken wäre ruhiger (Vorschlag aus der Prüfung gegen
  „unslop“).
