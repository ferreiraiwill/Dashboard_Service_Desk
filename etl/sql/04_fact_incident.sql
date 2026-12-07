-- =============================================================================
-- 04_fact_incident.sql — grão: 1 linha por incidente (última versão do number).
-- resolution_hours = resolved_at - opened_at; outlier = acima do P99.
-- is_main_period marca o recorte com volume representativo (aberturas até 31/05/2016).
-- =============================================================================

CREATE OR REPLACE TABLE fact_incident AS
WITH agg AS (
    SELECT
        incident_number,
        COUNT(*)                                            AS event_count,
        COUNT(DISTINCT assignment_group)                    AS groups_touched,
        arg_min(assignment_group, event_seq)
            FILTER (WHERE assignment_group IS NOT NULL)     AS first_assignment_group,
        bool_or(knowledge)                                  AS knowledge_ever,
        bool_or(incident_state LIKE 'Awaiting%')            AS had_waiting_state
    FROM stg_event
    GROUP BY incident_number
),
handoffs AS (
    SELECT incident_number, COUNT(*) AS group_handoffs
    FROM fact_reassignment GROUP BY incident_number
),
base AS (
    SELECT
        l.*,
        a.event_count, a.groups_touched, a.first_assignment_group,
        a.knowledge_ever, a.had_waiting_state,
        COALESCE(h.group_handoffs, 0) AS group_handoffs,
        ROUND(date_diff('minute', l.opened_at, l.resolved_at) / 60.0, 4) AS resolution_hours,
        ROUND(date_diff('minute', l.resolved_at, l.closed_at) / 60.0, 4) AS close_lag_hours
    FROM stg_incident_last l
    JOIN agg a USING (incident_number)
    LEFT JOIN handoffs h USING (incident_number)
),
p99 AS (
    SELECT quantile_cont(resolution_hours, 0.99) AS v FROM base WHERE resolution_hours IS NOT NULL
)
SELECT
    b.incident_number,
    -- Datas (timestamp + data para relação com dim_date, que é role-playing)
    b.opened_at,
    CAST(b.opened_at AS DATE)                      AS opened_date,
    b.resolved_at,
    CAST(b.resolved_at AS DATE)                    AS resolved_date,
    b.closed_at,
    CAST(b.closed_at AS DATE)                      AS closed_date,
    -- Chaves de dimensão
    p.priority_key,
    COALESCE(c.category_key, -1)                   AS category_key,
    COALESCE(ci.ci_key, -1)                        AS ci_key,
    COALESCE(ch.channel_key, -1)                   AS channel_key,
    COALESCE(lo.location_key, -1)                  AS location_key,
    COALESCE(g.group_key, -1)                      AS group_key,
    COALESCE(fg.group_key, -1)                     AS first_group_key,
    COALESCE(an.analyst_key, -1)                   AS analyst_key,
    -- Indicadores de serviço
    b.made_sla,
    b.knowledge,
    b.knowledge_ever,
    b.u_priority_confirmation,
    b.reassignment_count,
    b.reopen_count,
    b.sys_mod_count,
    b.event_count,
    CAST(b.groups_touched AS INTEGER)              AS groups_touched,
    CAST(b.group_handoffs AS INTEGER)              AS group_handoffs,
    b.had_waiting_state,
    b.resolution_hours,
    b.close_lag_hours,
    (b.resolved_at IS NOT NULL)                    AS has_resolution,
    -- Saída do backlog: resolução; sem resolved_at (1.556 casos), usa o fechamento.
    CAST(COALESCE(b.resolved_at, b.closed_at) AS DATE) AS backlog_exit_date,
    -- Rótulos para eixos de gráfico (evita True/False no relatório)
    CASE WHEN b.made_sla THEN 'Dentro do SLA' ELSE 'Fora do SLA' END AS status_sla,
    CASE WHEN b.knowledge THEN 'Com artigo' ELSE 'Sem artigo' END   AS uso_base_conhecimento,
    CASE WHEN b.had_waiting_state THEN 'Passou por espera' ELSE 'Sem espera' END AS passou_por_espera,
    CASE WHEN b.reassignment_count = 0 THEN '0'
         WHEN b.reassignment_count = 1 THEN '1'
         WHEN b.reassignment_count <= 3 THEN '2 a 3'
         ELSE '4 ou mais' END                      AS faixa_reatribuicao,
    CASE WHEN b.made_sla THEN 'Within SLA' ELSE 'SLA breached' END AS status_sla_en,
    CASE WHEN b.knowledge THEN 'With article' ELSE 'No article' END AS uso_base_conhecimento_en,
    CASE WHEN b.had_waiting_state THEN 'Had waiting' ELSE 'No waiting' END AS passou_por_espera_en,
    CASE WHEN b.reassignment_count = 0 THEN '0'
         WHEN b.reassignment_count = 1 THEN '1'
         WHEN b.reassignment_count <= 3 THEN '2 to 3'
         ELSE '4 or more' END                      AS faixa_reatribuicao_en,
    CAST(CASE WHEN b.reassignment_count = 0 THEN 1
         WHEN b.reassignment_count = 1 THEN 2
         WHEN b.reassignment_count <= 3 THEN 3
         ELSE 4 END AS INTEGER)                    AS faixa_reatribuicao_ordem,
    COALESCE(b.resolution_hours > p99.v, false)    AS is_outlier_p99,
    (b.opened_at < TIMESTAMP '2016-06-01')         AS is_main_period,
    -- Atributos degenerados (sem dimensão própria)
    b.closed_code,
    b.resolved_by,
    b.caller_id,
    b.opened_by,
    b.problem_id,
    b.rfc,
    b.vendor,
    b.caused_by,
    b.notify
FROM base b
CROSS JOIN p99
JOIN dim_priority p
  ON p.impact = b.impact AND p.urgency = b.urgency AND p.priority = b.priority
LEFT JOIN dim_category c
  ON c.category    = COALESCE(b.category,    'Não informado')
 AND c.subcategory = COALESCE(b.subcategory, 'Não informado')
 AND c.symptom     = COALESCE(b.u_symptom,   'Não informado')
LEFT JOIN dim_ci       ci ON ci.ci_name       = b.cmdb_ci
LEFT JOIN dim_channel  ch ON ch.contact_type  = b.contact_type
LEFT JOIN dim_location lo ON lo.location_name = b.location
LEFT JOIN dim_group    g  ON g.group_name     = b.assignment_group
LEFT JOIN dim_group    fg ON fg.group_name    = b.first_assignment_group
LEFT JOIN dim_analyst  an ON an.analyst_name  = b.assigned_to;
