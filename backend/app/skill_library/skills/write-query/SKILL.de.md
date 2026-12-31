---
name: write-query
description: 'Schreibt optimiertes SQL für den jeweiligen Dialekt nach bewährten Regeln. Passt, wenn eine in Alltagssprache beschriebene Auswertung in SQL übersetzt werden soll, wenn eine Abfrage mit mehreren CTEs, Joins und Aggregationen gebraucht wird, wenn eine Abfrage auf einer großen partitionierten Tabelle schneller werden muss oder wenn die genaue Syntax für Snowflake, BigQuery, Postgres usw. gefragt ist. Typische Anfragen: „Schreib mir eine SQL-Abfrage für …“, „Wie viele … gab es pro Monat?“, „Mach diese Abfrage schneller“, „Wie geht das in BigQuery?“.'
license: Apache-2.0
metadata:
  source: https://github.com/anthropics/knowledge-work-plugins
  commit: f25a35d97b8f776bae5361a19172c4d23b7694d6
  path: data/skills/write-query/SKILL.md
  language: de
---

# Optimiertes SQL schreiben

Schreibe aus einer Beschreibung in Alltagssprache eine SQL-Abfrage, die für den jeweiligen SQL-Dialekt optimiert ist und bewährten Regeln folgt.

## Ablauf

### 1. Die Anfrage verstehen

Lies aus der Beschreibung der Person heraus:

- **Ausgabespalten**: Welche Felder soll das Ergebnis enthalten?
- **Filter**: Welche Bedingungen grenzen die Daten ein (Zeiträume, Segmente, Status)?
- **Aggregationen**: Gibt es GROUP BY, Zählungen, Summen, Durchschnitte?
- **Joins**: Müssen mehrere Tabellen verbunden werden?
- **Sortierung**: Wie soll das Ergebnis sortiert sein?
- **Begrenzung**: Werden nur die obersten N oder eine Stichprobe gebraucht?

### 2. SQL-Dialekt bestimmen

Ist der SQL-Dialekt noch nicht bekannt, frage, welcher verwendet wird:

- **PostgreSQL** (auch Aurora, RDS, Supabase, Neon)
- **Snowflake**
- **BigQuery** (Google Cloud)
- **Redshift** (Amazon)
- **Databricks SQL**
- **MySQL** (auch Aurora MySQL, PlanetScale)
- **SQL Server** (Microsoft)
- **DuckDB**
- **SQLite**
- **Anderer** (frage nach Einzelheiten)

Merke dir den Dialekt für weitere Abfragen in derselben Sitzung.

### 3. Schema erkunden (wenn ein Data Warehouse angebunden ist)

Wenn ein Data Warehouse angebunden ist:

1. Suche anhand der Beschreibung nach passenden Tabellen
2. Sieh dir Spaltennamen, Datentypen und Beziehungen an
3. Prüfe, ob Partitionierung oder Clustering-Schlüssel die Geschwindigkeit beeinflussen
4. Suche nach fertigen Views oder materialisierten Views, die die Abfrage vereinfachen könnten

### 4. Die Abfrage schreiben

Halte dich an diese Regeln:

**Aufbau:**
- Verwende CTEs (WITH-Klauseln), damit Abfragen mit mehreren logischen Schritten lesbar bleiben
- Ein CTE je logischem Schritt oder je Datenquelle
- Gib CTEs sprechende Namen (z. B. `daily_signups`, `active_users`, `revenue_by_product`)

**Geschwindigkeit:**
- Verwende in produktiven Abfragen nie `SELECT *`, sondern nenne nur die benötigten Spalten
- Filtere früh (WHERE-Klauseln so nah wie möglich an den Basistabellen)
- Nutze Filter auf Partitionen, wo es sie gibt (vor allem Datumspartitionen)
- Ziehe bei Unterabfragen mit großen Ergebnismengen `EXISTS` dem `IN` vor
- Verwende den passenden JOIN-Typ (kein LEFT JOIN, wo INNER JOIN richtig ist)
- Vermeide korrelierte Unterabfragen, wenn ein JOIN oder eine Fensterfunktion genügt
- Achte auf Joins, die die Zeilenzahl vervielfachen (n:m)

**Lesbarkeit:**
- Erkläre in Kommentaren das „Warum“, wo die Logik nicht offensichtlich ist
- Rücke einheitlich ein und formatiere einheitlich
- Gib Tabellen aussagekräftige kurze Aliasnamen (nicht nur `a`, `b`, `c`)
- Schreibe jede Hauptklausel in eine eigene Zeile

**Optimierung für den Dialekt:**
- Verwende Syntax und Funktionen des jeweiligen Dialekts (Einzelheiten im Skill `sql-queries`)
- Nutze die zum Dialekt passenden Datums-, Text- und Fensterfunktionen
- Weise auf Besonderheiten des Dialekts hin, die die Geschwindigkeit betreffen (z. B. Clustering in Snowflake, Partitionierung in BigQuery)

### 5. Die Abfrage vorstellen

Liefere:

1. **Die vollständige Abfrage** in einem SQL-Codeblock mit Syntaxhervorhebung
2. **Eine kurze Erklärung**, was jeder CTE oder Abschnitt tut
3. **Hinweise zur Geschwindigkeit**, soweit wichtig (erwartete Kosten, Nutzung von Partitionen, mögliche Engpässe)
4. **Vorschläge für Anpassungen**: wie sich die Abfrage für übliche Varianten ändern lässt (anderer Zeitraum, andere Granularität, weitere Filter)

### 6. Ausführung anbieten

Ist ein Data Warehouse angebunden, biete an, die Abfrage auszuführen und das Ergebnis auszuwerten. Möchte die Person sie selbst ausführen, kann sie die Abfrage direkt kopieren.

## Beispiele

**Einfache Aggregation:**
```
Anzahl der Bestellungen je Status in den letzten 30 Tagen
```

**Komplexe Analyse:**
```
Kohortenanalyse zur Bindung: Gruppiere Personen nach dem Monat ihrer Registrierung und zeige, wie viel Prozent 1, 3, 6 und 12 Monate nach der Registrierung noch aktiv sind (mindestens ein Ereignis)
```

**Geschwindigkeit entscheidend:**
```
Wir haben eine nach Datum partitionierte Ereignistabelle mit 500 Mio. Zeilen. Finde die 100 Personen mit den meisten Ereignissen in den letzten 7 Tagen und dazu ihren jüngsten Ereignistyp.
```

## Tipps

- Nenne den SQL-Dialekt gleich zu Beginn, dann stimmt die Syntax sofort
- Wenn du die Tabellennamen kennst, gib sie an. Sonst hilft dir der Agent, sie zu finden
- Sag dazu, ob die Abfrage idempotent sein muss (gefahrlos wiederholbar) oder nur einmal läuft
- Sag bei wiederkehrenden Abfragen dazu, ob der Zeitraum als Parameter übergeben werden soll

<!-- Source: https://github.com/anthropics/knowledge-work-plugins at commit f25a35d97b8f776bae5361a19172c4d23b7694d6, data/skills/write-query/SKILL.md.
     Licensed under the Apache License 2.0 (backend/app/skill_library/LICENSE of to-herd-cats-ai);
     translated into German and modified for to-herd-cats-ai (see backend/app/skill_library/NOTICE). -->
