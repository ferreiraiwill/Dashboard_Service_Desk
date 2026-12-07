# Dicionário de dados

Tabelas geradas por `etl/01_servicenow.py` em `data/processed/*.parquet`.
Convenção: chave `-1` = membro **"Não informado"** (valor nulo na origem).
Campos de origem anonimizados (ex.: `Group 56`, `Resolver 17`) são mantidos como vieram.

## Fatos

### `fact_incident` — 1 linha por incidente (24.918)
Construída a partir da **última versão** de cada `number` (maior `sys_mod_count`).

| Coluna | Tipo | Descrição | Origem |
|---|---|---|---|
| `incident_number` | texto | Chave do incidente (PK) | `number` |
| `opened_at` / `opened_date` | data-hora / data | Abertura do incidente | `opened_at` |
| `resolved_at` / `resolved_date` | data-hora / data | Resolução (nula em 1.556 incidentes) | `resolved_at` |
| `closed_at` / `closed_date` | data-hora / data | Fechamento | `closed_at` |
| `priority_key` | inteiro | FK → `dim_priority` | `impact`, `urgency`, `priority` |
| `category_key` | inteiro | FK → `dim_category` | `category`, `subcategory`, `u_symptom` |
| `ci_key` | inteiro | FK → `dim_ci` | `cmdb_ci` |
| `channel_key` | inteiro | FK → `dim_channel` | `contact_type` |
| `location_key` | inteiro | FK → `dim_location` | `location` |
| `group_key` | inteiro | FK → `dim_group` — grupo **final** | `assignment_group` |
| `first_group_key` | inteiro | FK → `dim_group` — **primeiro** grupo atribuído | `assignment_group` (1º evento) |
| `analyst_key` | inteiro | FK → `dim_analyst` — analista final | `assigned_to` |
| `made_sla` | booleano | Cumpriu o SLA (valor da última versão) | `made_sla` |
| `knowledge` | booleano | Base de conhecimento usada (última versão) | `knowledge` |
| `knowledge_ever` | booleano | Base de conhecimento marcada em algum evento | `knowledge` |
| `u_priority_confirmation` | booleano | Prioridade confirmada | `u_priority_confirmation` |
| `reassignment_count` | inteiro | Reatribuições (contador do ServiceNow) | `reassignment_count` |
| `reopen_count` | inteiro | Reaberturas | `reopen_count` |
| `sys_mod_count` | inteiro | Nº de modificações no registro | `sys_mod_count` |
| `event_count` | inteiro | Eventos do incidente no log | calculado |
| `groups_touched` | inteiro | Grupos distintos que tiveram o incidente | calculado |
| `group_handoffs` | inteiro | Trocas de grupo observadas no log | calculado (`fact_reassignment`) |
| `had_waiting_state` | booleano | Passou por algum estado "Awaiting…" | calculado |
| `resolution_hours` | decimal | `resolved_at − opened_at`, em horas | calculado |
| `close_lag_hours` | decimal | `closed_at − resolved_at`, em horas | calculado |
| `has_resolution` | booleano | Possui `resolved_at` | calculado |
| `is_outlier_p99` | booleano | `resolution_hours` acima do percentil 99 | calculado |
| `is_main_period` | booleano | Aberto antes de 01/06/2016 (98% do volume) | calculado |
| `backlog_exit_date` | data | Saída do backlog: `resolved_at` ou, se nulo, `closed_at` | calculado |
| `status_sla` | texto | "Dentro do SLA" / "Fora do SLA" (rótulo para eixos) | `made_sla` |
| `uso_base_conhecimento` | texto | "Com artigo" / "Sem artigo" | `knowledge` |
| `passou_por_espera` | texto | "Passou por espera" / "Sem espera" | `had_waiting_state` |
| `faixa_reatribuicao` / `faixa_reatribuicao_ordem` | texto / inteiro | Faixa de reatribuições (0, 1, 2 a 3, 4 ou mais) e ordem de exibição | `reassignment_count` |
| `closed_code`, `resolved_by`, `caller_id`, `opened_by`, `problem_id`, `rfc`, `vendor`, `caused_by`, `notify` | texto | Atributos degenerados da origem | homônimos |

### `fact_incident_event` — 1 linha por atualização (141.712)

| Coluna | Tipo | Descrição |
|---|---|---|
| `event_key` | inteiro | PK substituta |
| `incident_number` | texto | FK → `fact_incident` |
| `event_seq` | inteiro | Ordem cronológica do evento no incidente (1..n) |
| `sys_mod_count` | inteiro | Contador de modificações da origem |
| `state_key` | inteiro | FK → `dim_state` |
| `group_key` / `analyst_key` | inteiro | Grupo e analista no momento do evento |
| `event_group_name` / `event_analyst_name` | texto | Nomes desnormalizados para a linha do tempo (não se relacionam com `dim_group`, para evitar caminho ambíguo) |
| `updated_at` / `updated_date` | data-hora / data | Momento do evento (`sys_updated_at`) |
| `updated_by` | texto | Usuário que atualizou |
| `next_updated_at` | data-hora | Momento do próximo evento do mesmo incidente |
| `duration_hours` | decimal | Tempo até o próximo evento = tempo no estado (nulo no último) |
| `is_last_event` | booleano | Último evento do incidente |
| `is_state_change` | booleano | Estado diferente do evento anterior |
| `is_group_change` | booleano | Grupo diferente do evento anterior (troca real) |
| `is_active`, `made_sla`, `reassignment_count`, `reopen_count` | — | Valores da origem no momento do evento |

### `fact_reassignment` — 1 linha por troca de grupo (17.914)

| Coluna | Tipo | Descrição |
|---|---|---|
| `reassignment_key` | inteiro | PK substituta |
| `incident_number` | texto | FK → `fact_incident` |
| `event_seq` | inteiro | Evento em que a troca aconteceu |
| `from_group_key` / `to_group_key` | inteiro | Grupo de origem e de destino (FK → `dim_group`) |
| `reassigned_at` / `reassigned_date` | data-hora / data | Momento da troca |

A atribuição inicial (sem grupo → grupo) não conta como troca.

## Dimensões

No modelo Power BI, `dim_group` também é carregada como **`dim_group_origem`** e **`dim_group_destino`**
(cópias role-playing), ligadas a `fact_reassignment` para a matriz origem × destino.

| Tabela | Linhas | Colunas | Observação |
|---|---:|---|---|
| `dim_date` | 731 | `date` (PK), `date_key`, `year`, `quarter`, `quarter_label`, `month_number`, `month_name`, `month_year_label`, `year_month_sort`, `month_start`, `week_start`, `iso_year_week`, `week_label`, `weekday_number`, `weekday_name`, `is_weekend`, `day_of_month`, `is_main_period` | 2016-01-01 a 2017-12-31, contínua; semana começa na segunda; `is_main_period` = 13 semanas completas (29/02 a 29/05/2016) |
| `dim_group` | 79 | `group_key`, `group_name` | Grupos de atendimento |
| `dim_analyst` | 235 | `analyst_key`, `analyst_name` | Analistas (`assigned_to`) |
| `dim_category` | 2.092 | `category_key`, `category`, `subcategory`, `symptom` | Hierarquia categoria → subcategoria → sintoma |
| `dim_priority` | 8 | `priority_key`, `impact`, `urgency`, `priority`, `priority_order`, `prioridade`, `prioridade_nome`, `impacto`, `urgencia` | Matriz impacto × urgência; rótulos em PT (`prioridade_nome` = sem o número, para botões) |
| `dim_ci` | 51 | `ci_key`, `ci_name` | Item de configuração (99,7% não informado) |
| `dim_channel` | 6 | `channel_key`, `contact_type`, `canal` | Canal de abertura |
| `dim_location` | 225 | `location_key`, `location_name` | Local |
| `dim_state` | 9 | `state_key`, `incident_state`, `estado`, `fase`, `is_waiting`, `state_order` | Ciclo de vida; `-100` = estado inválido da origem |

## Colunas em inglês (switch de idioma)

O relatório tem versão EN (padrão) e PT. Cada rótulo que vem dos dados ganhou uma coluna `<coluna>_en`, usada
nas páginas em inglês. O membro `-1` vira "Not informed".

| Tabela | Colunas `_en` | Exemplo PT → EN |
|---|---|---|
| `dim_group`, `dim_group_origem`, `dim_group_destino` | `group_name_en`, `grupo_origem_en`, `grupo_destino_en` | Não informado → Not informed |
| `dim_analyst` | `analyst_name_en` | Não informado → Not informed |
| `dim_category` | `category_en` | Não informado → Not informed |
| `dim_channel` | `canal_en` | Telefone → Phone |
| `dim_priority` | `prioridade_en`, `prioridade_nome_en` | 1 - Crítica → 1 - Critical; Crítica → Critical |
| `dim_state` | `estado_en`, `fase_en` | Em atendimento → In progress; Em espera → Waiting |
| `dim_date` | `month_year_label_en` | abr/16 → Apr/16 |
| `fact_incident` | `status_sla_en`, `uso_base_conhecimento_en`, `passou_por_espera_en`, `faixa_reatribuicao_en` | Fora do SLA → SLA breached; 2 a 3 → 2 to 3 |
| `fact_incident_event` | `event_group_name_en`, `event_analyst_name_en` | Não informado → Not informed |
| `dim_idioma` (só no modelo) | `idioma` | EN / PT: tabela desconectada que cada página filtra |

