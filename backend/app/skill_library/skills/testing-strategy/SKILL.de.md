---
name: testing-strategy
description: 'Entwirft Teststrategien und Testpläne. Passt, wenn Hilfe bei Testansätzen, Testabdeckung oder Testarchitektur gebraucht wird. Typische Anfragen: „Wie sollten wir das testen?“, „Teststrategie für …“, „Schreib Tests für …“, „Erstelle einen Testplan“, „Welche Tests brauchen wir?“, „Wo fehlen uns Tests?“.'
license: Apache-2.0
metadata:
  source: https://github.com/anthropics/knowledge-work-plugins
  commit: f25a35d97b8f776bae5361a19172c4d23b7694d6
  path: engineering/skills/testing-strategy/SKILL.md
  language: de
---

# Teststrategie

Entwirf wirksame Teststrategien, die Abdeckung, Geschwindigkeit und Pflegeaufwand ausbalancieren.

## Testpyramide

```
        /    E2E    \         Wenige, langsam, hohe Aussagekraft
       /  Integration \       Einige, mittlere Geschwindigkeit
      /   Unit-Tests    \     Viele, schnell, eng gefasst
```

## Strategie nach Art der Komponente

- **API-Endpunkte**: Unit-Tests für die Geschäftslogik, Integrationstests für die HTTP-Schicht, Vertragstests für die aufrufenden Systeme
- **Datenpipelines**: Prüfung der Eingaben, Richtigkeit der Umwandlung, Tests auf Idempotenz
- **Frontend**: Komponententests, Interaktionstests, visuelle Regressionstests, Barrierefreiheit
- **Infrastruktur**: Smoke-Tests, Chaos Engineering, Lasttests

## Was abgedeckt werden soll

Konzentriere dich auf: geschäftskritische Abläufe, Fehlerbehandlung, Grenzfälle, Sicherheitsgrenzen, Datenintegrität.

Lass weg: triviale Getter und Setter, Code des Frameworks, einmalig genutzte Skripte.

## Ausgabe

Erstelle einen Testplan mit: was zu testen ist, der Testart für jeden Bereich, Zielen für die Abdeckung und beispielhaften Testfällen. Benenne Lücken in der bestehenden Abdeckung.

<!-- Source: https://github.com/anthropics/knowledge-work-plugins at commit f25a35d97b8f776bae5361a19172c4d23b7694d6, engineering/skills/testing-strategy/SKILL.md.
     Licensed under the Apache License 2.0 (backend/app/skill_library/LICENSE of to-herd-cats-ai);
     translated into German and modified for to-herd-cats-ai (see backend/app/skill_library/NOTICE). -->
