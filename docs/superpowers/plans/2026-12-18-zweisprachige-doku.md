# Zweisprachige Doku, Rundgang, Pages und Docker-Steuerung — Umsetzungsplan

> **Für ausführende Agenten:** Arbeite nach den Superpowers-Skills (TDD wo Verhalten
> entsteht, verification-before-completion). `CLAUDE.md` gilt. Schritte tragen Kästchen.

**Auftrag (Jan, 18.12.2026 10:08 Berlin):** README, Doku und Setup auf Englisch und
Deutsch, leicht wechselbar, **Englisch als Standard**, die deutsche Fassung verlinkt
(Bestehendes nachnutzen). Eine ausführliche Installationsanleitung. Ein Rundgang durch
die App mit Screenshots, auch der bisher fehlenden Ansichten, eventuell über GitHub
Pages. Vorher die Oberflächen mit unslop (github.com/heydamir/unslop) prüfen. Ein
Docker-Setup, das mit Hostinger verträglich ist, beim Aktualisieren automatisch den
neuesten Stand nimmt und in Compose und `.env` Ports oder Domains steuern lässt.

**Abnahme:** (a) `README.md` und `docs/*.md` sind Englisch; jede Seite verlinkt oben ihre
deutsche Fassung (`README.de.md`, `docs/de/*.md`) und umgekehrt. (b) Die Hilfe-Links der
App öffnen die Fassung der eingestellten Sprache, Anker eingeschlossen. (c) Alle
Dokumenttests laufen für beide Sprachen (Links und Anker, Einstellungen, ASVS-Zeilen).
(d) `docker-compose.yml` ohne `.env` startet wie bisher (Hostinger-Regeln, statischer
Test); Standard-Tag `latest`, das Release veröffentlicht `latest`; zwei abschaltbare
Profile für eigene Ports. (e) `docs/TOUR.md` und `docs/de/RUNDGANG.md` mit Bildern jeder
Hauptansicht in der jeweiligen Sprache, mit Demo-Daten in dieser Sprache. (f) Eine
GitHub-Pages-Seite mit Sprachumschalter wird von einer Action aus `docs/` gebaut.
(g) unslop-Prüfbericht liegt vor, seine Befunde sind behoben oder begründet belassen.

---

## Entscheidungen

1. **Ablage.** Englisch liegt dort, wo heute Deutsch liegt (`README.md`, `docs/`), mit
   englischen Dateinamen. Deutsch wandert unverändert per `git mv` nach `README.de.md`
   und `docs/de/` (deutsche Dateinamen bleiben, Links darin werden um eine Ebene
   angepasst). Namen: INSTALLATION, HOSTINGER, USAGE (BENUTZUNG), SIGN-IN (ANMELDUNG),
   CONFIGURATION (KONFIGURATION), OPERATIONS (BETRIEB), BACKUP (SICHERUNG), SECURITY
   (SICHERHEIT), WIKI, MESSAGING (NACHRICHTEN), TICKETS, CALENDAR (KALENDER), AI (KI),
   AI-AGENTS (AGENTEN; nicht `AGENTS.md`, das lesen Coding-Agenten als Anweisung), MCP,
   DRIVE, MAIL, TOUR (RUNDGANG). Architektur: `docs/architecture/README.md` (EN) und
   `docs/de/architektur/README.md`; die Bilder bleiben in `docs/architektur/` (gemeinsam).
   Das Helm-README wird Englisch, `README.de.md` daneben.
2. **Nicht übersetzt** (bleiben Deutsch, in `docs/`, von beiden Sprachen verlinkt mit
   „(German)“): `STECKBRIEF.md`, `RELEASE-*.md`, `demo/`, `superpowers/`.
3. **Umschalter:** erste Zeile nach der Überschrift jeder Seite:
   `**English** · [Deutsch](de/X.md)` bzw. `[English](../X.md) · **Deutsch**`.
4. **Begriffe:** Die englische Doku nennt Oberflächenbegriffe so, wie die englische
   Oberfläche sie zeigt (`frontend/src/locales/en/*.json`), z. B. „Verwaltung →
   Sicherung“ → die englische Beschriftung des Schlüssels. Fachbegriffe: space (Bereich),
   owner (Inhaberin), administration (Verwaltung), release (Freigabe eines Agenten­
   schritts: „approval“, wie die UI), setup wizard, AI colleague/agent wie die UI.
5. **Tests beider Sprachen:** `test_doc_links` prüft `README*.md`, `docs/*.md`,
   `docs/de/*.md`, beide Architektur- und Helm-READMEs. `test_settings_doc` und
   `test_security_doc` laufen je Sprache mit ihrer Schreibweise (DE: „leer“, deutsche
   Ziffern, „erfüllt/nicht anwendbar/Lücke/Abweichung“; EN: „empty“, englische Ziffern,
   „met/not applicable/gap/deviation“). Ein neuer Test prüft, dass jede englische Seite
   ihre deutsche Fassung verlinkt und umgekehrt.
6. **Hilfe-Links:** `features/shared/help/docs.ts` kennt je Dokument beide Pfade und je
   Anker beide Schreibweisen (`ANCHORS`, ein Schlüssel je Anker); `docUrl` nimmt die
   Sprache von i18n. Ein Test prüft jeden Anker gegen die Überschriften beider Dateien.
7. **Docker.** (a) Standard-Tag `latest` (`HERD_IMAGE_TAG`), `release.yml` schiebt
   zusätzlich `latest`; `pull_policy: always` bleibt, also holt jede Bereitstellung den
   neuesten Stand; wer festhalten will, setzt `1.1` oder `1.1.0`. Migrationen sind
   abwärtsverträglich, die Sicherung läuft täglich; die Anleitung rät zu einer Sicherung
   vor dem Update. (b) Ports: zwei Dienste mit Compose-Profilen, ohne Profil nie
   gestartet (Hostinger unverändert): `caddy` (eigener Caddy mit automatischem HTTPS für
   `DOMAIN`, Ports `HTTP_PORT`/`HTTPS_PORT`, Standard 80/443, für Server ohne Traefik)
   und `port` (die App als HTTP auf `APP_BIND:APP_PORT`, Standard `127.0.0.1:8080`, für
   einen eigenen Reverse-Proxy). Eingeschaltet über `COMPOSE_PROFILES` in `.env`, das
   Compose selbst liest. Beide nutzen das Caddy-Image (Apache-2.0, per Digest), Befehl
   `caddy reverse-proxy …` ohne Datei und ohne Shell. (c) Domain bleibt `DOMAIN`.
   (d) `.env.example` wird Englisch (Hostinger zeigt sie als `.env`). Der statische Test
   erlaubt `ports` nur an Diensten mit Profil.
8. **Englische Demo-Daten.** Der Rundgang auf Englisch braucht englische Inhalte. Die
   Demo lädt in der Sprache der ladenden Inhaberin (`locale` ihres Profils; CLI
   `--locale`, Standard `de`, damit Smokes und Tests unverändert bleiben). Texte je
   Sprache in einer Tabelle je Baustein; Namen der Personen bleiben (Anna, Ben, Clara).
9. **Rundgang.** Der bestehende Gang (`e2e/walk/`) bekommt eine Sprache
   (`HERD_WALK_LANG=en|de`), stabile englische Stationsnamen und weitere Stationen
   (Einrichtung, Erste Schritte, Drive-Links, Postfach, Freigabe, Automation, verbundene
   Kalender, MCP-Token, Einstellungen). Bilder: `docs/images/tour/<lang>/NN-name.webp`
   (verlustarm verkleinert), README und USAGE nutzen sie statt `docs/bilder/`.
10. **Pages.** `docs/site/build.py` (nur Bauzeit) stellt zwei Bäume zusammen (en unter
    `/`, de unter `/de/`), schreibt Links auf Dateien außerhalb der Seite in GitHub-
    Adressen um und baut mit MkDocs Material (Versionen gepinnt in
    `docs/site/requirements.txt`); Sprachwahl über `extra.alternate`. Action
    `.github/workflows/pages.yml` bei Push auf `main`. Pages wird nach dem Merge per API
    auf „GitHub Actions“ gestellt.
11. **unslop.** Prüfliste `references/signs.md` und die neun Pässe gegen die Bilder des
    Rundgangs; leichte Befunde werden im Polier-Modus behoben (Marke, Palette, Layout
    bleiben), der Bericht liegt in `docs/superpowers/reviews/2026-12-18-unslop.md`.
    unslop ist CC BY 4.0; nichts davon wird ins Repo kopiert, der Bericht nennt die Quelle.

## Aufgaben

### Task 1: Docker (Entscheidung 7)
- [ ] Test zuerst: `test_hostinger_compose.py` (Profile, Ports nur mit Profil, Tag-Standard
      `latest`, `.env.example` nennt die neuen Werte), `check-chart-version.sh` akzeptiert
      `latest` als Standard.
- [ ] `docker-compose.yml`, `.env.example` (Englisch), `release.yml` (`latest`).
- [ ] `hostinger-smoke.sh` unverändert grün (ohne Profil); `docker compose config -q` mit
      leerer `.env` und mit jedem Profil.

### Task 2: Verschieben (Entscheidung 1–3)
- [ ] `git mv` der deutschen Dateien, Linkkorrektur per Skript, Umschalterzeilen.
- [ ] Referenzen in Tests, Code-Kommentaren, `docs.ts`, `CLAUDE.md` vorläufig auf `docs/de/`.

### Task 3: Übersetzen (parallel, je Gruppe ein Agent)
- [ ] Gruppen: README+INSTALLATION+HOSTINGER; USAGE+CONFIGURATION+OPERATIONS; BACKUP;
      SECURITY+SIGN-IN; WIKI+MESSAGING+TICKETS; CALENDAR (zwei Hälften); AI+MCP;
      AI-AGENTS; DRIVE+MAIL; Architektur- und Helm-README.
- [ ] Je Datei: gleiche Gliederung, gleiche Tabellen, Links auf die englischen Namen,
      Oberflächenbegriffe aus `locales/en`.

### Task 4: Tests und Hilfe-Links beider Sprachen (Entscheidung 5, 6)

### Task 5: Ausführliche Installationsanleitung
- [ ] `INSTALLATION.md` neu: Voraussetzungen, Hostinger Schritt für Schritt, eigener
      Server mit Traefik, ohne Traefik (`caddy`), hinter eigenem Proxy (`port`),
      Domain und DNS, erste Person, Updates (`latest`, festhalten, Sicherung vorher),
      Fehlersuche; deutsche Fassung gleichen Inhalts.

### Task 6: Englische Demo-Daten (Entscheidung 8)

### Task 7: unslop-Prüfung und Behebung (Entscheidung 11)

### Task 8: Rundgang (Entscheidung 9)

### Task 9: Pages (Entscheidung 10)

### Task 10: Review (frischer Prüfer), Befunde beheben, PR, CI grün, Merge, Pages an
