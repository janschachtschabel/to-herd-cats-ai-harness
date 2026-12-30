---
name: sql-queries
description: 'Schreibt korrektes und schnelles SQL für alle gängigen Data-Warehouse-Dialekte (Snowflake, BigQuery, Databricks, PostgreSQL usw.). Verwenden, wenn Abfragen zu schreiben, langsame Abfragen zu beschleunigen oder Abfragen in einen anderen Dialekt zu übertragen sind oder wenn komplexe Auswertungen mit CTEs, Fensterfunktionen oder Aggregationen entstehen sollen. Typische Anfragen: „Schreib mir eine SQL-Abfrage“, „Warum ist diese Abfrage so langsam?“, „Wie geht das in BigQuery?“'
license: Apache-2.0
metadata:
  source: https://github.com/anthropics/knowledge-work-plugins
  commit: f25a35d97b8f776bae5361a19172c4d23b7694d6
  path: data/skills/sql-queries/SKILL.md
  language: de
---

# SQL-Abfragen

Schreibe korrektes, schnelles und gut lesbares SQL für alle gängigen Data-Warehouse-Dialekte.

## Nachschlagewerk nach Dialekt

### PostgreSQL (auch Aurora, RDS, Supabase, Neon)

**Datum und Uhrzeit:**
```sql
-- Aktuelles Datum, aktuelle Uhrzeit
CURRENT_DATE, CURRENT_TIMESTAMP, NOW()

-- Rechnen mit Datumswerten
date_column + INTERVAL '7 days'
date_column - INTERVAL '1 month'

-- Auf einen Zeitraum abschneiden
DATE_TRUNC('month', created_at)

-- Bestandteile auslesen
EXTRACT(YEAR FROM created_at)
EXTRACT(DOW FROM created_at)  -- 0=Sonntag

-- Formatieren
TO_CHAR(created_at, 'YYYY-MM-DD')
```

**Zeichenkettenfunktionen:**
```sql
-- Verketten
first_name || ' ' || last_name
CONCAT(first_name, ' ', last_name)

-- Mustersuche
column ILIKE '%pattern%'  -- ohne Unterscheidung von Groß- und Kleinschreibung
column ~ '^regex_pattern$'  -- regulärer Ausdruck

-- Zeichenketten bearbeiten
LEFT(str, n), RIGHT(str, n)
SPLIT_PART(str, delimiter, position)
REGEXP_REPLACE(str, pattern, replacement)
```

**Arrays und JSON:**
```sql
-- Zugriff auf JSON
data->>'key'  -- Text
data->'nested'->'key'  -- JSON
data#>>'{path,to,key}'  -- verschachtelter Text

-- Array-Operationen
ARRAY_AGG(column)
ANY(array_column)
array_column @> ARRAY['value']
```

**Tipps zur Leistung:**
- Untersuche Abfragen mit `EXPLAIN ANALYZE`
- Lege Indizes auf Spalten an, nach denen häufig gefiltert oder über die häufig verknüpft wird
- Verwende bei korrelierten Unterabfragen `EXISTS` statt `IN`
- Nutze partielle Indizes für häufige Filterbedingungen
- Verwende Connection Pooling für gleichzeitige Zugriffe

---

### Snowflake

**Datum und Uhrzeit:**
```sql
-- Aktuelles Datum, aktuelle Uhrzeit
CURRENT_DATE(), CURRENT_TIMESTAMP(), SYSDATE()

-- Rechnen mit Datumswerten
DATEADD(day, 7, date_column)
DATEDIFF(day, start_date, end_date)

-- Auf einen Zeitraum abschneiden
DATE_TRUNC('month', created_at)

-- Bestandteile auslesen
YEAR(created_at), MONTH(created_at), DAY(created_at)
DAYOFWEEK(created_at)

-- Formatieren
TO_CHAR(created_at, 'YYYY-MM-DD')
```

**Zeichenkettenfunktionen:**
```sql
-- Standardmäßig ohne Unterscheidung von Groß- und Kleinschreibung (abhängig von der Collation)
column ILIKE '%pattern%'
REGEXP_LIKE(column, 'pattern')

-- JSON auswerten
column:key::string  -- Punktschreibweise für VARIANT
PARSE_JSON('{"key": "value"}')
GET_PATH(variant_col, 'path.to.key')

-- Arrays und Objekte auflösen
SELECT f.value FROM table, LATERAL FLATTEN(input => array_col) f
```

**Halbstrukturierte Daten:**
```sql
-- Zugriff auf den Typ VARIANT
data:customer:name::STRING
data:items[0]:price::NUMBER

-- Verschachtelte Strukturen auflösen
SELECT
    t.id,
    item.value:name::STRING as item_name,
    item.value:qty::NUMBER as quantity
FROM my_table t,
LATERAL FLATTEN(input => t.data:items) item
```

**Tipps zur Leistung:**
- Verwende bei großen Tabellen Clustering Keys (keine herkömmlichen Indizes)
- Filtere nach den Spalten des Clustering Keys, damit nicht benötigte Partitionen übersprungen werden
- Wähle die Größe des Warehouse passend zur Komplexität der Abfrage
- Verwende `RESULT_SCAN(LAST_QUERY_ID())`, um teure Abfragen nicht erneut auszuführen
- Verwende transiente Tabellen für Staging- und temporäre Daten

---

### BigQuery (Google Cloud)

**Datum und Uhrzeit:**
```sql
-- Aktuelles Datum, aktuelle Uhrzeit
CURRENT_DATE(), CURRENT_TIMESTAMP()

-- Rechnen mit Datumswerten
DATE_ADD(date_column, INTERVAL 7 DAY)
DATE_SUB(date_column, INTERVAL 1 MONTH)
DATE_DIFF(end_date, start_date, DAY)
TIMESTAMP_DIFF(end_ts, start_ts, HOUR)

-- Auf einen Zeitraum abschneiden
DATE_TRUNC(created_at, MONTH)
TIMESTAMP_TRUNC(created_at, HOUR)

-- Bestandteile auslesen
EXTRACT(YEAR FROM created_at)
EXTRACT(DAYOFWEEK FROM created_at)  -- 1=Sonntag

-- Formatieren
FORMAT_DATE('%Y-%m-%d', date_column)
FORMAT_TIMESTAMP('%Y-%m-%d %H:%M:%S', ts_column)
```

**Zeichenkettenfunktionen:**
```sql
-- Kein ILIKE, stattdessen LOWER() verwenden
LOWER(column) LIKE '%pattern%'
REGEXP_CONTAINS(column, r'pattern')
REGEXP_EXTRACT(column, r'pattern')

-- Zeichenketten bearbeiten
SPLIT(str, delimiter)  -- liefert ein ARRAY
ARRAY_TO_STRING(array, delimiter)
```

**Arrays und Structs:**
```sql
-- Array-Operationen
ARRAY_AGG(column)
UNNEST(array_column)
ARRAY_LENGTH(array_column)
value IN UNNEST(array_column)

-- Zugriff auf Structs
struct_column.field_name
```

**Tipps zur Leistung:**
- Filtere immer nach Partitionsspalten (meist das Datum), um die gelesene Datenmenge zu verringern
- Nutze Clustering für Spalten, nach denen innerhalb der Partitionen häufig gefiltert wird
- Verwende `APPROX_COUNT_DISTINCT()`, um bei großen Datenmengen die Zahl verschiedener Werte zu schätzen
- Vermeide `SELECT *`: Abgerechnet wird nach gelesenen Bytes
- Verwende `DECLARE` und `SET` für parametrisierte Skripte
- Ermittle die Kosten großer Abfragen vor der Ausführung mit einem Probelauf (Dry Run)

---

### Redshift (Amazon)

**Datum und Uhrzeit:**
```sql
-- Aktuelles Datum, aktuelle Uhrzeit
CURRENT_DATE, GETDATE(), SYSDATE

-- Rechnen mit Datumswerten
DATEADD(day, 7, date_column)
DATEDIFF(day, start_date, end_date)

-- Auf einen Zeitraum abschneiden
DATE_TRUNC('month', created_at)

-- Bestandteile auslesen
EXTRACT(YEAR FROM created_at)
DATE_PART('dow', created_at)
```

**Zeichenkettenfunktionen:**
```sql
-- Ohne Unterscheidung von Groß- und Kleinschreibung
column ILIKE '%pattern%'
REGEXP_INSTR(column, 'pattern') > 0

-- Zeichenketten bearbeiten
SPLIT_PART(str, delimiter, position)
LISTAGG(column, ', ') WITHIN GROUP (ORDER BY column)
```

**Tipps zur Leistung:**
- Wähle Verteilungsschlüssel so, dass verknüpfte Daten auf demselben Knoten liegen (DISTKEY)
- Verwende Sortierschlüssel für häufig gefilterte Spalten (SORTKEY)
- Prüfe den Ausführungsplan mit `EXPLAIN`
- Vermeide Datenbewegungen zwischen Knoten (achte auf DS_BCAST und DS_DIST)
- Führe regelmäßig `ANALYZE` und `VACUUM` aus
- Verwende Late-Binding Views, um beim Schema flexibel zu bleiben

---

### Databricks SQL

**Datum und Uhrzeit:**
```sql
-- Aktuelles Datum, aktuelle Uhrzeit
CURRENT_DATE(), CURRENT_TIMESTAMP()

-- Rechnen mit Datumswerten
DATE_ADD(date_column, 7)
DATEDIFF(end_date, start_date)
ADD_MONTHS(date_column, 1)

-- Auf einen Zeitraum abschneiden
DATE_TRUNC('MONTH', created_at)
TRUNC(date_column, 'MM')

-- Bestandteile auslesen
YEAR(created_at), MONTH(created_at)
DAYOFWEEK(created_at)
```

**Funktionen von Delta Lake:**
```sql
-- Zugriff auf frühere Stände (Time Travel)
SELECT * FROM my_table TIMESTAMP AS OF '2024-01-15'
SELECT * FROM my_table VERSION AS OF 42

-- Änderungsverlauf anzeigen
DESCRIBE HISTORY my_table

-- Zusammenführen (Upsert)
MERGE INTO target USING source
ON target.id = source.id
WHEN MATCHED THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *
```

**Tipps zur Leistung:**
- Verwende `OPTIMIZE` und `ZORDER` von Delta Lake, um Abfragen zu beschleunigen
- Nutze die Photon-Engine für rechenintensive Abfragen
- Verwende `CACHE TABLE` für häufig genutzte Datensätze
- Partitioniere nach Datumsspalten mit wenigen verschiedenen Werten

---

## Häufige SQL-Muster

### Fensterfunktionen

```sql
-- Rangfolge
ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY created_at DESC)
RANK() OVER (PARTITION BY category ORDER BY revenue DESC)
DENSE_RANK() OVER (ORDER BY score DESC)

-- Laufende Summen und gleitende Durchschnitte
SUM(revenue) OVER (ORDER BY date_col ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) as running_total
AVG(revenue) OVER (ORDER BY date_col ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) as moving_avg_7d

-- Vorheriger und nächster Wert
LAG(value, 1) OVER (PARTITION BY entity ORDER BY date_col) as prev_value
LEAD(value, 1) OVER (PARTITION BY entity ORDER BY date_col) as next_value

-- Erster und letzter Wert
FIRST_VALUE(status) OVER (PARTITION BY user_id ORDER BY created_at ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING)
LAST_VALUE(status) OVER (PARTITION BY user_id ORDER BY created_at ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING)

-- Anteil an der Gesamtsumme
revenue / SUM(revenue) OVER () as pct_of_total
revenue / SUM(revenue) OVER (PARTITION BY category) as pct_of_category
```

### CTEs für bessere Lesbarkeit

```sql
WITH
-- Schritt 1: Grundgesamtheit festlegen
base_users AS (
    SELECT user_id, created_at, plan_type
    FROM users
    WHERE created_at >= DATE '2024-01-01'
      AND status = 'active'
),

-- Schritt 2: Kennzahlen je Person berechnen
user_metrics AS (
    SELECT
        u.user_id,
        u.plan_type,
        COUNT(DISTINCT e.session_id) as session_count,
        SUM(e.revenue) as total_revenue
    FROM base_users u
    LEFT JOIN events e ON u.user_id = e.user_id
    GROUP BY u.user_id, u.plan_type
),

-- Schritt 3: Zur Übersicht zusammenfassen
summary AS (
    SELECT
        plan_type,
        COUNT(*) as user_count,
        AVG(session_count) as avg_sessions,
        SUM(total_revenue) as total_revenue
    FROM user_metrics
    GROUP BY plan_type
)

SELECT * FROM summary ORDER BY total_revenue DESC;
```

### Kundenbindung nach Kohorten

```sql
WITH cohorts AS (
    SELECT
        user_id,
        DATE_TRUNC('month', first_activity_date) as cohort_month
    FROM users
),
activity AS (
    SELECT
        user_id,
        DATE_TRUNC('month', activity_date) as activity_month
    FROM user_activity
)
SELECT
    c.cohort_month,
    COUNT(DISTINCT c.user_id) as cohort_size,
    COUNT(DISTINCT CASE
        WHEN a.activity_month = c.cohort_month THEN a.user_id
    END) as month_0,
    COUNT(DISTINCT CASE
        WHEN a.activity_month = c.cohort_month + INTERVAL '1 month' THEN a.user_id
    END) as month_1,
    COUNT(DISTINCT CASE
        WHEN a.activity_month = c.cohort_month + INTERVAL '3 months' THEN a.user_id
    END) as month_3
FROM cohorts c
LEFT JOIN activity a ON c.user_id = a.user_id
GROUP BY c.cohort_month
ORDER BY c.cohort_month;
```

### Trichteranalyse

```sql
WITH funnel AS (
    SELECT
        user_id,
        MAX(CASE WHEN event = 'page_view' THEN 1 ELSE 0 END) as step_1_view,
        MAX(CASE WHEN event = 'signup_start' THEN 1 ELSE 0 END) as step_2_start,
        MAX(CASE WHEN event = 'signup_complete' THEN 1 ELSE 0 END) as step_3_complete,
        MAX(CASE WHEN event = 'first_purchase' THEN 1 ELSE 0 END) as step_4_purchase
    FROM events
    WHERE event_date >= CURRENT_DATE - INTERVAL '30 days'
    GROUP BY user_id
)
SELECT
    COUNT(*) as total_users,
    SUM(step_1_view) as viewed,
    SUM(step_2_start) as started_signup,
    SUM(step_3_complete) as completed_signup,
    SUM(step_4_purchase) as purchased,
    ROUND(100.0 * SUM(step_2_start) / NULLIF(SUM(step_1_view), 0), 1) as view_to_start_pct,
    ROUND(100.0 * SUM(step_3_complete) / NULLIF(SUM(step_2_start), 0), 1) as start_to_complete_pct,
    ROUND(100.0 * SUM(step_4_purchase) / NULLIF(SUM(step_3_complete), 0), 1) as complete_to_purchase_pct
FROM funnel;
```

### Dubletten entfernen

```sql
-- Je Schlüssel den neuesten Datensatz behalten
WITH ranked AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY entity_id
            ORDER BY updated_at DESC
        ) as rn
    FROM source_table
)
SELECT * FROM ranked WHERE rn = 1;
```

## Fehlerbehandlung und Fehlersuche

Wenn eine Abfrage fehlschlägt:

1. **Syntaxfehler**: Prüfe, ob die Syntax zum Dialekt passt (z. B. gibt es `ILIKE` nicht in BigQuery, `SAFE_DIVIDE` nur in BigQuery)
2. **Spalte nicht gefunden**: Gleiche die Spaltennamen mit dem Schema ab. Achte auf Tippfehler und auf Groß- und Kleinschreibung (PostgreSQL unterscheidet sie bei Bezeichnern in Anführungszeichen)
3. **Unpassende Datentypen**: Wandle Typen beim Vergleich ausdrücklich um (`CAST(col AS DATE)`, `col::DATE`)
4. **Division durch null**: Verwende `NULLIF(denominator, 0)` oder die sichere Division des jeweiligen Dialekts
5. **Mehrdeutige Spalten**: Stelle Spaltennamen in JOINs immer den Tabellenalias voran
6. **Fehler bei GROUP BY**: Alle nicht aggregierten Spalten müssen in GROUP BY stehen (Ausnahme: BigQuery erlaubt das Gruppieren nach einem Alias)

<!-- Source: https://github.com/anthropics/knowledge-work-plugins at commit f25a35d97b8f776bae5361a19172c4d23b7694d6, data/skills/sql-queries/SKILL.md.
     Licensed under the Apache License 2.0 (backend/app/skill_library/LICENSE of to-herd-cats-ai);
     translated into German and modified for to-herd-cats-ai (see backend/app/skill_library/NOTICE). -->
