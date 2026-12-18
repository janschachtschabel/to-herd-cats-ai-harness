# Architekturdiagramme

[English](../../architecture/README.md) · **Deutsch**

Sieben Diagramme zeigen, wie to-herd-cats-ai aufgebaut ist. Jedes liegt dreimal vor:
als Quelle (`src/<name>.json`), als SVG und als PNG. Die Dokumente binden das SVG oder
das PNG ein; HTML-Fassungen werden nicht aufbewahrt.

| Diagramm | Art | Zeigt | Eingebunden in |
|---|---|---|---|
| [Überblick](../../architektur/ueberblick.svg) | Architektur | Browser, Reverse-Proxy, API, Worker, Collab, PostgreSQL, Dateien, Sicherungen; draußen Modellanbieter, MCP, Google, IMAP/SMTP, OIDC hinter dem Egress-Schutz | [README](../../../README.de.md), [Steckbrief](../../STECKBRIEF.md) |
| [Schichten](../../architektur/schichten.svg) | Architektur | Router → Service → Repository, Outbox → Worker-Handler → NOTIFY → SSE, `app/runtime/` als einziger Ort für Pydantic AI | [README](../../../README.de.md) |
| [Hostinger](../../architektur/hostinger.svg) | Architektur | Traefik, die Dienste der `docker-compose.yml` im Wurzelverzeichnis, ihre Volumes, die Einmal-Dienste `init` und `db-owner` | [Installation](../INSTALLATION.md), [Hostinger](../HOSTINGER.md) |
| [Cluster](../../architektur/cluster.svg) | Architektur | Das Helm-Chart: Deployments, Jobs, HPA, PDB, NetworkPolicies, Secrets | [Installation](../INSTALLATION.md) |
| [Agentenlauf](../../architektur/agentenlauf.svg) | Ablauf | Auslöser → Lauf → Schritt → Prüfungen → Werkzeug → Freigabe → Journal → Antwort | [Agenten](../AGENTEN.md) |
| [Integrationen](../../architektur/integrationen.svg) | Datenfluss | Drive, Mail, Kalender, MCP: was gespeichert wird und was beim Anbieter bleibt | [README](../../../README.de.md), [Agenten](../AGENTEN.md) |
| [Sicherung](../../architektur/sicherung.svg) | Zustände | Sichern, prüfen, einspielen, Wartung, Demo-Daten laden | [Sicherung](../SICHERUNG.md) |

Gezeichnet ist nur, was es gibt. Jeder Baustein nennt in seiner Quelle die Dateien und
Zeilen, aus denen er stammt (`sources`), geprüft gegen den Commit, den
`meta.repository.revision` nennt.

## Wie sie entstehen

Werkzeug: [Archify](https://github.com/tt-a1i/archify) (Apache-2.0), Version 3.3.5 am
Commit `694919b8b402137380e97b4f65f0f9ae244cf622`. Es ist kein Teil des Repositorys und
keine Abhängigkeit der App: Archify wird in ein eigenes, leeres Verzeichnis außerhalb des
Repositorys geklont und von dort aus aufgerufen. Gebraucht werden Node.js 22 und ein
Chromium (für die Browserprüfung und das PNG).

```bash
git clone https://github.com/tt-a1i/archify /tmp/archify-src
git -C /tmp/archify-src checkout 694919b8b402137380e97b4f65f0f9ae244cf622
A=/tmp/archify-src/archify
export ARCHIFY_CHROME=/pfad/zu/chromium   # als root zusätzlich ARCHIFY_CHROME_NO_SANDBOX=1
mkdir -p /tmp/archify-out && cd /tmp/archify-out

# 1. Prüfen und zeichnen (validate, deliver, check, browser-check; alle müssen bestehen)
node $A/bin/archify.mjs finalize architecture <repo>/docs/architektur/src/ueberblick.json \
  ueberblick.html --repo-root <repo> --quality showcase --json
# 2. Die helle Fassung als SVG (die Zieldatei darf noch nicht bestehen)
node $A/bin/export-svg.mjs ueberblick.html ueberblick.svg light
```

Die Art (`architecture`, `sequence`, `dataflow`, `lifecycle`) steht als `diagram_type`
in der Quelle. Ein zweiter Lauf auf dieselbe Ausgabe braucht `--out-dir <ordner>`.
`finalize` meldet für die deutsche Sprache `i18n/translation-coverage` als Warnung: die
Quellen übersetzen nur, was im Bild steht (Legende, Beschreibung, Knotenbeschriftungen
für Bildschirmleser); der Rest von Archifys Oberfläche gehört zur HTML-Fassung, die wir
nicht behalten.

Das PNG ist ein Bildschirmfoto des SVG in Chromium ohne Fenster, mit zweifacher Dichte,
höchstens 1.600 Pixel breit (Faktor `min(2, 1600 / Breite)`):

```bash
chromium --headless=new --hide-scrollbars --force-device-scale-factor=<faktor> \
  --window-size=<breite>,<höhe> --screenshot=ueberblick.png file:///tmp/archify-out/seite.html
```

`seite.html` zeigt nur `<img src="ueberblick.svg">` in seiner Größe auf weißem Grund ohne
Rand. Jedes PNG ist danach angesehen worden: kein Text überdeckt, nichts abgeschnitten.

## Was in den SVG steht

`backend/tests/test_architecture_diagrams.py` hält jedes SVG fest: wohlgeformt, Sprache
`de`, kein `<script>`, kein `<foreignObject>`, kein Ereignisattribut (`on…`), jedes
`href` und jedes `url(…)` nur auf `#…` oder `data:`, kein `@import`, keine Adresse nach
draußen. Ausgenommen sind die Namensräume und die Lizenzhinweise, die Archify mitliefert:
der Hinweis zu Archify selbst in `<metadata id="archify-software-notices">` und der zur
Schrift (OFL) in einem CSS-Kommentar. Sie nennen die Adressen ihrer Lizenzen als Text,
laden nichts und bleiben drin, weil die Lizenzen es verlangen. Der Test prüft auch, dass
jedes Diagramm mit Alternativtext in einem Dokument steht und dass diese Datei und die
`NOTICE` Archify mit seinem Commit nennen.
