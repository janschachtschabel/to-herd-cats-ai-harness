# KI-Agenten arbeiten selbstständig: Entwurf

Jan, 30.12.2026: Die Agenten können nur lesen oder Dinge zur Abnahme vorbereiten. Es fehlt
das selbstständige Arbeiten, das Reagieren auf Auslöser (neue Wiki-Einträge, E-Mails, Chats
in Kanälen) und dass Personen das vordefinieren oder in die Anweisungen schreiben können.

## Warum es heute hakt

1. Neue Agenten stehen auf Stufe 2, persönliche Agenten kommen nie darüber hinaus.
2. Jeder Bereich nimmt von Agenten nur Vorschläge (`agent_write_policy = propose`), und auf
   der Agentenseite steht davon nichts.
3. In einem Lauf, den ein Ereignis geweckt hat oder der eine E-Mail von außen gelesen hat,
   wartet jede direkte Änderung auf eine Freigabe (`toolbox/policy.watched`).
4. Es gibt kein Werkzeug, das eine Seite anlegt; nur `propose_new_page`.
5. Auf Nachrichten in Kanälen hört keine Regel.
6. Auslöser richtet man nur im Formular ein; was in den Anweisungen steht, weckt niemanden.

## Entscheidungen

**S1 Schalter „Arbeitet selbstständig“** (`agent.autonomous`, aus). Ein: `watched` lässt
Werkzeuge im Haus so frei, wie Stufe und Einträge es sagen, auch im Lauf einer Ereignisregel
und nach dem Lesen einer E-Mail. Weiter gefragt wird: bei Werkzeugen fremder Server, bei
`send_mail` und `invite_external` (Mindeststufe `confirm`), bei jedem Eintrag „mit Freigabe“
und wo Inhalte aus persönlichen Zugängen den Ort verlassen (persönliche Markierung). Rechte,
KI-Sperren, Schreibregel des Bereichs, Leserkreis-Regel, Budgets und Kettentiefe gelten
unverändert. Externe Agenten: 422 `agent.external_invalid`. Die Seite warnt: Wer eine
Nachricht oder E-Mail schreibt, die der Agent liest, kann beeinflussen, was er tut.

**S2 Persönliche Agenten** stellt ihre Person selbst bis Stufe 4 und schaltet S1
(Stufe 4 braucht S10; fremde Werkzeuge fragen weiterhin jedes Mal). Sie
schreiben weiter nur im persönlichen Bereich dieser Person.

**S3 Schreibregel sichtbar.** Die Agentenseite zeigt je Bereich „schreibt selbst“ oder „macht
nur Vorschläge“; wer den Bereich verwaltet, stellt sie dort um. Keine Umstellung im Stillen,
keine Migration der Bereiche.

**S4 `create_page`** (Stufe 3, WRITE): legt eine Seite an und veröffentlicht sie in einem
Schritt, nur bei `direct`, sonst der Hinweis auf `propose_new_page`. Version und Audit tragen
Agent und Lauf. Unter einer gesperrten Seite erbt sie die Sperre.

**S5 Auslöser „Neue Nachricht in einem Kanal“** (`message.posted`). Quelle ist das
Outbox-Ereignis `message.created`; es zählen nur Nachrichten von Menschen in Kanälen, nie
eine, die den Agenten der Regel ohnehin erwähnt. Zwei Orte:
 - der Kanal selbst: hört auf diesen Kanal und antwortet im Faden der Nachricht (betreffen
   die gesammelten Nachrichten mehrere Fäden, im eigenen Faden wie andere Regeln);
 - die eigene Direktnachricht: hört auf die Kanäle eines Bereichs, wahlweise auf einen
   (`filter_conversation_id`).
 Antwortet der Agent genau `HEARTBEAT_OK`, wird nichts zugestellt; der Rahmen sagt es ihm.
 Solange er arbeitet, erscheint im Kanal keine Karte. Neues Lesewerkzeug `read_channel`
 (Stufe 1): ein Kanal oder ein Faden, den Person und Agent lesen dürfen.

**S6 Eine Regel hört nie auf Läufe, die sie selbst gestartet hat**, gleich an welchem
Objekt (bisher nur am selben). Sonst weckte sich ein selbst schreibender Agent bis zur
Kettentiefe 3. Andere Regeln hören weiter darauf.

**S7 Auslöser in Worten.** `list_automations` (Stufe 1) und `create_automation` (Stufe 2,
immer mit Freigabe), nur in der Direktnachricht allein mit dem Agenten, nie aus dem Lauf
einer Automation. Es entsteht eine gewöhnliche automatische Aufgabe der Person mit ihren
Rechten. Auf der Agentenseite schickt „Aus den Anweisungen einrichten“ dem Agenten den
Auftrag; er liest seine Anweisungen und schlägt jede Aufgabe als Freigabe vor.

**S8 Vorlagen** im Formular: neue Seiten zusammenfassen, Fragen im Kanal beantworten, neue
Tickets einordnen, eigenes Postfach durchsehen, Wochenbericht, Wiki pflegen.

**S9 Eigenes Postfach**: Es weckt weiter niemanden (J3). Dafür die Vorlage als regelmäßige
Kontrolle, und `search_mail` ohne Suchtext listet die neuesten E-Mails.

**S10 E-Mails ohne Nachfrage** (Jan, 30.12.2026: „ja, falls User das so freigegeben haben, soll
aber bei der Freigabe mit Warnung versehen sein“). `mailbox.agents_send`, ab Werk aus: Wem das
Postfach gehört (Team-Postfach: wer es moderiert), schaltet es dort ein, nach einer Warnung, die
bestätigt werden muss. Nur dann sendet ein selbstständiger Agent (S1) der Stufe 4 aus diesem
Postfach ohne Karte; ein eigenes Postfach muss dafür für Agenten geöffnet sein, und wird das
geschlossen, endet auch das Senden. Tagesgrenze, Grenze je Lauf und Protokoll bleiben. Fremde
Dienste und Einladungen nach außen fragen weiterhin jedes Mal.

## Nach den Prüfungen ergänzt

- **Schutz vor E-Mail-Schleifen (S10):** Eine automatische Antwort (`Auto-Submitted:
  auto-replied`, Unzustellbarkeit) wird Ticket wie bisher, weckt aber keine Regel. Ohne Karte
  geht nur ein Entwurf hinaus, den der Agent selbst für dieselbe Person schrieb und niemand
  änderte, und höchstens drei Mails von Agenten in 24 Stunden je Adresse; solche Mails tragen
  `Auto-Submitted`.
- **Persönliche Agenten (S2):** Über Stufe 2 heben und `autonomous` einschalten kann nur, wem
  der Agent gehört, auch kein Admin; zurücknehmen darf ein Admin beides. Er lockert auch keine
  Einstellung ihrer Werkzeuge und ändert Anweisungen und Skills eines solchen Agenten nicht.
- **Zeit im Lauf (S8):** Der Rahmen einer automatischen Aufgabe nennt die Zeit und den vorigen
  Durchgang; `list_tree` und `search_tickets` nehmen `changed_since`. Sonst könnte keine
  Vorlage „seit dem letzten Durchgang“ einhalten.
- **Vorlage „Fragen im Kanal“ (S8)** steht nur zur Wahl, wenn man eine Regel im Kanal anlegen darf.

## Verworfen

- Stufe 5 „selbstständig“ statt eines Schalters: vermischt, *was* er darf, mit *wann* gefragt
  wird; ein Agent der Stufe 2 soll nach einer E-Mail auch ein Ticket anlegen können.
- Anweisungen automatisch in Regeln übersetzen, ohne Freigabe: niemand sähe, was entsteht.
- Kanalnachrichten als Erwähnung behandeln: kein Verlauf, kein Budgetort, keine Pause.
