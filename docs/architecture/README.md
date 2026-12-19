# Architecture diagrams

**English** · [Deutsch](../de/architektur/README.md)

Seven diagrams show how to-herd-cats-ai is built. Each exists three times: as a source
(`src/<name>.json`), as SVG and as PNG. The documents embed the SVG or the PNG; HTML
versions are not kept. The diagrams and their files live in
[`docs/architektur/`](../architektur/); their labels are in German.

| Diagram | Kind | Shows | Embedded in |
|---|---|---|---|
| [Overview](../architektur/ueberblick.svg) | Architecture | Browser, reverse proxy, API, worker, collab, PostgreSQL, files, backups; outside, model providers, MCP, Google, IMAP/SMTP, OIDC behind the egress guard | [README](../../README.md), [fact sheet](../STECKBRIEF.md) (German) |
| [Layers](../architektur/schichten.svg) | Architecture | Router → service → repository, outbox → worker handler → NOTIFY → SSE, `app/runtime/` as the only place for Pydantic AI | [README](../../README.md) |
| [Hostinger](../architektur/hostinger.svg) | Architecture | Traefik, the services of the `docker-compose.yml` in the root directory, their volumes, the one-off services `init` and `db-owner` | [Installation](../INSTALLATION.md), [Hostinger](../HOSTINGER.md) |
| [Cluster](../architektur/cluster.svg) | Architecture | The Helm chart: Deployments, Jobs, HPA, PDB, NetworkPolicies, Secrets | [Installation](../INSTALLATION.md) |
| [Agent run](../architektur/agentenlauf.svg) | Sequence | Trigger → run → step → checks → tool → release → journal → answer | [Agents](../AI-AGENTS.md) |
| [Integrations](../architektur/integrationen.svg) | Data flow | Drive, mail, calendar, MCP: what is stored and what stays with the provider | [README](../../README.md), [Agents](../AI-AGENTS.md) |
| [Backup](../architektur/sicherung.svg) | States | Back up, verify, restore, maintenance, load demo data | [Backup](../BACKUP.md) |

Only what exists is drawn. Each building block names, in its source, the files and lines
it comes from (`sources`), checked against the commit that `meta.repository.revision`
names.

## How they are made

Tool: [Archify](https://github.com/tt-a1i/archify) (Apache-2.0), version 3.3.5 at commit
`694919b8b402137380e97b4f65f0f9ae244cf622`. It is not part of the repository and not a
dependency of the app: Archify is cloned into a separate, empty directory outside the
repository and called from there. It needs Node.js 22 and a Chromium (for the browser
check and the PNG).

```bash
git clone https://github.com/tt-a1i/archify /tmp/archify-src
git -C /tmp/archify-src checkout 694919b8b402137380e97b4f65f0f9ae244cf622
A=/tmp/archify-src/archify
export ARCHIFY_CHROME=/path/to/chromium   # as root also ARCHIFY_CHROME_NO_SANDBOX=1
mkdir -p /tmp/archify-out && cd /tmp/archify-out

# 1. Check and draw (validate, deliver, check, browser-check; all must pass)
node $A/bin/archify.mjs finalize architecture <repo>/docs/architektur/src/ueberblick.json \
  ueberblick.html --repo-root <repo> --quality showcase --json
# 2. The light version as SVG (the target file must not exist yet)
node $A/bin/export-svg.mjs ueberblick.html ueberblick.svg light
```

The kind (`architecture`, `sequence`, `dataflow`, `lifecycle`) is given as
`diagram_type` in the source. A second run on the same output needs
`--out-dir <folder>`. For the German language, `finalize` reports
`i18n/translation-coverage` as a warning: the sources translate only what is in the
picture (legend, description, node labels for screen readers); the rest of Archify's
interface belongs to the HTML version, which we do not keep.

The PNG is a screenshot of the SVG in headless Chromium, at double density, at most
1,600 pixels wide (factor `min(2, 1600 / width)`):

```bash
chromium --headless=new --hide-scrollbars --force-device-scale-factor=<factor> \
  --window-size=<width>,<height> --screenshot=ueberblick.png file:///tmp/archify-out/seite.html
```

`seite.html` shows only `<img src="ueberblick.svg">` at its size on a white background
without a margin. Every PNG has been looked at afterwards: no text covered, nothing cut
off.

## What the SVGs contain

`backend/tests/test_architecture_diagrams.py` holds every SVG to this: well-formed,
language `de`, no `<script>`, no `<foreignObject>`, no event attribute (`on…`), every
`href` and every `url(…)` only to `#…` or `data:`, no `@import`, no address outside.
Exempt are the namespaces and the licence notices that Archify ships: the notice about
Archify itself in `<metadata id="archify-software-notices">` and the one about the font
(OFL) in a CSS comment. They name the addresses of their licences as text, load nothing
and stay in, because the licences require it. The test also checks that each diagram
appears with alternative text in a document and that this file and the `NOTICE` name
Archify with its commit.
