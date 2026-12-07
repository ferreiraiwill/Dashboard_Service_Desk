"""ETL do Projeto 1 — Operação de Service Desk (ServiceNow, UCI 498).

Uso:
    python etl/00_download.py      # obtém o dado bruto (uma vez)
    python etl/01_servicenow.py    # gera o modelo estrela em data/processed/*.parquet

Etapas:
  1. Executa, em ordem, os arquivos etl/sql/*.sql num DuckDB em memória
     (staging tipado -> dimensões -> fatos -> calendário).
  2. Exporta cada tabela dim_* / fact_* para Parquet (zstd).
  3. Roda os testes de qualidade (etl/quality.py) e grava docs/data_quality.md.
     Sai com código 1 se algum teste falhar.
"""

from __future__ import annotations

import sys
import time
from datetime import datetime
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parent))
from quality import null_profile, run_checks  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "data" / "raw" / "incident_event_log.csv"
SQL_DIR = ROOT / "etl" / "sql"
OUT_DIR = ROOT / "data" / "processed"
QUALITY_MD = ROOT / "docs" / "data_quality.md"

TABLES = [
    "fact_incident", "fact_incident_event", "fact_reassignment",
    "dim_date", "dim_group", "dim_analyst", "dim_category", "dim_priority",
    "dim_ci", "dim_channel", "dim_location", "dim_state",
]


def run_sql(con: duckdb.DuckDBPyConnection) -> None:
    for f in sorted(SQL_DIR.glob("*.sql")):
        t0 = time.perf_counter()
        sql = f.read_text(encoding="utf-8").replace("${CSV_PATH}", CSV.as_posix())
        con.execute(sql)
        print(f"[ok] {f.name} ({time.perf_counter() - t0:.2f}s)")


def export(con: duckdb.DuckDBPyConnection) -> dict[str, tuple[int, int]]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    stats = {}
    for t in TABLES:
        path = OUT_DIR / f"{t}.parquet"
        con.execute(f"COPY {t} TO '{path.as_posix()}' (FORMAT parquet, COMPRESSION zstd)")
        stats[t] = (con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0], path.stat().st_size)
    return stats


def write_quality_report(con, results, stats) -> None:
    passed = sum(1 for c, v in results if v == c.expected)
    md = [
        "# Qualidade de dados — Projeto 1 (Service Desk)\n",
        f"> Gerado por `etl/01_servicenow.py` em {datetime.now():%Y-%m-%d %H:%M}. "
        "Reexecute o ETL para atualizar. Os mesmos testes rodam no `pytest`.\n",
        f"**Resultado: {passed}/{len(results)} testes aprovados.**\n",
        "## Testes\n",
        "| Grupo | Teste | Violações | Status |",
        "|---|---|---:|:---:|",
    ]
    for c, v in results:
        md.append(f"| {c.group} | {c.name} | {v:,} | {'✅' if v == c.expected else '❌'} |")

    md += ["", "## Tabelas geradas (`data/processed/`)\n",
           "| Tabela | Linhas | Tamanho (KB) |", "|---|---:|---:|"]
    for t, (n, size) in stats.items():
        md.append(f"| `{t}` | {n:,} | {size / 1024:,.0f} |")

    md += ["", "## % de nulos — `fact_incident`\n",
           "Nulos esperados: datas de resolução (incidentes fechados sem `resolved_at` na origem) "
           "e atributos opcionais do ServiceNow (`problem_id`, `rfc`, `vendor`, `caused_by`).\n",
           "| Coluna | Nulos | % |", "|---|---:|---:|"]
    for col, n, pct in null_profile(con, "fact_incident"):
        md.append(f"| `{col}` | {n:,} | {pct:.1%} |")

    QUALITY_MD.parent.mkdir(parents=True, exist_ok=True)
    QUALITY_MD.write_text("\n".join(md) + "\n", encoding="utf-8")


def main() -> int:
    if not CSV.exists():
        print(f"[erro] {CSV} não encontrado. Rode antes: python etl/00_download.py", file=sys.stderr)
        return 1

    t0 = time.perf_counter()
    con = duckdb.connect()
    run_sql(con)
    stats = export(con)
    for t, (n, size) in stats.items():
        print(f"     {t:<22} {n:>9,} linhas  {size / 1024:>8,.0f} KB")

    results = run_checks(con)
    write_quality_report(con, results, stats)
    failed = [(c, v) for c, v in results if v != c.expected]
    print(f"[{'ok' if not failed else 'FALHA'}] qualidade: "
          f"{len(results) - len(failed)}/{len(results)} testes aprovados -> {QUALITY_MD.relative_to(ROOT)}")
    for c, v in failed:
        print(f"     ❌ {c.group} | {c.name}: {v}")
    print(f"[ok] ETL concluído em {time.perf_counter() - t0:.1f}s")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
