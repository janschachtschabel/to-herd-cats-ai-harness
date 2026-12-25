# Teams: Gruppe und Bereich in einem Schritt, Bereiche nach Teams geordnet

Auftrag (Jan, 25.12.2026): „kann man teams anlegen in der app? z.b. ein it team und ein
marketing team […] das könnte helfen wissensbereiche oder andere dinge noch besser zu
gliedern“, danach „ja soll sie“. Selbstständig umzusetzen (stehende Vorgabe); dieser
Entwurf gilt damit als freigegeben, die eigenen Festlegungen sind unten als solche genannt.

## Ziel

Wer verwaltet, legt „IT“ oder „Marketing“ in **einem** Dialog an: Name, Personen, Bereich.
Danach ordnen Seitenleiste und Bereichsseite die Bereiche nach Teams, und die Team-Seite
zeigt, wer zu welchem Team gehört. Niemand muss wissen, dass dahinter eine Gruppe steht.

Nicht Ziel: ein zweites Rechtemodell, Unterteams, Teamleitungen, die Personen aufnehmen,
ohne Administratoren zu sein.

## Wege

1. **Ein Team ist eine Gruppe mit einem Kennzeichen, ein Bereich nennt sein Team**
   (gewählt). Rechte kommen weiter nur aus der Mitgliedschaft der Gruppe im Bereich.
2. Eine eigene Tabelle `team` neben den Gruppen: doppelte Mitgliederlisten, und `can()`,
   Verzeichnis, KI-Zuordnung und Live-Nachrichten müssten eine dritte Art Mitglied kennen.
3. Nur ein Assistent, der Gruppe und Bereich anlegt: keine Gliederung, denn nirgends stünde,
   welcher Bereich zu welchem Team gehört.

## Regeln

- `user_group.is_team` (Vorgabe `false`), `space.team_id` → `user_group`
  (`ON DELETE SET NULL`), nie an einem persönlichen Bereich.
- **Ein Bereich gehört nur zu einem Team, das dort Mitglied ist.** Wer ein Team zuordnet,
  macht es als „Autor“ zum Mitglied, falls es noch keines ist; eine vorhandene Rolle bleibt.
  Wird das Team aus den Mitgliedern entfernt, endet die Zuordnung. Wird die Zuordnung
  gelöst, bleibt die Mitgliedschaft.
- Die Art des Bereichs ändert sich nicht: Auch ein offener Bereich kann zu einem Team gehören.
- `POST /api/teams` (`group.manage`) legt alles in einer Transaktion an: Gruppe, Personen
  (≤ 100), dazu einen neuen Team-Bereich gleichen Namens, einen vorhandenen Bereich
  (`space.manage` dort) oder keinen. Wer anlegt, verwaltet den neuen Bereich.
- `GET /api/teams` (`directory.read`): Teams nach Namen, für die Auswahlen.
- Zuordnen darf, wer den Bereich verwaltet (dasselbe Recht wie „Gruppe als Mitglied“).
- **Bestehendes ändert sich nicht:** Gruppen bleiben Gruppen, Bereiche haben kein Team.
  „Als Team führen“ macht aus einer Gruppe ein Team und zurück; zurück löst die Zuordnung
  ihrer Bereiche, Mitglieder und Rechte bleiben.
- `/api/people` nennt je Person ihre Teams und filtert mit `team_id`. Einfache Gruppen
  erscheinen dort nie, denn wer in einer ist, kann vertraulich sein (z. B. „Betriebsrat“; den Namen
  jeder Gruppe nennt das Verzeichnis schon bisher).
- Sperren, immer in dieser Reihenfolge: Gruppen der Organisation → Bereichszeile →
  Mitgliedschaft.

## Oberfläche

- Verwaltung → „Teams und Gruppen“: „Team anlegen“ vorn, „Gruppe anlegen“ daneben; Teams
  tragen ein Kennzeichen. Die Seite eines Teams zeigt seine Bereiche.
- Seitenleiste: „Mein Bereich“, dann je Team eine Zwischenüberschrift mit seinen Bereichen,
  dann „Ohne Team“. Ohne Teams sieht sie aus wie bisher. Die Bereichsseite ebenso.
- „Bereich anlegen“ und die Einstellungen eines Bereichs bieten die Auswahl „Team“.
- Team-Seite: Auswahl „Alle Teams“, Teams auf Karte und Profil.
