-- =============================================================================
-- 01_stg_event.sql — staging tipado do log de eventos (1 linha = 1 atualização)
-- Fonte: data/raw/incident_event_log.csv  ('?' = nulo, datas em d/m/yyyy HH:MM)
-- O placeholder ${CSV_PATH} é substituído pelo orquestrador (etl/01_servicenow.py).
-- =============================================================================

CREATE OR REPLACE MACRO ts(x) AS strptime(x, '%d/%m/%Y %H:%M');
-- Normaliza espaços duplicados da origem (ex.: 'Opened by  8' -> 'Opened by 8').
CREATE OR REPLACE MACRO clean(x) AS NULLIF(trim(regexp_replace(x, '\s+', ' ', 'g')), '');

CREATE OR REPLACE TABLE stg_event AS
WITH src AS (
    SELECT *
    FROM read_csv('${CSV_PATH}', header = true, all_varchar = true, nullstr = '?')
)
SELECT
    number                                   AS incident_number,
    CAST(sys_mod_count AS INTEGER)           AS sys_mod_count,
    -- Ordem cronológica; sys_mod_count desempata eventos no mesmo minuto.
    ROW_NUMBER() OVER (
        PARTITION BY number
        ORDER BY ts(sys_updated_at), CAST(sys_mod_count AS INTEGER)
    )                                        AS event_seq,
    clean(incident_state)                    AS incident_state,
    CAST(active AS BOOLEAN)                  AS is_active,
    CAST(reassignment_count AS INTEGER)      AS reassignment_count,
    CAST(reopen_count AS INTEGER)            AS reopen_count,
    CAST(made_sla AS BOOLEAN)                AS made_sla,
    clean(caller_id)                         AS caller_id,
    clean(opened_by)                         AS opened_by,
    ts(opened_at)                            AS opened_at,
    clean(sys_created_by)                    AS sys_created_by,
    ts(sys_created_at)                       AS sys_created_at,
    clean(sys_updated_by)                    AS sys_updated_by,
    ts(sys_updated_at)                       AS sys_updated_at,
    clean(contact_type)                      AS contact_type,
    clean(location)                          AS location,
    clean(category)                          AS category,
    clean(subcategory)                       AS subcategory,
    clean(u_symptom)                         AS u_symptom,
    clean(cmdb_ci)                           AS cmdb_ci,
    clean(impact)                            AS impact,
    clean(urgency)                           AS urgency,
    clean(priority)                          AS priority,
    clean(assignment_group)                  AS assignment_group,
    clean(assigned_to)                       AS assigned_to,
    CAST(knowledge AS BOOLEAN)               AS knowledge,
    CAST(u_priority_confirmation AS BOOLEAN) AS u_priority_confirmation,
    clean(notify)                            AS notify,
    clean(problem_id)                        AS problem_id,
    clean(rfc)                               AS rfc,
    clean(vendor)                            AS vendor,
    clean(caused_by)                         AS caused_by,
    clean(closed_code)                       AS closed_code,
    clean(resolved_by)                       AS resolved_by,
    ts(resolved_at)                          AS resolved_at,
    ts(closed_at)                            AS closed_at
FROM src;

-- Última versão de cada incidente: maior sys_mod_count (desempate: atualização mais recente).
CREATE OR REPLACE TABLE stg_incident_last AS
SELECT * EXCLUDE (rn)
FROM (
    SELECT *,
           ROW_NUMBER() OVER (
               PARTITION BY incident_number
               ORDER BY sys_mod_count DESC, sys_updated_at DESC
           ) AS rn
    FROM stg_event
)
WHERE rn = 1;
