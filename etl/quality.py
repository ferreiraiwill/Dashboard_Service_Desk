"""Testes de qualidade do modelo estrela.

Cada teste é uma consulta SQL que devolve o número de linhas VIOLADORAS (0 = passou),
exceto os de reconciliação, que comparam contagens. São executados:
  * pelo ETL (etl/01_servicenow.py), que grava docs/data_quality.md;
  * pelo pytest (tests/test_quality.py), lendo os Parquet de data/processed/.
"""

from __future__ import annotations

from dataclasses import dataclass

import duckdb

# Volumes conhecidos da fonte (confirmados no profiling, docs/profiling.md).
EXPECTED_EVENTS = 141_712
EXPECTED_INCIDENTS = 24_918

FACT_FKS = {
    "fact_incident": {
        "priority_key": ("dim_priority", "priority_key"),
        "category_key": ("dim_category", "category_key"),
        "ci_key": ("dim_ci", "ci_key"),
        "channel_key": ("dim_channel", "channel_key"),
        "location_key": ("dim_location", "location_key"),
        "group_key": ("dim_group", "group_key"),
        "first_group_key": ("dim_group", "group_key"),
        "analyst_key": ("dim_analyst", "analyst_key"),
        "opened_date": ("dim_date", "date"),
        "resolved_date": ("dim_date", "date"),
        "closed_date": ("dim_date", "date"),
        "backlog_exit_date": ("dim_date", "date"),
    },
    "fact_incident_event": {
        "incident_number": ("fact_incident", "incident_number"),
        "state_key": ("dim_state", "state_key"),
        "group_key": ("dim_group", "group_key"),
        "analyst_key": ("dim_analyst", "analyst_key"),
        "updated_date": ("dim_date", "date"),
    },
    "fact_reassignment": {
        "incident_number": ("fact_incident", "incident_number"),
        "from_group_key": ("dim_group", "group_key"),
        "to_group_key": ("dim_group", "group_key"),
        "reassigned_date": ("dim_date", "date"),
    },
}

DIM_PKS = {
    "dim_date": "date",
    "dim_group": "group_key",
    "dim_analyst": "analyst_key",
    "dim_category": "category_key",
    "dim_priority": "priority_key",
    "dim_ci": "ci_key",
    "dim_channel": "channel_key",
    "dim_location": "location_key",
    "dim_state": "state_key",
}


@dataclass
class Check:
    group: str
    name: str
    sql: str  # deve devolver 1 inteiro: nº de violações
    expected: int = 0


def build_checks() -> list[Check]:
    checks: list[Check] = []

    # 1. Reconciliação com a fonte
    checks += [
        Check("Reconciliação", "fact_incident_event tem 1 linha por linha do CSV",
              f"SELECT ABS(COUNT(*) - {EXPECTED_EVENTS}) FROM fact_incident_event"),
        Check("Reconciliação", "fact_incident tem 1 linha por incidente distinto",
              f"SELECT ABS(COUNT(*) - {EXPECTED_INCIDENTS}) FROM fact_incident"),
        Check("Reconciliação", "Eventos somados por incidente = eventos totais",
              "SELECT ABS(SUM(event_count) - (SELECT COUNT(*) FROM fact_incident_event)) FROM fact_incident"),
    ]

    # 2. Unicidade e não-nulidade de chaves
    checks += [
        Check("Chaves", "fact_incident.incident_number único",
              "SELECT COUNT(*) - COUNT(DISTINCT incident_number) FROM fact_incident"),
        Check("Chaves", "fact_incident.incident_number não nulo",
              "SELECT COUNT(*) FROM fact_incident WHERE incident_number IS NULL"),
        Check("Chaves", "fact_incident_event.event_key único",
              "SELECT COUNT(*) - COUNT(DISTINCT event_key) FROM fact_incident_event"),
        Check("Chaves", "(incident_number, event_seq) único",
              "SELECT COUNT(*) FROM (SELECT incident_number, event_seq FROM fact_incident_event "
              "GROUP BY ALL HAVING COUNT(*) > 1)"),
        Check("Chaves", "fact_reassignment.reassignment_key único",
              "SELECT COUNT(*) - COUNT(DISTINCT reassignment_key) FROM fact_reassignment"),
    ]
    for dim, pk in DIM_PKS.items():
        checks.append(Check("Chaves", f"{dim}.{pk} único e não nulo",
                            f"SELECT COUNT(*) - COUNT(DISTINCT {pk}) FROM {dim}"))

    # 3. Integridade referencial (nenhum fato órfão; nulos só em datas opcionais)
    for fact, fks in FACT_FKS.items():
        for col, (dim, pk) in fks.items():
            checks.append(Check(
                "Integridade referencial", f"{fact}.{col} → {dim}.{pk}",
                f"SELECT COUNT(*) FROM {fact} f LEFT JOIN {dim} d ON d.{pk} = f.{col} "
                f"WHERE f.{col} IS NOT NULL AND d.{pk} IS NULL"))
    checks.append(Check(
        "Integridade referencial", "Chaves de dimensão dos fatos nunca nulas (usam -1)",
        "SELECT COUNT(*) FROM fact_incident WHERE priority_key IS NULL OR category_key IS NULL "
        "OR ci_key IS NULL OR channel_key IS NULL OR location_key IS NULL OR group_key IS NULL "
        "OR analyst_key IS NULL"))
    checks.append(Check(
        "Integridade referencial", "Todo incident_state da origem tem mapeamento explícito",
        "SELECT COUNT(*) FROM fact_incident_event f JOIN dim_state s USING (state_key) "
        "WHERE s.state_key = -1 AND s.incident_state <> '-100'"))

    # 4. Regras temporais
    checks += [
        Check("Datas", "opened_at ≤ resolved_at",
              "SELECT COUNT(*) FROM fact_incident WHERE resolved_at < opened_at"),
        Check("Datas", "resolved_at ≤ closed_at",
              "SELECT COUNT(*) FROM fact_incident WHERE closed_at < resolved_at"),
        Check("Datas", "opened_at e closed_at sempre preenchidos",
              "SELECT COUNT(*) FROM fact_incident WHERE opened_at IS NULL OR closed_at IS NULL"),
        Check("Datas", "Duração entre eventos nunca negativa",
              "SELECT COUNT(*) FROM fact_incident_event WHERE duration_hours < 0"),
        Check("Datas", "Somente o último evento tem duração nula",
              "SELECT COUNT(*) FROM fact_incident_event "
              "WHERE (duration_hours IS NULL) <> is_last_event"),
        Check("Datas", "dim_date contínua (sem dias faltando)",
              "SELECT (MAX(date) - MIN(date) + 1) - COUNT(*) FROM dim_date"),
    ]

    # 5. Regras de negócio
    checks += [
        Check("Negócio", "resolution_hours nulo somente quando não há resolved_at",
              "SELECT COUNT(*) FROM fact_incident WHERE (resolution_hours IS NULL) <> (resolved_at IS NULL)"),
        Check("Negócio", "Saída do backlog preenchida e nunca antes da abertura",
              "SELECT COUNT(*) FROM fact_incident WHERE backlog_exit_date IS NULL "
              "OR backlog_exit_date < opened_date"),
        Check("Negócio", "Rótulos de faixa coerentes com os contadores",
              "SELECT COUNT(*) FROM fact_incident WHERE (status_sla = 'Dentro do SLA') <> made_sla "
              "OR (faixa_reatribuicao = '0') <> (reassignment_count = 0)"),
        Check("Negócio", "made_sla sempre preenchido",
              "SELECT COUNT(*) FROM fact_incident WHERE made_sla IS NULL"),
        Check("Negócio", "Contadores não negativos",
              "SELECT COUNT(*) FROM fact_incident WHERE reassignment_count < 0 OR reopen_count < 0 "
              "OR group_handoffs < 0"),
        Check("Negócio", "Outliers (> P99) ≈ 1% dos incidentes resolvidos",
              "SELECT CASE WHEN SUM(is_outlier_p99::INT) BETWEEN 0.009 * COUNT(resolution_hours) "
              "AND 0.011 * COUNT(resolution_hours) THEN 0 ELSE 1 END FROM fact_incident"),
        Check("Negócio", "Prioridade segue a matriz impacto × urgência (sem combinações fora do padrão)",
              "SELECT COUNT(*) FROM dim_priority WHERE NOT ("
              "(impacto LIKE '1%' AND urgencia LIKE '1%' AND prioridade LIKE '1%') OR "
              "((impacto LIKE '1%' AND urgencia LIKE '2%') OR (impacto LIKE '2%' AND urgencia LIKE '1%')) AND prioridade LIKE '2%' OR "
              "((impacto LIKE '2%' AND urgencia LIKE '2%') OR (impacto LIKE '3%' AND urgencia LIKE '1%')) AND prioridade LIKE '3%' OR "
              "((impacto LIKE '2%' AND urgencia LIKE '3%') OR (impacto LIKE '3%' AND urgencia LIKE '2%') "
              "OR (impacto LIKE '3%' AND urgencia LIKE '3%')) AND prioridade LIKE '4%')"),
    ]
    return checks


def run_checks(con: duckdb.DuckDBPyConnection) -> list[tuple[Check, int]]:
    return [(c, int(con.execute(c.sql).fetchone()[0] or 0)) for c in build_checks()]


def null_profile(con: duckdb.DuckDBPyConnection, table: str) -> list[tuple[str, int, float]]:
    cols = [r[0] for r in con.execute(f"SELECT column_name FROM (DESCRIBE {table})").fetchall()]
    total = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    out = []
    for c in cols:
        n = con.execute(f'SELECT COUNT(*) - COUNT("{c}") FROM {table}').fetchone()[0]
        out.append((c, n, n / total if total else 0.0))
    return out
