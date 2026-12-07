"""Testes de qualidade sobre os Parquet gerados pelo ETL.

Uso:
    python etl/01_servicenow.py && python -m pytest -q
"""

from __future__ import annotations

import sys
from pathlib import Path

import duckdb
import pytest

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
sys.path.insert(0, str(ROOT / "etl"))

from quality import build_checks, run_checks  # noqa: E402

TABLES = [p.stem for p in PROCESSED.glob("*.parquet")]

pytestmark = pytest.mark.skipif(
    "fact_incident" not in TABLES,
    reason="Parquet ausente: rode `python etl/01_servicenow.py` antes dos testes.",
)


def load(con: duckdb.DuckDBPyConnection) -> duckdb.DuckDBPyConnection:
    for t in TABLES:
        con.execute(f"CREATE TABLE {t} AS SELECT * FROM '{(PROCESSED / t).as_posix()}.parquet'")
    return con


@pytest.fixture(scope="module")
def con():
    c = load(duckdb.connect())
    yield c
    c.close()


@pytest.mark.parametrize("check", build_checks(), ids=lambda c: f"{c.group}: {c.name}")
def test_check(con, check):
    violations = con.execute(check.sql).fetchone()[0] or 0
    assert violations == check.expected, f"{check.name}: {violations} violações"


# ---- Os testes detectam problemas de verdade? (dados corrompidos de propósito)

def _failed_names(con) -> set[str]:
    return {c.name for c, v in run_checks(con) if v != c.expected}


def test_detecta_incidente_duplicado():
    c = load(duckdb.connect())
    c.execute("INSERT INTO fact_incident SELECT * FROM fact_incident LIMIT 1")
    assert "fact_incident.incident_number único" in _failed_names(c)


def test_detecta_fato_orfao():
    c = load(duckdb.connect())
    c.execute("UPDATE fact_incident SET group_key = 99999 WHERE rowid = 0")
    assert "fact_incident.group_key → dim_group.group_key" in _failed_names(c)


def test_detecta_datas_fora_de_ordem():
    c = load(duckdb.connect())
    c.execute("UPDATE fact_incident SET resolved_at = opened_at - INTERVAL 1 DAY "
              "WHERE resolved_at IS NOT NULL AND rowid < 3")
    assert "opened_at ≤ resolved_at" in _failed_names(c)


def test_detecta_buraco_no_calendario():
    c = load(duckdb.connect())
    c.execute("DELETE FROM dim_date WHERE date = DATE '2016-04-15'")
    assert "dim_date contínua (sem dias faltando)" in _failed_names(c)
