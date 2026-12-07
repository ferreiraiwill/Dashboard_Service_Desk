# Qualidade de dados — Projeto 1 (Service Desk)

> Gerado por `etl/01_servicenow.py` em 2026-12-07 15:42. Reexecute o ETL para atualizar. Os mesmos testes rodam no `pytest`.

**Resultado: 53/53 testes aprovados.**

## Testes

| Grupo | Teste | Violações | Status |
|---|---|---:|:---:|
| Reconciliação | fact_incident_event tem 1 linha por linha do CSV | 0 | ✅ |
| Reconciliação | fact_incident tem 1 linha por incidente distinto | 0 | ✅ |
| Reconciliação | Eventos somados por incidente = eventos totais | 0 | ✅ |
| Chaves | fact_incident.incident_number único | 0 | ✅ |
| Chaves | fact_incident.incident_number não nulo | 0 | ✅ |
| Chaves | fact_incident_event.event_key único | 0 | ✅ |
| Chaves | (incident_number, event_seq) único | 0 | ✅ |
| Chaves | fact_reassignment.reassignment_key único | 0 | ✅ |
| Chaves | dim_date.date único e não nulo | 0 | ✅ |
| Chaves | dim_group.group_key único e não nulo | 0 | ✅ |
| Chaves | dim_analyst.analyst_key único e não nulo | 0 | ✅ |
| Chaves | dim_category.category_key único e não nulo | 0 | ✅ |
| Chaves | dim_priority.priority_key único e não nulo | 0 | ✅ |
| Chaves | dim_ci.ci_key único e não nulo | 0 | ✅ |
| Chaves | dim_channel.channel_key único e não nulo | 0 | ✅ |
| Chaves | dim_location.location_key único e não nulo | 0 | ✅ |
| Chaves | dim_state.state_key único e não nulo | 0 | ✅ |
| Integridade referencial | fact_incident.priority_key → dim_priority.priority_key | 0 | ✅ |
| Integridade referencial | fact_incident.category_key → dim_category.category_key | 0 | ✅ |
| Integridade referencial | fact_incident.ci_key → dim_ci.ci_key | 0 | ✅ |
| Integridade referencial | fact_incident.channel_key → dim_channel.channel_key | 0 | ✅ |
| Integridade referencial | fact_incident.location_key → dim_location.location_key | 0 | ✅ |
| Integridade referencial | fact_incident.group_key → dim_group.group_key | 0 | ✅ |
| Integridade referencial | fact_incident.first_group_key → dim_group.group_key | 0 | ✅ |
| Integridade referencial | fact_incident.analyst_key → dim_analyst.analyst_key | 0 | ✅ |
| Integridade referencial | fact_incident.opened_date → dim_date.date | 0 | ✅ |
| Integridade referencial | fact_incident.resolved_date → dim_date.date | 0 | ✅ |
| Integridade referencial | fact_incident.closed_date → dim_date.date | 0 | ✅ |
| Integridade referencial | fact_incident.backlog_exit_date → dim_date.date | 0 | ✅ |
| Integridade referencial | fact_incident_event.incident_number → fact_incident.incident_number | 0 | ✅ |
| Integridade referencial | fact_incident_event.state_key → dim_state.state_key | 0 | ✅ |
| Integridade referencial | fact_incident_event.group_key → dim_group.group_key | 0 | ✅ |
| Integridade referencial | fact_incident_event.analyst_key → dim_analyst.analyst_key | 0 | ✅ |
| Integridade referencial | fact_incident_event.updated_date → dim_date.date | 0 | ✅ |
| Integridade referencial | fact_reassignment.incident_number → fact_incident.incident_number | 0 | ✅ |
| Integridade referencial | fact_reassignment.from_group_key → dim_group.group_key | 0 | ✅ |
| Integridade referencial | fact_reassignment.to_group_key → dim_group.group_key | 0 | ✅ |
| Integridade referencial | fact_reassignment.reassigned_date → dim_date.date | 0 | ✅ |
| Integridade referencial | Chaves de dimensão dos fatos nunca nulas (usam -1) | 0 | ✅ |
| Integridade referencial | Todo incident_state da origem tem mapeamento explícito | 0 | ✅ |
| Datas | opened_at ≤ resolved_at | 0 | ✅ |
| Datas | resolved_at ≤ closed_at | 0 | ✅ |
| Datas | opened_at e closed_at sempre preenchidos | 0 | ✅ |
| Datas | Duração entre eventos nunca negativa | 0 | ✅ |
| Datas | Somente o último evento tem duração nula | 0 | ✅ |
| Datas | dim_date contínua (sem dias faltando) | 0 | ✅ |
| Negócio | resolution_hours nulo somente quando não há resolved_at | 0 | ✅ |
| Negócio | Saída do backlog preenchida e nunca antes da abertura | 0 | ✅ |
| Negócio | Rótulos de faixa coerentes com os contadores | 0 | ✅ |
| Negócio | made_sla sempre preenchido | 0 | ✅ |
| Negócio | Contadores não negativos | 0 | ✅ |
| Negócio | Outliers (> P99) ≈ 1% dos incidentes resolvidos | 0 | ✅ |
| Negócio | Prioridade segue a matriz impacto × urgência (sem combinações fora do padrão) | 0 | ✅ |

## Tabelas geradas (`data/processed/`)

| Tabela | Linhas | Tamanho (KB) |
|---|---:|---:|
| `fact_incident` | 24,918 | 834 |
| `fact_incident_event` | 141,712 | 2,362 |
| `fact_reassignment` | 17,914 | 185 |
| `dim_date` | 731 | 10 |
| `dim_group` | 79 | 1 |
| `dim_analyst` | 235 | 1 |
| `dim_category` | 2,092 | 12 |
| `dim_priority` | 8 | 2 |
| `dim_ci` | 51 | 1 |
| `dim_channel` | 6 | 1 |
| `dim_location` | 225 | 1 |
| `dim_state` | 9 | 2 |

## % de nulos — `fact_incident`

Nulos esperados: datas de resolução (incidentes fechados sem `resolved_at` na origem) e atributos opcionais do ServiceNow (`problem_id`, `rfc`, `vendor`, `caused_by`).

| Coluna | Nulos | % |
|---|---:|---:|
| `incident_number` | 0 | 0.0% |
| `opened_at` | 0 | 0.0% |
| `opened_date` | 0 | 0.0% |
| `resolved_at` | 1,556 | 6.2% |
| `resolved_date` | 1,556 | 6.2% |
| `closed_at` | 0 | 0.0% |
| `closed_date` | 0 | 0.0% |
| `priority_key` | 0 | 0.0% |
| `category_key` | 0 | 0.0% |
| `ci_key` | 0 | 0.0% |
| `channel_key` | 0 | 0.0% |
| `location_key` | 0 | 0.0% |
| `group_key` | 0 | 0.0% |
| `first_group_key` | 0 | 0.0% |
| `analyst_key` | 0 | 0.0% |
| `made_sla` | 0 | 0.0% |
| `knowledge` | 0 | 0.0% |
| `knowledge_ever` | 0 | 0.0% |
| `u_priority_confirmation` | 0 | 0.0% |
| `reassignment_count` | 0 | 0.0% |
| `reopen_count` | 0 | 0.0% |
| `sys_mod_count` | 0 | 0.0% |
| `event_count` | 0 | 0.0% |
| `groups_touched` | 0 | 0.0% |
| `group_handoffs` | 0 | 0.0% |
| `had_waiting_state` | 0 | 0.0% |
| `resolution_hours` | 1,556 | 6.2% |
| `close_lag_hours` | 1,556 | 6.2% |
| `has_resolution` | 0 | 0.0% |
| `backlog_exit_date` | 0 | 0.0% |
| `status_sla` | 0 | 0.0% |
| `uso_base_conhecimento` | 0 | 0.0% |
| `passou_por_espera` | 0 | 0.0% |
| `faixa_reatribuicao` | 0 | 0.0% |
| `status_sla_en` | 0 | 0.0% |
| `uso_base_conhecimento_en` | 0 | 0.0% |
| `passou_por_espera_en` | 0 | 0.0% |
| `faixa_reatribuicao_en` | 0 | 0.0% |
| `faixa_reatribuicao_ordem` | 0 | 0.0% |
| `is_outlier_p99` | 0 | 0.0% |
| `is_main_period` | 0 | 0.0% |
| `closed_code` | 107 | 0.4% |
| `resolved_by` | 99 | 0.4% |
| `caller_id` | 3 | 0.0% |
| `opened_by` | 714 | 2.9% |
| `problem_id` | 24,538 | 98.5% |
| `rfc` | 24,742 | 99.3% |
| `vendor` | 24,903 | 99.9% |
| `caused_by` | 24,915 | 100.0% |
| `notify` | 0 | 0.0% |
