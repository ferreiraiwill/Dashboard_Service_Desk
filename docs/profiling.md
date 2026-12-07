# Profiling — incident_event_log.csv

> Gerado por `etl/profiling.py` em 2026-12-07 11:14. Lido com todas as colunas como texto e `?` tratado como nulo.

## Volume e granularidade

| Métrica | Valor |
|---|---:|
| Linhas (eventos) | 141,712 |
| Colunas | 36 |
| Incidentes distintos (`number`) | 24,918 |
| Eventos por incidente (média) | 5.69 |
| Eventos por incidente (máx.) | 58 |
| Pares (`number`, `sys_mod_count`) duplicados | 5 |
| Linhas 100% duplicadas | 0 |

**Leitura:** cada linha é uma atualização (evento) de um incidente, não um incidente. Para o grão *incidente* é preciso escolher a última versão de cada `number`.

## Perfil por coluna

| Coluna | Nulos | % nulos | Distintos | Exemplos (top 3) |
|---|---:|---:|---:|---|
| `number` | 0 | 0.0% | 24,918 | `INC0019396` (58); `INC0044260` (56); `INC0005927` (46) |
| `incident_state` | 0 | 0.0% | 9 | `Active` (38,716); `New` (36,407); `Resolved` (25,751) |
| `active` | 0 | 0.0% | 2 | `true` (116,726); `false` (24,986) |
| `reassignment_count` | 0 | 0.0% | 28 | `0` (69,876); `1` (37,104); `2` (15,097) |
| `reopen_count` | 0 | 0.0% | 9 | `0` (139,398); `1` (1,918); `2` (190) |
| `sys_mod_count` | 0 | 0.0% | 115 | `0` (24,913); `1` (22,062); `2` (19,749) |
| `made_sla` | 0 | 0.0% | 2 | `true` (132,497); `false` (9,215) |
| `caller_id` | 29 | 0.0% | 5,244 | `Caller 1904` (1,425); `Caller 290` (791); `Caller 4514` (716) |
| `opened_by` | 4,835 | 3.4% | 207 | `Opened by  17` (41,466); `Opened by  24` (8,063); `Opened by  131` (7,269) |
| `opened_at` | 0 | 0.0% | 19,849 | `14/4/2016 20:42` (58); `4/7/2016 14:38` (56); `7/3/2016 09:11` (52) |
| `sys_created_by` | 53,076 | 37.5% | 185 | `Created by 10` (24,223); `Created by 13` (4,511); `Created by 62` (3,943) |
| `sys_created_at` | 53,076 | 37.5% | 11,552 | `4/7/2016 14:50` (56); `15/3/2016 15:19` (52); `24/5/2016 09:14` (47) |
| `sys_updated_by` | 0 | 0.0% | 846 | `Updated by 908` (36,162); `Updated by 44` (12,644); `Updated by 60` (7,009) |
| `sys_updated_at` | 0 | 0.0% | 50,664 | `24/3/2016 18:40` (420); `24/3/2016 19:00` (405); `24/3/2016 18:51` (400) |
| `contact_type` | 0 | 0.0% | 5 | `Phone` (140,462); `Self service` (995); `Email` (220) |
| `location` | 76 | 0.1% | 224 | `Location 204` (31,690); `Location 161` (22,605); `Location 143` (19,245) |
| `category` | 78 | 0.1% | 58 | `Category 26` (18,453); `Category 42` (15,977); `Category 53` (15,968) |
| `subcategory` | 111 | 0.1% | 254 | `Subcategory 174` (35,785); `Subcategory 223` (15,598); `Subcategory 175` (10,496) |
| `u_symptom` | 32,964 | 23.3% | 525 | `Symptom 491` (51,985); `Symptom 534` (5,559); `Symptom 387` (2,583) |
| `cmdb_ci` | 141,267 | 99.7% | 50 | `cmdb_ci 31` (32); `cmdb_ci 7` (24); `cmdb_ci 49` (24) |
| `impact` | 0 | 0.0% | 3 | `2 - Medium` (134,335); `3 - Low` (3,886); `1 - High` (3,491) |
| `urgency` | 0 | 0.0% | 3 | `2 - Medium` (134,094); `1 - High` (4,020); `3 - Low` (3,598) |
| `priority` | 0 | 0.0% | 4 | `3 - Moderate` (132,452); `4 - Low` (4,030); `2 - High` (2,972) |
| `assignment_group` | 14,213 | 10.0% | 78 | `Group 70` (43,474); `Group 25` (7,679); `Group 24` (6,752) |
| `assigned_to` | 27,496 | 19.4% | 234 | `Resolver 17` (10,590); `Resolver 13` (8,802); `Resolver 194` (3,515) |
| `knowledge` | 0 | 0.0% | 2 | `false` (116,349); `true` (25,363) |
| `u_priority_confirmation` | 0 | 0.0% | 2 | `false` (100,740); `true` (40,972) |
| `notify` | 0 | 0.0% | 2 | `Do Not Notify` (141,593); `Send Email` (119) |
| `problem_id` | 139,417 | 98.4% | 252 | `Problem ID  14` (184); `Problem ID  2` (147); `Problem ID  52` (82) |
| `rfc` | 140,721 | 99.3% | 181 | `CHG0000132` (20); `CHG0001230` (20); `CHG0000047` (18) |
| `vendor` | 141,468 | 99.8% | 4 | `code 8s` (167); `Vendor 1` (69); `Vendor 3` (6) |
| `caused_by` | 141,689 | 100.0% | 3 | `CHG0000097` (11); `CHG0000132` (7); `CHG0001327` (5) |
| `closed_code` | 714 | 0.5% | 17 | `code 6` (86,583); `code 7` (20,733); `code 9` (13,562) |
| `resolved_by` | 226 | 0.2% | 216 | `Resolved by 15` (15,421); `Resolved by 11` (12,050); `Resolved by 103` (5,360) |
| `resolved_at` | 3,141 | 2.2% | 18,505 | `3/6/2016 16:29` (93); `3/6/2016 16:28` (85); `3/6/2016 16:27` (83) |
| `closed_at` | 0 | 0.0% | 2,707 | `24/3/2016 18:59` (3,324); `24/3/2016 18:50` (2,846); `24/3/2016 18:40` (2,808) |

## Domínios das colunas de negócio

**`incident_state`** — `Active`: 38,716, `New`: 36,407, `Resolved`: 25,751, `Closed`: 24,985, `Awaiting User Info`: 14,642, `Awaiting Vendor`: 707, `Awaiting Problem`: 461, `Awaiting Evidence`: 38, `-100`: 5

**`active`** — `true`: 116,726, `false`: 24,986

**`made_sla`** — `true`: 132,497, `false`: 9,215

**`knowledge`** — `false`: 116,349, `true`: 25,363

**`u_priority_confirmation`** — `false`: 100,740, `true`: 40,972

**`contact_type`** — `Phone`: 140,462, `Self service`: 995, `Email`: 220, `IVR`: 18, `Direct opening`: 17

**`impact`** — `2 - Medium`: 134,335, `3 - Low`: 3,886, `1 - High`: 3,491

**`urgency`** — `2 - Medium`: 134,094, `1 - High`: 4,020, `3 - Low`: 3,598

**`priority`** — `3 - Moderate`: 132,452, `4 - Low`: 4,030, `2 - High`: 2,972, `1 - Critical`: 2,258

**`notify`** — `Do Not Notify`: 141,593, `Send Email`: 119

**`closed_code`** — `code 6`: 86,583, `code 7`: 20,733, `code 9`: 13,562, `code 8`: 5,646, `code 5`: 4,469, `code 1`: 3,265, `code 10`: 1,678, `code 11`: 1,493, `code 4`: 1,139, `code 16`: 1,091, `<nulo>`: 714, `code 3`: 608, `code 2`: 349, `code 15`: 183, `code 17`: 115, `code 13`: 59, `code 12`: 13, `code 14`: 12

## Datas (formato de origem `d/m/yyyy HH:MM`)

| Coluna | Não nulas | Falhas de parsing | Mínimo | Máximo |
|---|---:|---:|---|---|
| `opened_at` | 141,712 | 0 | 2016-02-29 01:16:00 | 2017-02-16 14:17:00 |
| `sys_created_at` | 88,636 | 0 | 2016-02-29 01:23:00 | 2017-01-27 16:59:00 |
| `sys_updated_at` | 141,712 | 0 | 2016-02-29 01:23:00 | 2017-02-18 15:00:00 |
| `resolved_at` | 138,571 | 0 | 2016-02-29 09:04:00 | 2017-02-17 00:47:00 |
| `closed_at` | 141,712 | 0 | 2016-02-29 17:47:00 | 2017-02-18 15:00:00 |

### Incidentes por mês de abertura

| Mês | Incidentes |
|---|---:|
| 2016-02 | 207 |
| 2016-03 | 8,995 |
| 2016-04 | 7,934 |
| 2016-05 | 7,508 |
| 2016-06 | 5 |
| 2016-07 | 14 |
| 2016-08 | 15 |
| 2016-09 | 12 |
| 2016-10 | 16 |
| 2016-11 | 26 |
| 2016-12 | 37 |
| 2017-01 | 94 |
| 2017-02 | 55 |

## Consistência no grão incidente

Última versão de cada `number` = maior `sys_mod_count` (desempate pelo `sys_updated_at` mais recente).

| Verificação | Resultado |
|---|---:|
| Incidentes (última versão) | 24,918 |
| Último estado = Closed | 24,918 |
| Último estado = Resolved | 0 |
| Último estado aberto (nem Resolved/Closed) | 0 |
| Sem `resolved_at` | 1,556 |
| `resolved_at` < `opened_at` | 0 |
| `closed_at` < `resolved_at` | 0 |
| `sys_created_at` nulo | 11,495 |
| `opened_at` diferente entre eventos do mesmo incidente | 0 |
| `made_sla` muda entre eventos do mesmo incidente | 9,114 |
| `assignment_group` muda entre eventos do mesmo incidente | 9,575 |

### Matriz impacto × urgência → prioridade (linhas)

| impact | urgency | priority | Linhas |
|---|---|---|---:|
| 1 - High | 1 - High | 1 - Critical | 2,258 |
| 1 - High | 2 - Medium | 2 - High | 1,233 |
| 2 - Medium | 1 - High | 2 - High | 1,739 |
| 2 - Medium | 2 - Medium | 3 - Moderate | 132,429 |
| 2 - Medium | 3 - Low | 4 - Low | 167 |
| 3 - Low | 1 - High | 3 - Moderate | 23 |
| 3 - Low | 2 - Medium | 4 - Low | 432 |
| 3 - Low | 3 - Low | 4 - Low | 3,431 |

### Horas de resolução (`resolved_at − opened_at`, grão incidente)

| Mín. | P50 | P90 | P99 | Máx. | Média |
|---:|---:|---:|---:|---:|---:|
| 0.0 | 22.1 | 381.5 | 2,843.4 | 8,070.2 | 178.2 |
