# To Herd Cats: nächste Freigabe (noch nicht veröffentlicht)

Diese Notiz sammelt, Aufgabe für Aufgabe, was nach [`RELEASE-1.3.0.md`](RELEASE-1.3.0.md)
(Alembic-Revision `a4c6e8b0d2f7`, `backend/alembic/RELEASED`) dazukommt, bis zum nächsten
Tag; dann wird daraus die Notiz der nächsten Freigabe.

Jede Revision nach `a4c6e8b0d2f7` ist nur erweiternd (`scripts/check_migrations.py`); ein
Zurückbau braucht `contract_of` einer freigegebenen Revision
([`BETRIEB.md`](de/BETRIEB.md#freigaben-und-updates)).

## KI-Mitarbeiter über MCP beauftragen

Aus dem eigenen KI-Client (Claude Code, Codex, …) lassen sich jetzt die KI-Mitarbeiter
des Systems beauftragen: Agenten auflisten und fragen, ihnen Tickets zuweisen, den Stand
und die Antwort abholen (`list_agents`, `ask_agent`, `assign_ticket`, `get_agent_run`).
Ein eigener Schalter unter Verwaltung → KI → MCP-Zugang erlaubt es; er ist **ab Werk
aus**, denn jeder Auftrag verbraucht KI-Budget. Nur persönliche Token mit „Lesen und
schreiben“ sehen die Werkzeuge; eine Antwort, die auf etwas beruht, das das Token nicht
lesen dürfte, bleibt in der App. Beschreibung:
[`MCP.md`](de/MCP.md#ki-mitarbeiter-beauftragen). Migration `c8d2f6a1e4b9`
(`mcp_setting.agents_enabled`, `run.token_id`), nur erweiternd.
