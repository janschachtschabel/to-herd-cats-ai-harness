# KI-Mitarbeiter über MCP beauftragen: Entwurf

Anlass: Jan, 25.12.2026: „kann man dann auch seine ki mitarbeiter beauftragen, tickets
nutzen, kalender abfragen usw. via mcp?“ Tickets und Kalender gehen über `/mcp` schon (M8,
M10); das Beauftragen fehlt. Zugesagt ist es hinter einem Schalter in der Verwaltung, der
standardmäßig aus ist, weil jeder Lauf KI-Budget kostet.

## Ziel

Wer einen eigenen KI-Client (Claude Code, Codex, …) mit einem persönlichen Zugangstoken
angeschlossen hat, sieht dort seine KI-Mitarbeiter, gibt ihnen Aufträge, übergibt ihnen
Tickets und holt das Ergebnis ab, ohne die App zu öffnen. Was in der App auf Freigabe
wartet, wird weiter nur dort freigegeben.

Nicht Ziel: Läufe über `/mcp` abbrechen, freigeben oder Rückfragen beantworten; Termine über
`/mcp` anlegen (ein beauftragter Agent kann sie vorschlagen); Beauftragen durch Agenten-Token
(Ketten von außen).

## Wege

1. **Die Direktnachricht mit dem Agenten benutzen (gewählt).** Der Auftrag ist eine Nachricht
   der Person in ihrer DM allein mit dem Agenten, gekennzeichnet mit dem Namen des Tokens; die
   vorhandene Warteschlange startet den Lauf. Alles bleibt in der App sichtbar, Budgets,
   Richtlinien, Freigaben und Protokoll gelten unverändert.
2. Nur Tickets. Kleiner, aber jede kurze Frage brauchte ein Ticket. Als zweites Werkzeug dabei.
3. Eine eigene Laufart ohne Unterhaltung. Sauber getrennt, aber eine zweite Fassung von
   Verlauf, Freigabe, persönlicher Markierung und Laufansicht.

## Entscheidungen

1. **Schalter** `mcp_setting.agents_enabled`, aus; `PUT /api/ai/mcp` nimmt ihn, weggelassen
   bleibt er; auditiert wie die anderen Felder. Aus: die Werkzeuge werden weder gelistet noch
   angenommen.
2. **Nur persönliche Schreib-Token.** Lese-Token und Agenten-Token bekommen keines der
   Werkzeuge. Ohne `ai.use` gibt es keine Agenten (wie überall).
3. **`list_agents`** (lesend): Agenten, die sie in der App ansprechen könnte, mit Kennung, Name
   und Vorstellung; höchstens 50.
4. **`ask_agent(agent_id, task)`** (schreibend): nur mit einem Token **ohne** Beschränkung auf
   Bereiche: der Lauf handelt mit allen Rechten der Person, ein beschränktes Token darf sich
   darüber nicht erweitern. Ist der Agent nicht einsetzbar oder läuft in der DM schon ein Lauf,
   wird **nichts** geschrieben und der Grund genannt.
5. **`assign_ticket`** (schreibend), Person oder Agent, mit den Regeln der App; die Antwort
   nennt den gestarteten Lauf. Auch für beschränkte Token: der Lauf schreibt nur im Bereich des
   Tickets.
6. **`get_agent_run(run_id)`** (lesend): nur Läufe, die dieses Token begonnen hat
   (`run.token_id`); alles andere antwortet wie eine unbekannte Kennung. Stand, bei Wartenden der
   Hinweis auf die App, am Ende die Antwort.
7. **Was die Antwort verlassen darf.** `/mcp` gibt nichts heraus, was es selbst nicht läse:
   die Antwort geht nur hinaus, wenn sie nicht persönlich markiert ist und alles, was der Lauf
   gelesen hat, auch über dieses Token lesbar ist: jeder Bereich im Lesebereich des Tokens (mit
   der KI-Richtlinie für den Datenort des Clients), kein Entwurf, nichts für KI Gesperrtes, nichts
   aus Drive. Sonst nur der Stand und „die Antwort steht in der App“. Das gilt auch für
   Antworten früherer Läufe, die im Verlauf der DM standen, und für das, worauf diese beruhen
   (nach der Prüfung: aus dem Journal, `mark.runs`, damit Löschen nichts freigibt). Geprüft wird
   geschlossen: Werkzeuge, deren Journal nicht alles nennt, was sie brachten (freie Zeiten,
   externe Server, Drive, E-Mail, frühere Läufe), halten die Antwort in der App
   (`run_answer.JUDGED`/`KEPT_IN`).
8. **Daten**: eine Migration, nur erweiternd: `mcp_setting.agents_enabled`, `run.token_id`
   (ohne Fremdschlüssel; Token werden widerrufen, nicht gelöscht).
9. Inhalte (Auftrag, Antwort) stehen in keinem Log, Audit, Ereignis oder Messwert.

Bekannte Grenze: schreibt sie in der App weiter, während der über MCP begonnene Lauf noch in
der Warteschlange steht, nimmt dieser Lauf beide Nachrichten auf.
