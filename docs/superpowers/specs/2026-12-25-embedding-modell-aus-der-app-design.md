# Das Embedding-Modell aus der App installieren, als int8

Auftrag (Jan, 25.12.2026): prüfen, ob sich das Modell der Suche nach Bedeutung selbst
installiert „oder was der user dafür tun kann von der app aus“; eine verkleinerte
ONNX-Fassung statt fp32; „die 1,2 gb wären schon deutlich besser als 3 bis 4 gb“;
Entscheidung „arctic m 2.0 in int8“.

## Ausgangslage

Die App lud nie etwas selbst: Ein Kommando füllte ein Verzeichnis, eine Einstellung nannte
es, ein Neustart folgte. Der Stack in der Wurzel (`docker-compose.yml`) kannte beides
nicht; dort gab es die Suche nach Bedeutung gar nicht.

## Ziele

- Verwaltung → KI → Semantischer Index: ein Knopf installiert das Modell; vorher steht
  da, was geladen wird, woher und wie viel Speicher und Platte es braucht. Geladen wird
  nur nach dem Knopfdruck. Fortschritt, Abbrechen, Entfernen, Fehler in Worten.
- Keine neue Einstellung, kein neues Volume, kein Neustart; bestehende Installationen
  bekommen es mit dem Update von selbst.
- Das Modell läuft als int8 mit deutlich weniger Speicher. Vektoren zweier Fassungen
  stehen nie im selben Index.

Nicht dabei: ein anderes Modell, eine Auswahl von Modellen, der Knopf in Installationen
mit mehreren Prozessen.

## Ansätze

1. **Knopf in der App, Ablage im Datenverzeichnis (gewählt).** Ein Prozess (Rolle `all`)
   lädt in `HERD_DATA_DIR/embedding-model`; das Volume gibt es überall schon.
2. Beim Deploy von selbst laden (Init-Dienst). Verworfen: lädt ungefragt, braucht Netz
   beim ersten Start und Speicher, den nicht jeder Server hat.
3. Das Modell ins Abbild. Verworfen: Jedes Update lüde es mit, auch für alle, die es
   nicht nutzen.

Mit getrennten Prozessen (Knoten, Chart) erreichte der Knopf nur einen davon; dort bleibt
der Weg über `HERD_MODEL_DIR`, und die Seite sagt das.

## Regeln

- Dieselben Prüfungen wie das Kommando: feste Revision, Prüfsumme des Commits und die
  hinterlegte, Manifest zuletzt. Abbruch, Fehler und ein abgestürzter Prozess
  hinterlassen nichts, was als Modell gilt.
- Vorher geprüft: Platte, freier Arbeitsspeicher (Host und cgroup), Laufzeit im Abbild.
  Auch beim Laden: Reicht der Speicher nicht, sucht die App weiter nur nach Wörtern, statt
  vom System beendet zu werden.
- Nur wer `ai.manage` hat; sonst 404. Protokolliert als `embedding_model.install_started`,
  `.install_cancelled`, `.removed`.
- `model.NAME` trägt die Fassung (`…@<revision>/int8`), und eine Generation des Index
  gehört zu genau einem Namen. Eine mit einem Namen aus `model.EARLIER` (fp32) ersetzt der
  Worker von selbst durch eine neue; bis sie fertig ist, sucht die App nach Wörtern.
