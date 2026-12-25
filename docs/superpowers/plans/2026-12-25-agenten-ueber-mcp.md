# KI-Mitarbeiter über MCP: Umsetzungsplan

> Umsetzung in dieser Sitzung (superpowers:executing-plans), Prüfung am Ende. Test zuerst.

**Ziel:** Über `/mcp` Agenten beauftragen, hinter `mcp_setting.agents_enabled` (aus).
**Entwurf:** `docs/superpowers/specs/2026-12-25-agenten-ueber-mcp-design.md` (Entscheidung = E).
**Aufbau:** eigene Werkzeuge in `mcp_tools/` nach dem Muster `pickup.py`; der Auftrag läuft
über `DmService.open` und `MessageService.post`.

## Vorgaben für alle Aufgaben

Dateien ≤ 300 Zeilen; Router → Service → Repository; Ungesehenes antwortet `NOT_FOUND`;
Inhalte nie in Log, Audit, Ereignis, Messwert; Texte de und en; Migration nur erweiternd.

## Worauf die Prüfung achtet

- Beschränktes Token versucht `ask_agent`: nicht angeboten, unbekanntes Werkzeug.
- Schalter wird zwischen Listen und Aufruf ausgeschaltet: der Aufruf wird abgewiesen.
- Zweiter Auftrag, während der erste läuft: keine Nachricht, kein zweiter Lauf.
- Seite wird nach dem Lauf Entwurf, gesperrt oder der Bereich für externe KI geschlossen: die
  Antwort bleibt in der App.
- `get_agent_run` mit einem anderen Token derselben Person oder einer fremden Kennung.

## Aufgaben

- [x] **1 Schalter und Datenmodell.** Migration auf `a4c6e8b0d2f7`; `McpSetting.agents_enabled`,
  `Run.token_id`; `McpSettingsOut.agents_enabled: bool`, `McpSettingsIn.agents_enabled: bool |
  None = None`; `TokenRepository.lookup` → `Found.agents_enabled`; `TokenActor(...,
  agents: bool = False)`, wahr nur für ein persönliches Schreib-Token bei eingeschaltetem
  Schalter, und `everywhere: bool = False` (`space_ids is None`). Tests `test_token_admin.py`,
  `test_mcp_agent_switch.py`.
- [x] **2 `list_agents`, `ask_agent`.** `MessageService.post(..., asks: bool = False)`: Nachricht
  mit `by`, die wie eine der Person datiert wird und den Agenten auslöst;
  `outbox.writing_token()`; `RunRepository` schreibt `token_id`. `mcp_tools/agents.py`.
  Tests `test_mcp_agent_tools.py`.
- [x] **3 `assign_ticket`.** `mcp_tools/assigning.py`. Tests in `test_mcp_agent_tickets.py`.
- [x] **4 `get_agent_run`.** `mcp_tools/agent_runs.py` (Text), `mcp_tools/run_answer.py`
  (E7: was hinausdarf). Tests `test_mcp_agent_runs.py`, `test_private_path_mcp_agents.py`.
- [x] **5 Oberfläche.** Zweiter Schalter in `McpSettingsForm.tsx` mit Hilfetext; `generate:api`;
  `McpAdmin.test.tsx`; e2e `mcp-tokens.spec.mjs`.
- [x] **6 Doku** `MCP.md`, `AI-AGENTS.md` (beide Sprachen), `RELEASE-NEXT.md`, `CLAUDE.md`.
- [x] **7 Prüfung** durch einen frischen Prüfer, Korrekturen, Pull Request.
