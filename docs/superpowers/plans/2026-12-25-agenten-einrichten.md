# Plan: Agenten einrichten

Entwurf: `docs/superpowers/specs/2026-12-25-agenten-einrichten-design.md`. Test zuerst,
ein Commit je Aufgabe, nach A und B je ein Review mit Behebung.

**A Einrichten**
- [ ] A1 Backend: Migration (`agent.reads_open_spaces`, `automation.watch_space_id`, weiter
  gefasste Prüfungen); `roles` beachtet den Schalter; Create/Update/Out; Tests: offener
  Bereich zu, Mitgliedschaft darin offen, Lauf, MCP-Token, eigener Agent.
- [ ] A2 Backend: `GET /api/automations?agent_id=` für die eigenen Aufgaben.
- [ ] A3 Oberfläche: kleines Fenster (Name, Beschreibung, Status), danach Detailansicht.
- [ ] A4 Oberfläche: Abschnitte Anweisung, Wissensbereiche, Modell und Grenzen.
- [ ] A5 Oberfläche: Skills mit Bibliothek, Aufgaben mit „Neu“, beides auch bei eigenen.
- [ ] A6 Review A.

**B Auslöser**
- [ ] B1 `page.changed` aus dem Wiki; B2 `mail.received` aus dem Eingang;
  B3 `calendar.changed`; B4 sammelnde Regeln; B5 beobachteter Bereich.
- [ ] B6 Oberfläche und Texte; B7 Private-Path-, Schleifen- und Rennentests; B8 Review B.

**C Abschluss**: Doku beider Sprachen, RELEASE-NEXT, CLAUDE.md, e2e, PR, CI.
