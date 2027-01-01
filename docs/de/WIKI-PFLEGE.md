# Ein Wiki, das KI pflegt

[English](../WIKI-CARE.md) · **Deutsch**

Gewöhnlich durchsucht eine KI die Unterlagen bei jeder Frage neu. Hier macht sie die Arbeit
einmal: Ein Agent liest deine Quellen, schreibt daraus verknüpfte Seiten und hält sie
aktuell. Die Idee stammt von
[Andrej Karpathy](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f).

![Der Dialog „Wiki von KI pflegen lassen“: der Agent schreibt selbst oder macht Vorschläge](../images/tour/de/63-wiki-care.webp)

## Für Personen

### Im eigenen Bereich

1. Öffne „Mein Bereich“ → „Aktionen für diesen Bereich“ (die drei Punkte) → „Von KI pflegen
   lassen …“.
2. Wähle, wie er arbeitet: **Er schreibt selbst** (Änderungen stehen sofort im Wiki, jede ist
   eine Version, die du zurücknehmen kannst) oder **er macht Vorschläge** (jede Seite wartet, bis
   du sie annimmst; eine angenommene neue Seite ist zuerst ein Entwurf, den du veröffentlichst).
3. „Einrichten“. Lege danach Dateien oder Notizen auf der Seite „Quellen“ ab.

Der Agent fängt etwa eine Viertelstunde nach dem Einrichten an, danach nach jeder
Änderung. Was er getan hat, schreibt er dir als Direktnachricht. Einmal in der Woche prüft er das
ganze Wiki auf Widersprüche, Veraltetes, Seiten ohne Verweis und Lücken.

### Viel auf einmal

- **Viele Dateien oder Seiten:** Er nimmt vier je Lauf auf und macht mit den übrigen von selbst
  weiter, jeweils eine Viertelstunde später. Vierzig dauern etwa zweieinhalb Stunden.
- **Ein Import** (Markdown, Obsidian, Open Knowledge Format): Er fängt etwa eine Viertelstunde
  danach an, einmal. Er nimmt die ersten Seiten oder Quellen auf und sagt dir, wie viele noch
  fehlen. Mit „Jetzt ausführen“ an der Aufgabe „Prüfe das Wiki …“ unter „Automatische Aufgaben“ geht es
  gleich weiter, sonst bei der nächsten wöchentlichen Prüfung.
- Dateien und geänderte Seiten, die er nicht aufnehmen kann, weil das KI-Budget des Tages
  aufgebraucht ist, warten auf den nächsten Tag, längstens eine Woche. Ein Import wartet dann auf
  „Jetzt ausführen“ oder die nächste wöchentliche Prüfung.

### Nebenbei abgelegte Dateien

Was du an den [KI-Chat](CHAT.md) anhängst oder bei den Dateien eines Bereichs ablegst, liegt auf der
Seite „Ablage“. Das nimmt der Agent nicht auf. Soll eine Datei ins Wiki, lege sie auf die
Seite „Quellen“.

Voraussetzung: KI ist für dich eingeschaltet, und die Organisation erlaubt eigene Agenten.

Er liest, was andere geschrieben haben, und kann sich davon in die Irre führen lassen: Was daraus
folgt, steht unter [Was er nicht tut](#was-er-nicht-tut), und der Dialog sagt es vor dem Einrichten.

### Für ein Team oder das ganze Unternehmen

Dasselbe Menü in einem gemeinsamen Bereich. Einrichten kann es, wer sowohl den Bereich als auch
die Agenten verwaltet. Für das ganze Unternehmen nimm einen offenen Bereich, den alle
lesen. Schreibt der Agent selbst, nimmt der Bereich von da an direkte Änderungen von den
Agenten an, die dort Mitglied sind; der Dialog sagt es vorher. Dasselbe gilt im
eigenen Bereich für deine anderen Agenten.

Der Agent arbeitet mit den Rechten der Person, die ihn einrichtet; sie muss deshalb Mitglied des
Bereichs sein. Wer ihn nur verwaltet, erfährt das und kommt von dort zu den Mitgliedern.

Alle, die den Bereich lesen, sehen über den Seiten „Eine KI pflegt dieses Wiki.“, auch ohne
eigene KI; wer die Pflege ändern darf, öffnet von dort den Dialog.

### Die vier Seiten

| Seite | Wofür |
| --- | --- |
| Regeln der Wiki-Pflege | Wie das Wiki aufgebaut ist. Er liest sie vor jeder Arbeit: Ändere sie, wenn etwas anders laufen soll. |
| Verzeichnis | Alle Seiten nach Themen, je Seite ein Satz. |
| Protokoll der Wiki-Pflege | Was aufgenommen, geändert oder geprüft wurde, und offene Fragen. |
| Quellen | Deine Dateien und Notizen. Diese Seite und was unter ihr liegt, ändert er nicht. |

Gibt es eine Seite mit einem dieser Titel schon, wird sie übernommen: Der Text bleibt, und der
Agent schreibt Verzeichnis und Protokoll fort. Eine für KI gesperrte musst du zuerst
entsperren oder umbenennen.

### Was er nicht tut

- Er ändert Seiten von Personen nicht selbst, was auch immer in seinen Anweisungen oder in einer
  Quelle steht. Das gilt für Seiten, die eine Person geschrieben oder importiert hat,
  von einem anderen Agenten oder dem KI-Chat schreiben ließ oder später verbessert hat (auch
  umbenannt), für die Quellen und für die Seite mit den Regeln: Dort macht er einen Vorschlag,
  selbst für einen Link. Unter den Quellen legt er auch keine Seite an. Selbst schreibt er nur
  Verzeichnis, Protokoll und seine eigenen Seiten, auch die des Agenten, den er ersetzt hat.
  Benennst du Verzeichnis oder Protokoll um, gilt die Seite als deine.
- Er kann keine Tickets, Nachrichten, Termine oder E-Mails anlegen: Offen sind ihm nur die
  Werkzeuge für Seiten.
- Solange er selbst schreibt, sieht er keine Entwürfe.
- Er liest keine Seiten und Dateien, die für KI gesperrt sind, und keinen Bereich, der seinem
  Modell verschlossen ist.
- Er ist angewiesen, nur zu schreiben, was in einer Quelle steht, mit einem Link dorthin. Irren
  kann er sich trotzdem: Prüfe Wichtiges an der Quelle.
- Er muss die Dateien lesen können: Text, Markdown, CSV und HTML immer; PDF- und Office-Dateien,
  wie es im [Dokument zum Wiki](WIKI.md) steht.

## Ändern, anhalten, beenden

Der Dialog nennt die Seiten „Quellen“ und „Regeln der Wiki-Pflege“ so, wie sie in diesem Bereich
heißen, und verlinkt sie. Was der Agent geändert hat, lässt sich in den Versionen der Seite
zurücknehmen.

Alles besteht aus Teilen, die du auch sonst findest, nichts ist versteckt:

- **Der Agent:** „Agenten öffnen“ im Dialog oder „Meine Agenten“ (bei gemeinsamen
  Bereichen: die Verwaltung). Dort stehen Anweisungen, Modell, Stufe und Werkzeuge; pausierst du
  ihn, ruht die Pflege. Solange er ruht, kann der Dialog einen neuen einrichten; die drei Aufgaben
  des alten enden dann, auch wenn du sie geändert hast.
- **Seine drei Aufgaben** (Seiten geändert, Dateien hochgeladen, die wöchentliche Prüfung) stehen
  unter „Automatische Aufgaben“ der Person, die alles eingerichtet hat. Dort änderst du die Zeiten oder
  pausierst eine einzelne. Die ersten beiden stehen auch im Bereich unter „KI“ →
  „Automatische Aufgaben“.
- Die Seiten bleiben, wenn die Pflege endet.

Höchstens ein Agent pflegt einen Bereich so. Ist die Person gegangen, die ihn
eingerichtet hat, oder ist er nicht mehr im Bereich, lässt der Dialog einen neuen zu.

## So funktioniert es

- Das Einrichten ist ein Schritt, `POST /api/spaces/{id}/care` mit `mode` `write` oder `propose`;
  lehnt ihn etwas ab (eine Grenze für Agenten oder Aufgaben), entsteht nichts.
- `write` gibt dem Agenten Stufe 3, lässt ihn selbstständig arbeiten und stellt die Regel
  des Bereichs für Agenten auf direkte Änderungen. `propose` gibt ihm Stufe 2 und lässt den
  Bereich, wie er ist.
- Im eigenen Bereich ist er ein persönlicher Agent, sonst einer der Organisation: Mitglied nur
  dieses Bereichs, ohne Zugang zu anderen offenen Bereichen.
- Er läuft mit den Rechten, dem KI-Budget und dem Modell der Person, die ihn eingerichtet hat. Das
  Modell muss Werkzeuge benutzen können.
- Er sammelt Änderungen 15 Minuten und nimmt sie zusammen auf, je Lauf höchstens vier Dateien
  oder Seiten; die übrigen warten auf den nächsten
  ([Ereignis-Regeln](AGENTEN.md)). Seiten, die er selbst geändert hat, wecken ihn nicht. Budgets, Sperren und das Laufprotokoll gelten wie für jeden
  [Agenten](AGENTEN.md).
- Seiten, Anweisungen und Aufgaben sind in der Sprache des Profils dieser Person.
- Ein so gepflegtes Wiki lässt sich im [Open Knowledge Format](OKF.md) an andere KI-Werkzeuge
  weitergeben.
