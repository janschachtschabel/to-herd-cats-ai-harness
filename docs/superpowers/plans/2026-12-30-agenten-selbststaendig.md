# Agenten arbeiten selbstständig: Umsetzungsplan

> **For agentic workers:** Use superpowers:executing-plans (inline).

**Goal:** Agenten schreiben auf Wunsch selbst, hören auf Kanäle und lassen sich in Worten einrichten.
**Architecture:** Ein Schalter am Agenten, ein Ereignistyp mehr, vier Werkzeuge; alles auf dem bestehenden Lauf, den Rechten und dem Protokoll.
**Tech Stack:** FastAPI, SQLAlchemy, Alembic, React; keine neue Abhängigkeit.
**Spec:** `docs/superpowers/specs/2026-12-30-agenten-selbststaendig-design.md`

## Global Constraints
CLAUDE.md; eine Migration auf `a7c1e5d9f3b8`, nur erweiternd; Inhalte nie in Outbox, Log, Audit.

## Review Focus
- Mail von außen im Lauf eines selbstständigen Agenten: `send_mail` fragt weiter.
- Eintrag `confirm` bleibt trotz Schalter `confirm`.
- Regel, die durch eigene Seiten geweckt würde: ein Lauf, nicht vier.
- Nachricht im gelöschten Faden, Nachricht mit Erwähnung des Agenten: kein Doppellauf.
- Person verliert den Kanal: Regel erzählt nichts mehr.

### Task 1: Schalter und Stufe 3 für persönliche Agenten (S1, S2)
Files: Migration `20271230_…_autonomous_agents.py` (auch Spalten von Task 3), `agents/{models,schemas,service,personal,grants}.py`, `toolbox/policy.py`, `step_checks.py`.
Produces: `agent.autonomous: bool`; `watched(grant, spec, *, event_rule, outside=False, autonomous=False)`; `PERSONAL_MAX_LEVEL = 3`.
- [ ] Tests: `test_agent_autonomy.py` (watched-Tabelle, Route, extern 422, persönlich Stufe 3 ja, 4 nein, Audit) → rot → bauen → grün → Commit

### Task 2: `create_page` (S4)
Files: `toolbox/wiki_creating.py`, `catalog_acting.py`, `assistant/areas.py`, `mcp_tools/run_answer.py`.
- [ ] Tests: direkt/Vorschlag, veröffentlicht, Version mit Lauf, gesperrte Elternseite, Leserkreis → Commit; Wiki-Thread benachrichtigen

### Task 3: `message.posted`, `read_channel`, S6
Files: `automations/{models,schemas,schedule,placing,event_rules,event_sight,event_repository,runs,repository,term}.py`, `runtime/context.py`, `toolbox/channel_reading.py`.
Produces: `EventType.MESSAGE_POSTED`; `EventIn.channel_id`; `automation.filter_conversation_id`.
- [ ] Tests: `test_event_rules_messages.py`, `test_agent_read_channel.py`; persönlicher Agent hört im eigenen Bereich → Commit

### Task 4: Auslöser in Worten (S7), neueste E-Mails (S9)
Files: `toolbox/automation_tools.py`, `mail_reading.py`.
- [ ] Tests: `test_agent_automation_tools.py`, `test_agent_mail_tools.py` → Commit

### Task 5: Oberfläche (S1–S3, S5, S7, S8)
Files: `features/agents/{setup,admin}`, `features/automations/{eventForm,presets,…}`, `locales/{de,en}`.
- [ ] Komponententests → Commit

### Task 6: Review mit Korrekturen, Dokumente (de/en), CLAUDE.md, RELEASE-NEXT, PR
