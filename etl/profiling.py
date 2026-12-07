"""Profiling do CSV bruto, antes de qualquer transformação.

Uso:
    python etl/profiling.py

Gera docs/profiling.md com: volume, granularidade, nulos e cardinalidade por coluna,
valores mais frequentes, parsing de datas e inconsistências que orientam o ETL.
"""

from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

import duckdb

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "data" / "raw" / "incident_event_log.csv"
OUT = ROOT / "docs" / "profiling.md"

DATE_COLS = ["opened_at", "sys_created_at", "sys_updated_at", "resolved_at", "closed_at"]
DATE_FMT = "%d/%m/%Y %H:%M"


def q(con: duckdb.DuckDBPyConnection, sql: str):
    return con.execute(sql).fetchall()


def scalar(con: duckdb.DuckDBPyConnection, sql: str):
    return con.execute(sql).fetchone()[0]


def main() -> int:
    con = duckdb.connect()
    # Tudo como texto para enxergar o dado como ele chega; '?' = nulo.
    con.execute(
        f"""
        CREATE TABLE raw AS
        SELECT * FROM read_csv('{CSV.as_posix()}', header = true, all_varchar = true,
                               nullstr = '?')
        """
    )

    cols = [r[0] for r in q(con, "SELECT column_name FROM (DESCRIBE raw)")]
    n_rows = scalar(con, "SELECT COUNT(*) FROM raw")
    n_inc = scalar(con, "SELECT COUNT(DISTINCT number) FROM raw")

    md: list[str] = []
    md.append("# Profiling — incident_event_log.csv\n")
    md.append(f"> Gerado por `etl/profiling.py` em {datetime.now():%Y-%m-%d %H:%M}. "
              "Lido com todas as colunas como texto e `?` tratado como nulo.\n")

    md.append("## Volume e granularidade\n")
    md.append("| Métrica | Valor |\n|---|---:|")
    md.append(f"| Linhas (eventos) | {n_rows:,} |")
    md.append(f"| Colunas | {len(cols)} |")
    md.append(f"| Incidentes distintos (`number`) | {n_inc:,} |")
    md.append(f"| Eventos por incidente (média) | {n_rows / n_inc:.2f} |")
    max_ev = scalar(con, "SELECT MAX(c) FROM (SELECT COUNT(*) c FROM raw GROUP BY number)")
    md.append(f"| Eventos por incidente (máx.) | {max_ev} |")
    dup_mod = scalar(con, """
        SELECT COUNT(*) FROM (
          SELECT number, sys_mod_count FROM raw GROUP BY ALL HAVING COUNT(*) > 1)""")
    md.append(f"| Pares (`number`, `sys_mod_count`) duplicados | {dup_mod:,} |")
    dup_full = n_rows - scalar(con, "SELECT COUNT(*) FROM (SELECT DISTINCT * FROM raw)")
    md.append(f"| Linhas 100% duplicadas | {dup_full:,} |")
    md.append("")
    md.append("**Leitura:** cada linha é uma atualização (evento) de um incidente, não um "
              "incidente. Para o grão *incidente* é preciso escolher a última versão de cada "
              "`number`.\n")

    # ---- Perfil por coluna
    md.append("## Perfil por coluna\n")
    md.append("| Coluna | Nulos | % nulos | Distintos | Exemplos (top 3) |")
    md.append("|---|---:|---:|---:|---|")
    for c in cols:
        nulls, distinct = q(con, f'SELECT COUNT(*) - COUNT("{c}"), COUNT(DISTINCT "{c}") FROM raw')[0]
        top = q(con, f'''SELECT "{c}", COUNT(*) n FROM raw WHERE "{c}" IS NOT NULL
                         GROUP BY 1 ORDER BY n DESC LIMIT 3''')
        ex = "; ".join(f"`{v}` ({n:,})" for v, n in top)
        md.append(f"| `{c}` | {nulls:,} | {nulls / n_rows:.1%} | {distinct:,} | {ex} |")
    md.append("")

    # ---- Domínios das colunas categóricas de negócio
    md.append("## Domínios das colunas de negócio\n")
    for c in ["incident_state", "active", "made_sla", "knowledge", "u_priority_confirmation",
              "contact_type", "impact", "urgency", "priority", "notify", "closed_code"]:
        vals = q(con, f'SELECT COALESCE("{c}", \'<nulo>\'), COUNT(*) FROM raw GROUP BY 1 ORDER BY 2 DESC')
        md.append(f"**`{c}`** — " + ", ".join(f"`{v}`: {n:,}" for v, n in vals[:20]) +
                  (" …" if len(vals) > 20 else "") + "\n")

    # ---- Datas
    md.append("## Datas (formato de origem `d/m/yyyy HH:MM`)\n")
    md.append("| Coluna | Não nulas | Falhas de parsing | Mínimo | Máximo |")
    md.append("|---|---:|---:|---|---|")
    for c in DATE_COLS:
        nn, fail, mn, mx = q(con, f"""
            SELECT COUNT("{c}"),
                   COUNT("{c}") - COUNT(TRY_STRPTIME("{c}", '{DATE_FMT}')),
                   MIN(TRY_STRPTIME("{c}", '{DATE_FMT}')),
                   MAX(TRY_STRPTIME("{c}", '{DATE_FMT}'))
            FROM raw""")[0]
        md.append(f"| `{c}` | {nn:,} | {fail:,} | {mn} | {mx} |")
    md.append("")

    # ---- Distribuição temporal de abertura (por mês), no grão incidente
    md.append("### Incidentes por mês de abertura\n")
    md.append("| Mês | Incidentes |\n|---|---:|")
    for m, n in q(con, f"""
        SELECT strftime(STRPTIME(opened_at, '{DATE_FMT}'), '%Y-%m') m, COUNT(DISTINCT number)
        FROM raw GROUP BY 1 ORDER BY 1"""):
        md.append(f"| {m} | {n:,} |")
    md.append("")

    # ---- Consistência no grão incidente (última versão por sys_mod_count)
    con.execute(f"""
        CREATE TABLE last AS
        SELECT * EXCLUDE (rn) FROM (
          SELECT *, ROW_NUMBER() OVER (
              PARTITION BY number
              ORDER BY TRY_CAST(sys_mod_count AS INT) DESC,
                       STRPTIME(sys_updated_at, '{DATE_FMT}') DESC) rn
          FROM raw) WHERE rn = 1
    """)
    checks = {
        "Incidentes (última versão)": "SELECT COUNT(*) FROM last",
        "Último estado = Closed": "SELECT COUNT(*) FROM last WHERE incident_state = 'Closed'",
        "Último estado = Resolved": "SELECT COUNT(*) FROM last WHERE incident_state = 'Resolved'",
        "Último estado aberto (nem Resolved/Closed)":
            "SELECT COUNT(*) FROM last WHERE incident_state NOT IN ('Resolved','Closed')",
        "Sem `resolved_at`": "SELECT COUNT(*) FROM last WHERE resolved_at IS NULL",
        "`resolved_at` < `opened_at`": f"""SELECT COUNT(*) FROM last WHERE
            STRPTIME(resolved_at,'{DATE_FMT}') < STRPTIME(opened_at,'{DATE_FMT}')""",
        "`closed_at` < `resolved_at`": f"""SELECT COUNT(*) FROM last WHERE
            STRPTIME(closed_at,'{DATE_FMT}') < STRPTIME(resolved_at,'{DATE_FMT}')""",
        "`sys_created_at` nulo": "SELECT COUNT(*) FROM last WHERE sys_created_at IS NULL",
        "`opened_at` diferente entre eventos do mesmo incidente":
            "SELECT COUNT(*) FROM (SELECT number FROM raw GROUP BY 1 HAVING COUNT(DISTINCT opened_at) > 1)",
        "`made_sla` muda entre eventos do mesmo incidente":
            "SELECT COUNT(*) FROM (SELECT number FROM raw GROUP BY 1 HAVING COUNT(DISTINCT made_sla) > 1)",
        "`assignment_group` muda entre eventos do mesmo incidente":
            "SELECT COUNT(*) FROM (SELECT number FROM raw GROUP BY 1 HAVING COUNT(DISTINCT assignment_group) > 1)",
    }
    md.append("## Consistência no grão incidente\n")
    md.append("Última versão de cada `number` = maior `sys_mod_count` "
              "(desempate pelo `sys_updated_at` mais recente).\n")
    md.append("| Verificação | Resultado |\n|---|---:|")
    for k, sql in checks.items():
        md.append(f"| {k} | {scalar(con, sql):,} |")
    md.append("")

    md.append("### Matriz impacto × urgência → prioridade (linhas)\n")
    md.append("| impact | urgency | priority | Linhas |\n|---|---|---|---:|")
    for i, u, p, n in q(con, "SELECT impact, urgency, priority, COUNT(*) FROM raw GROUP BY ALL ORDER BY ALL"):
        md.append(f"| {i} | {u} | {p} | {n:,} |")
    md.append("")

    md.append("### Horas de resolução (`resolved_at − opened_at`, grão incidente)\n")
    p = q(con, f"""
        WITH h AS (SELECT date_diff('minute', STRPTIME(opened_at,'{DATE_FMT}'),
                              STRPTIME(resolved_at,'{DATE_FMT}')) / 60.0 AS hrs
                   FROM last WHERE resolved_at IS NOT NULL)
        SELECT MIN(hrs), quantile_cont(hrs, 0.5), quantile_cont(hrs, 0.9),
               quantile_cont(hrs, 0.99), MAX(hrs), AVG(hrs) FROM h""")[0]
    md.append("| Mín. | P50 | P90 | P99 | Máx. | Média |\n|---:|---:|---:|---:|---:|---:|")
    md.append("| " + " | ".join(f"{v:,.1f}" for v in p) + " |\n")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(md), encoding="utf-8")
    print(f"[ok] {OUT.relative_to(ROOT)} ({n_rows:,} linhas, {n_inc:,} incidentes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
