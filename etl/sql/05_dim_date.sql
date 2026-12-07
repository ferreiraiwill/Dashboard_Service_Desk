-- =============================================================================
-- 05_dim_date.sql — calendário contínuo cobrindo todas as datas dos fatos.
-- Marcada como tabela de datas no Power BI; role-playing (abertura, resolução,
-- fechamento) via relações inativas + USERELATIONSHIP.
-- Semana começa na segunda-feira (padrão ISO / Brasil corporativo).
-- =============================================================================

CREATE OR REPLACE TABLE dim_date AS
WITH bounds AS (
    SELECT
        date_trunc('year',  MIN(d))::DATE                             AS d0,
        (date_trunc('year', MAX(d)) + INTERVAL 1 YEAR - INTERVAL 1 DAY)::DATE AS d1
    FROM (
        SELECT opened_date   AS d FROM fact_incident UNION ALL
        SELECT resolved_date      FROM fact_incident UNION ALL
        SELECT closed_date        FROM fact_incident UNION ALL
        SELECT updated_date       FROM fact_incident_event
    )
),
days AS (
    SELECT CAST(generate_series AS DATE) AS date
    FROM bounds, generate_series(d0::TIMESTAMP, d1::TIMESTAMP, INTERVAL 1 DAY)
)
SELECT
    date,
    CAST(strftime(date, '%Y%m%d') AS INTEGER)                        AS date_key,
    year(date)                                                       AS year,
    quarter(date)                                                    AS quarter,
    'T' || quarter(date) || '/' || year(date)                        AS quarter_label,
    month(date)                                                      AS month_number,
    ['janeiro','fevereiro','março','abril','maio','junho','julho',
     'agosto','setembro','outubro','novembro','dezembro'][month(date)] AS month_name,
    ['jan','fev','mar','abr','mai','jun','jul','ago','set','out','nov','dez'][month(date)]
        || '/' || right(CAST(year(date) AS VARCHAR), 2)              AS month_year_label,
    ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][month(date)]
        || '/' || right(CAST(year(date) AS VARCHAR), 2)              AS month_year_label_en,
    year(date) * 100 + month(date)                                   AS year_month_sort,
    CAST(date_trunc('month', date) AS DATE)                          AS month_start,
    CAST(date_trunc('week', date) AS DATE)                           AS week_start,
    isoyear(date) * 100 + week(date)                                 AS iso_year_week,
    'S' || lpad(CAST(week(date) AS VARCHAR), 2, '0') || '/' || isoyear(date) AS week_label,
    isodow(date)                                                     AS weekday_number,
    ['segunda','terça','quarta','quinta','sexta','sábado','domingo'][isodow(date)] AS weekday_name,
    (isodow(date) >= 6)                                              AS is_weekend,
    day(date)                                                        AS day_of_month,
    -- Recorte com volume representativo: 13 semanas completas (seg 29/02 a dom 29/05/2016),
    -- usado nas tendências semanais/diárias para não exibir semana parcial.
    (date BETWEEN DATE '2016-02-29' AND DATE '2016-05-29')           AS is_main_period
FROM days
ORDER BY date;
