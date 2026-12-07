-- =============================================================================
-- 03_fact_incident_event.sql — grão: 1 linha por atualização de incidente.
-- duration_hours = tempo até o próximo evento do mesmo incidente (tempo "no estado").
-- O último evento de cada incidente tem duração nula.
-- =============================================================================

CREATE OR REPLACE TABLE fact_incident_event AS
WITH ordered AS (
    SELECT
        e.*,
        LEAD(e.sys_updated_at)   OVER w AS next_updated_at,
        LAG(e.assignment_group)  OVER w AS prev_assignment_group,
        LAG(e.incident_state)    OVER w AS prev_incident_state,
        COUNT(*)                 OVER (PARTITION BY e.incident_number) AS event_count
    FROM stg_event e
    WINDOW w AS (PARTITION BY e.incident_number ORDER BY e.event_seq)
)
SELECT
    CAST(ROW_NUMBER() OVER (ORDER BY o.incident_number, o.event_seq) AS INTEGER) AS event_key,
    o.incident_number,
    CAST(o.event_seq AS INTEGER)                                   AS event_seq,
    o.sys_mod_count,
    COALESCE(s.state_key, -1)                                      AS state_key,
    COALESCE(g.group_key, -1)                                      AS group_key,
    COALESCE(a.analyst_key, -1)                                    AS analyst_key,
    -- Nomes desnormalizados para a linha do tempo (o grupo do evento não se relaciona
    -- com dim_group no modelo, para evitar caminho ambíguo via fact_incident).
    COALESCE(o.assignment_group, 'Não informado')                  AS event_group_name,
    COALESCE(o.assigned_to, 'Não informado')                       AS event_analyst_name,
    COALESCE(o.assignment_group, 'Not informed')                   AS event_group_name_en,
    COALESCE(o.assigned_to, 'Not informed')                        AS event_analyst_name_en,
    o.sys_updated_at                                               AS updated_at,
    CAST(o.sys_updated_at AS DATE)                                 AS updated_date,
    o.sys_updated_by                                               AS updated_by,
    o.next_updated_at,
    ROUND(date_diff('minute', o.sys_updated_at, o.next_updated_at) / 60.0, 4) AS duration_hours,
    (o.event_seq = o.event_count)                                  AS is_last_event,
    (o.prev_incident_state IS DISTINCT FROM o.incident_state)      AS is_state_change,
    (o.prev_assignment_group IS NOT NULL
        AND o.assignment_group IS NOT NULL
        AND o.prev_assignment_group <> o.assignment_group)         AS is_group_change,
    o.is_active,
    o.made_sla,
    o.reassignment_count,
    o.reopen_count
FROM ordered o
LEFT JOIN dim_state   s ON s.incident_state = o.incident_state
LEFT JOIN dim_group   g ON g.group_name     = o.assignment_group
LEFT JOIN dim_analyst a ON a.analyst_name   = o.assigned_to;

-- =============================================================================
-- fact_reassignment — grão: 1 linha por troca de grupo (handoff) entre eventos
-- consecutivos. A atribuição inicial (nulo -> grupo) não conta como troca.
-- Base da página "Ping-pong" (grupo de origem × grupo de destino).
-- =============================================================================
CREATE OR REPLACE TABLE fact_reassignment AS
WITH seq AS (
    SELECT
        incident_number,
        event_seq,
        sys_updated_at,
        assignment_group,
        LAG(assignment_group) OVER (PARTITION BY incident_number ORDER BY event_seq) AS prev_group
    FROM stg_event
)
SELECT
    CAST(ROW_NUMBER() OVER (ORDER BY s.incident_number, s.event_seq) AS INTEGER) AS reassignment_key,
    s.incident_number,
    CAST(s.event_seq AS INTEGER)              AS event_seq,
    gf.group_key                              AS from_group_key,
    gt.group_key                              AS to_group_key,
    s.sys_updated_at                          AS reassigned_at,
    CAST(s.sys_updated_at AS DATE)            AS reassigned_date
FROM seq s
JOIN dim_group gf ON gf.group_name = s.prev_group
JOIN dim_group gt ON gt.group_name = s.assignment_group
WHERE s.prev_group IS NOT NULL
  AND s.assignment_group IS NOT NULL
  AND s.prev_group <> s.assignment_group;
