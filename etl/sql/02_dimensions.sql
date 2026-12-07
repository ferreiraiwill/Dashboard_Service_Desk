-- =============================================================================
-- 02_dimensions.sql — dimensões com chave substituta inteira.
-- Convenção: chave -1 = membro "Não informado" (nulo na origem), presente em
-- todas as dimensões para que nenhum fato fique órfão.
-- Chaves ordenadas pelo número contido no rótulo anonimizado (ex.: 'Group 56').
-- =============================================================================

CREATE OR REPLACE MACRO label_num(x) AS TRY_CAST(regexp_extract(x, '(\d+)\s*$', 1) AS INTEGER);

-- Colunas *_en: rótulo em inglês para a versão EN do relatório (switch de idioma).
-- ---------------------------------------------------------------- dim_group
CREATE OR REPLACE TABLE dim_group AS
SELECT *, CASE WHEN group_key = -1 THEN 'Not informed' ELSE group_name END AS group_name_en
FROM (
    SELECT -1 AS group_key, 'Não informado' AS group_name
    UNION ALL
    SELECT CAST(ROW_NUMBER() OVER (ORDER BY label_num(g), g) AS INTEGER), g
    FROM (SELECT DISTINCT assignment_group AS g FROM stg_event WHERE assignment_group IS NOT NULL)
);

-- -------------------------------------------------------------- dim_analyst
CREATE OR REPLACE TABLE dim_analyst AS
SELECT *, CASE WHEN analyst_key = -1 THEN 'Not informed' ELSE analyst_name END AS analyst_name_en
FROM (
    SELECT -1 AS analyst_key, 'Não informado' AS analyst_name
    UNION ALL
    SELECT CAST(ROW_NUMBER() OVER (ORDER BY label_num(a), a) AS INTEGER), a
    FROM (SELECT DISTINCT assigned_to AS a FROM stg_event WHERE assigned_to IS NOT NULL)
);

-- ------------------------------------------- dim_category (categoria > sub > sintoma)
CREATE OR REPLACE TABLE dim_category AS
WITH combos AS (
    SELECT DISTINCT
        COALESCE(category,    'Não informado') AS category,
        COALESCE(subcategory, 'Não informado') AS subcategory,
        COALESCE(u_symptom,   'Não informado') AS symptom
    FROM stg_event
)
SELECT CAST(ROW_NUMBER() OVER (
           ORDER BY label_num(category) NULLS FIRST, label_num(subcategory) NULLS FIRST,
                    label_num(symptom) NULLS FIRST, category, subcategory, symptom)
       AS INTEGER) AS category_key,
       category, subcategory, symptom,
       replace(category, 'Não informado', 'Not informed') AS category_en
FROM combos;

-- -------------------------------------------- dim_priority (impacto × urgência)
CREATE OR REPLACE TABLE dim_priority AS
WITH combos AS (
    SELECT DISTINCT impact, urgency, priority FROM stg_event
)
SELECT
    CAST(ROW_NUMBER() OVER (ORDER BY priority, impact, urgency) AS INTEGER) AS priority_key,
    impact,
    urgency,
    priority,
    CAST(left(priority, 1) AS INTEGER) AS priority_order,
    CASE left(priority, 1) WHEN '1' THEN '1 - Crítica' WHEN '2' THEN '2 - Alta'
                           WHEN '3' THEN '3 - Moderada' WHEN '4' THEN '4 - Baixa' END AS prioridade,
    CASE left(priority, 1) WHEN '1' THEN 'Crítica' WHEN '2' THEN 'Alta'
                           WHEN '3' THEN 'Moderada' WHEN '4' THEN 'Baixa' END AS prioridade_nome,
    priority AS prioridade_en,
    CASE left(priority, 1) WHEN '1' THEN 'Critical' WHEN '2' THEN 'High'
                           WHEN '3' THEN 'Moderate' WHEN '4' THEN 'Low' END AS prioridade_nome_en,
    CASE left(impact, 1)   WHEN '1' THEN '1 - Alto' WHEN '2' THEN '2 - Médio'
                           WHEN '3' THEN '3 - Baixo' END AS impacto,
    CASE left(urgency, 1)  WHEN '1' THEN '1 - Alta' WHEN '2' THEN '2 - Média'
                           WHEN '3' THEN '3 - Baixa' END AS urgencia
FROM combos;

-- ------------------------------------------------------------------- dim_ci
CREATE OR REPLACE TABLE dim_ci AS
SELECT -1 AS ci_key, 'Não informado' AS ci_name
UNION ALL
SELECT CAST(ROW_NUMBER() OVER (ORDER BY label_num(c), c) AS INTEGER), c
FROM (SELECT DISTINCT cmdb_ci AS c FROM stg_event WHERE cmdb_ci IS NOT NULL);

-- -------------------------------------------------------------- dim_channel
CREATE OR REPLACE TABLE dim_channel AS
SELECT *, replace(contact_type, 'Não informado', 'Not informed') AS canal_en FROM (
SELECT -1 AS channel_key, 'Não informado' AS contact_type, 'Não informado' AS canal
UNION ALL
SELECT CAST(ROW_NUMBER() OVER (ORDER BY c) AS INTEGER), c,
       CASE c WHEN 'Phone' THEN 'Telefone' WHEN 'Email' THEN 'E-mail'
              WHEN 'Self service' THEN 'Autoatendimento' WHEN 'IVR' THEN 'URA'
              WHEN 'Direct opening' THEN 'Abertura direta' ELSE c END
FROM (SELECT DISTINCT contact_type AS c FROM stg_event WHERE contact_type IS NOT NULL));

-- ------------------------------------------------------------- dim_location
CREATE OR REPLACE TABLE dim_location AS
SELECT -1 AS location_key, 'Não informado' AS location_name
UNION ALL
SELECT CAST(ROW_NUMBER() OVER (ORDER BY label_num(l), l) AS INTEGER), l
FROM (SELECT DISTINCT location AS l FROM stg_event WHERE location IS NOT NULL);

-- ---------------------------------------------------------------- dim_state
-- Fases do ciclo ITIL e ordem de exibição. '-100' é um estado inválido da origem.
CREATE OR REPLACE TABLE dim_state AS
SELECT *,
       CASE incident_state WHEN '-100' THEN 'Invalid (source)' WHEN 'Active' THEN 'In progress'
                           ELSE incident_state END AS estado_en,
       CASE fase WHEN 'Aberto' THEN 'Open' WHEN 'Em espera' THEN 'Waiting' WHEN 'Resolvido' THEN 'Resolved'
                 WHEN 'Fechado' THEN 'Closed' ELSE 'Invalid' END AS fase_en
FROM (VALUES
    (1, 'New',                'Novo',                        'Aberto',     false, 1),
    (2, 'Active',             'Em atendimento',              'Aberto',     false, 2),
    (3, 'Awaiting User Info', 'Aguardando usuário',          'Em espera',  true,  3),
    (4, 'Awaiting Evidence',  'Aguardando evidência',        'Em espera',  true,  4),
    (5, 'Awaiting Vendor',    'Aguardando fornecedor',       'Em espera',  true,  5),
    (6, 'Awaiting Problem',   'Aguardando problema',         'Em espera',  true,  6),
    (7, 'Resolved',           'Resolvido',                   'Resolvido',  false, 7),
    (8, 'Closed',             'Fechado',                     'Fechado',    false, 8),
    (-1, '-100',              'Inválido (origem)',           'Inválido',   false, 9)
) AS t(state_key, incident_state, estado, fase, is_waiting, state_order);
