# Obsidian

[English](../OBSIDIAN.md) · **Deutsch**

Ein Bereich des Wikis und ein Vault von [Obsidian](https://obsidian.md) verstehen sich auf
drei Wegen: Ein ganzer Vault kommt per Import an, ein Bereich geht per Export als Vault
hinaus, und ein Ordner eines Vaults bleibt mit einem Bereich in beide Richtungen gleich,
über ein Plugin, das die App mitbringt.

![Der Dialog „Mit Obsidian verbinden“ mit dem Plugin und den Schritten](../images/tour/de/64-obsidian.webp)

## Für Personen

### Einen Vault hereinholen

1. Packen Sie den Ordner des Vaults auf Ihrem Rechner in ein ZIP.
2. Öffnen Sie in der App den Bereich und wählen Sie „Aktionen für diesen Bereich“ (die drei Punkte) → „Importieren …“.
   Importieren dürfen nur Verwalter des Bereichs. Wenn Sie unsicher sind, probieren Sie es
   zuerst in einem eigenen Bereich.
3. Die App erkennt selbst, dass das ZIP ein Vault ist. Am Ende sagt sie, wie viele Seiten
   und Dateien angekommen sind und was sie aus welchem Grund ausgelassen hat.

Was ankommt:

- **Notizen** werden Seiten, **Ordner** werden Seiten mit Unterseiten. Ein Ordner und eine
  Notiz mit demselben Namen (`Projekt/` und `Projekt.md`) werden eine Seite.
- **Bilder und Dateien** von überall im Vault hängen an der Notiz, die sie benutzt. Dateien,
  die keine Notiz benutzt, kommen an die Seite für lose Dateien („Ablage“).
- **Links** führen auf die richtige Seite, auch mit Alias (`[[Plan|unser Plan]]`) und auf
  eine Überschrift (`[[Plan#Kosten]]`). **Einbettungen** zeigen das Bild in seiner Größe
  (`![[skizze.png|300]]`).
- **Tags** aus den Eigenschaften und aus dem Text werden Tags der Seite. Wer im Bereich
  keine Tags anlegen darf, behält unbekannte in den Eigenschaften.
- **Eigenschaften** bleiben, wie sie geschrieben wurden.

Ein ZIP darf 100 MiB groß sein, entpackt 200 MiB, mit 2.000 Einträgen. Ein größerer Vault
kommt über das [Plugin](#einen-ordner-und-einen-bereich-gleich-halten), das Datei für Datei
sendet.

### Einen Bereich mitnehmen

„Aktionen für diesen Bereich“ (die drei Punkte) → „Für Obsidian exportieren (ZIP)“. Entpacken Sie es und öffnen Sie den
Ordner in Obsidian als Vault. Links, Einbettungen, Tags und Eigenschaften stehen so da, wie
Obsidian sie schreibt. Dasselbe ZIP lässt sich ohne Verlust wieder importieren; es merkt
sich auch die Reihenfolge der Seiten, zu welcher Seite jede Datei gehört und welche Dateien
für KI gesperrt sind. Sie bekommen, was Sie lesen dürfen: Leser bekommen keine Entwürfe.

### Einen Ordner und einen Bereich gleich halten

Die Verwaltung schaltet das einmal ein ([unten](#für-die-verwaltung)). Gäste können es nicht
benutzen.

1. Öffnen Sie in der App den Bereich: „Aktionen für diesen Bereich“ (die drei Punkte) → „Mit Obsidian verbinden …“.
2. Laden Sie das Plugin herunter und entpacken Sie das ZIP in den Ordner
   `.obsidian/plugins` Ihres Vaults. Ordner, die mit einem Punkt beginnen, sind auf vielen
   Rechnern versteckt; Obsidian öffnet die richtige Stelle unter Einstellungen →
   Community-Plugins mit dem Ordner-Symbol neben „Installierte Plugins“. Auf ein Handy
   bringt es der Abgleich, den der Vault selbst benutzt.
3. Schalten Sie in Obsidian unter Einstellungen → Community-Plugins „To Herd Cats Sync“ ein.
4. Legen Sie in der App einen **Schlüssel** an, für jedes Gerät oder jeden Vault einen
   eigenen. Er wird nur dieses eine Mal gezeigt.
5. Tragen Sie in den Einstellungen des Plugins die Adresse der App, den Schlüssel und einen
   Ordner ein. Ohne Ordner legt es einen mit dem Namen des Bereichs an.

Ab dann arbeitet das Plugin, solange Obsidian geöffnet ist: wenige Sekunden nachdem Sie
geschrieben haben, und einmal in der Minute für das, was andere in der App geändert haben.
Der Befehl „Jetzt abgleichen“ tut es sofort.

Nur dieser eine Ordner wird gesendet. **Alles darin kann lesen, wer den Bereich liest.**
Das gilt auch für ein Bild, das bisher nur ein Entwurf zeigt. Notizen an anderen Stellen des
Vaults verlassen Ihr Gerät nie, versteckte Ordner wie `.obsidian` auch nicht.

Was geschieht, wenn …

- **… beide Seiten dieselbe Notiz geändert haben:** Nichts geht verloren. Der Text der App
  bleibt an seinem Platz, Ihrer liegt daneben als „Name (Konflikt 2026-12-25 1430)“. Diese
  Kopie bleibt auf Ihrem Gerät, bis Sie sie geklärt und gelöscht haben.
- **… beide die Notiz schon vorher hatten:** Unterscheiden sich die Texte nur darin, wie
  die Eigenschaften geschrieben sind (`tags: [a]` oder eine Liste), geschieht nichts.
  Sonst ist es, als hätten beide sie geändert.
- **… in der App schon etwas anderes so heißt**, vielleicht etwas, das Sie nicht sehen
  dürfen: Das Plugin sagt es und versucht es wieder, sobald sich in der App etwas ändert.
- **… dieses Gerät eine Datei nicht anlegen, umbenennen oder löschen kann** (etwa weil die
  Platte voll ist): Das Plugin nennt sie, macht mit den anderen weiter und versucht es beim
  nächsten Lauf wieder.
- **… in der App eine Sicherung eingespielt wurde:** Das Plugin bemerkt es und vergleicht
  alles neu. Gelöscht wird nichts; Notizen von nach der Sicherung kommen wieder in die App.
- **… Sie eine Notiz löschen:** Sie kommt in den Papierkorb der App. Eine in der App
  gelöschte Seite kommt in den Papierkorb, den Sie in Obsidian gewählt haben. **Bilder und
  andere Dateien haben in der App keinen Papierkorb:** Gelöscht ist dort gelöscht. Wandert
  eine Seite in den Papierkorb, deren Bild noch eine andere veröffentlichte Seite zeigt,
  gehört das Bild ab dann zu der anderen. Zeigt es nur noch ein Entwurf, bleibt es bei der
  Seite im Papierkorb und ist wieder da, wenn sie wiederhergestellt wird.
- **… Sie eine Notiz löschen und einer anderen ihren Namen geben:** Die gelöschte kommt in
  den Papierkorb der App, die andere Seite bekommt den neuen Namen.
- **… sehr viele Dateien auf einmal fehlen** (mehr als zehn und mehr als die Hälfte): Das
  Plugin hält an und fragt, bevor es etwas löscht. Eine abgerissene Verbindung löscht nie
  etwas.
- **… Sie den Bereich nur lesen dürfen:** Sie bekommen alles, und was Sie ändern, bleibt in
  Ihrem Vault. Löschen verlangt die Rolle, die Seiten in den Papierkorb legen darf
  (Moderator); sonst sagt das Plugin, dass die App es abgelehnt hat.
- **… Sie eine Notiz umbenennen oder verschieben:** Die Seite behält ihren Verlauf, ihre
  Diskussion und ihre Adresse. Obsidian schreibt die `[[Links]]` in Ihrem Vault um. Benennen
  Sie eine Seite in der App um, bleibt `[[Titel]]` in anderen Seiten, wie es dasteht, wie
  überall im Wiki.
- **… jemand gerade live auf der Seite schreibt:** Was Sie aus Obsidian senden, wird eine
  neue Version, und der offene Editor sagt, dass sich die Seite geändert hat.

Ihre Verbindungen stehen im selben Dialog, dort beenden Sie jede einzeln. Die Notizen
bleiben auf beiden Seiten.

### Was eine Seite zeigt

| In Obsidian geschrieben | Auf der Seite |
|---|---|
| `> [!tip] Titel` | ein farbiger Kasten; `[!tip]-` lässt sich aufklappen |
| `==wichtig==` | hervorgehoben |
| `![[bild.png\|300]]` | das Bild, 300 Pixel breit |
| `![[Andere Notiz]]` | ein Link auf die Notiz, nicht ihr Text |
| `%%Kommentar%%`, `^block-id` | beim Lesen nicht zu sehen |
| Eigenschaften | eine Liste über dem Text; ändern unter „Weitere Aktionen“ → „Eigenschaften …“ |
| `$x^2$` | bleibt, wie es dasteht: Formeln der App sind `` $`x^2`$ `` ([Wiki](WIKI.md#zwei-editoren)) |
| Dataview, Templater, Canvas | bleibt als Text oder Datei erhalten, wird nicht ausgeführt |

Der visuelle Editor behält all das, wenn Sie eine Seite bearbeiten.

## Für die Verwaltung

**Verwaltung → Integrationen → „Obsidian“** (Inhaber und Administratoren). Der Schalter ist
zuerst aus, auch nach einem Update. Import und Export gehen ohne ihn.

Ausschalten **beendet jeden Schlüssel für immer**; wer weitermachen will, legt nach dem
Einschalten einen neuen an. Wird jemand Gast oder deaktiviert, enden die Schlüssel ebenso.
Wer einen Bereich verlässt, behält die Notizen, die schon auf dem Gerät liegen, und bekommt
nichts Neues. Das Protokoll nennt jede angelegte und beendete Verbindung, nie den Schlüssel.

Das Plugin spricht über https mit der Adresse der App. Ein Reverse Proxy braucht keine
eigene Regel, solange er Anfragen in der Größe der Anhänge durchlässt.

## Wie es arbeitet

- **Der Schlüssel** `herd_obs_…` öffnet einen Bereich mit den Rechten, die seine Person dort
  in diesem Moment hat, und nur die Routen unter `/api/obsidian/vault`. Gespeichert ist nur
  sein SHA-256. Im Vault liegt er im lokalen Speicher des Geräts, nie in einer Datei, die ein
  Abgleich forttragen könnte. Höchstens 10 je Person; 600 Aufrufe je Minute mit jedem Schlüssel,
  anstelle der Schreibgrenze für Personen ([Sicherheit](SICHERHEIT.md)). Mit zweitem Faktor
  verlangt das Anlegen einen Code.
- **Namen:** Eine Seite ist `<Titel>.md`, ihre Unterseiten liegen in `<Titel>/`. Zeichen, die
  Dateisysteme oder Obsidian-Links nicht erlauben, werden ein Leerzeichen, und der wahre
  Titel steht dann als `title` in den Eigenschaften. Geschwister gleichen Namens bekommen
  „ 2“, „ 3“ (Groß- und Kleinschreibung zählt nicht).
- **Dateinamen, die Windows oder Android ablehnen** (`Was ist das?.png` von einem Mac), gibt
  die App überall ohne diese Zeichen aus: `Was ist das.png`. Links mit dem alten Namen
  finden die Datei weiterhin.
- **Eine leere Seite mit Unterseiten** ist im Vault nur ein Ordner. In der App hochgeladene
  Dateien liegen in `_attachments/`.
- **Eigenschaften, die die App selbst führt:** `tags`, `title` (wenn der Dateiname ihn nicht
  fassen konnte), `status: draft` und `no_ai`. Sie stehen zuerst; alle anderen behalten jedes
  Zeichen, höchstens 20.000. Eine Notiz mit `status: draft` wird ein Entwurf.
- **Die KI-Sperre:** Import und Abgleich sperren, sie entsperren nie. Kommt eine Datei zu
  einer anderen Seite, bleibt sie gesperrt, wenn sie es selbst oder durch ihre alte Seite war.
- **Versionen:** Jeder Schreibzugriff nennt die Version, die er gelesen hat, sonst wird er
  abgelehnt. Was in einem Zug (10 Minuten) gespeichert wird, ist eine Version der Seite.
- **Dateien:** was die App als [Anhang](WIKI.md#versionen-papierkorb-tags-anhänge-suche)
  annimmt, bis 25 MiB je Datei. Andere bleiben im Vault, und das Plugin nennt sie.
- **Ein Unterschied, der bleibt:** Ein Bild, das lange nach seiner Notiz ankommt, erscheint,
  wenn die Notiz wieder gespeichert wird.
- **Umbenannt und geändert, während Obsidian das nicht sah** (etwa im Dateimanager, solange
  Obsidian geschlossen war): Dann hält die App die Datei für eine neue und die alte für
  gelöscht. War ein Bild für KI gesperrt, sperren Sie es danach neu. Notizen tragen ihre
  Sperre im Text (`no_ai: true`) und behalten sie.
- **Nicht dabei:** Obsidians eigene Einstellungen und Plugins und ein Eintrag in Obsidians
  Verzeichnis der Community-Plugins. Das Plugin hat dieselbe Lizenz wie die App; sein
  Quelltext liegt in `frontend/obsidian`.
