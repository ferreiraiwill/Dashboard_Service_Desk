"""Baixa e extrai o dataset bruto (UCI 498 — Incident management process enriched event log).

Uso:
    python etl/00_download.py

Idempotente: se o zip já existe e o hash confere, não baixa de novo.
O dado bruto fica em data/raw/ e nunca é versionado no Git.
"""

from __future__ import annotations

import hashlib
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"

URL = (
    "https://archive.ics.uci.edu/static/public/498/"
    "incident+management+process+enriched+event+log.zip"
)
ZIP_PATH = RAW_DIR / "incident+management+process+enriched+event+log.zip"
CSV_NAME = "incident_event_log.csv"
EXPECTED_SHA256 = "6294e29a311647306bfdfc85783f7df66517c197b9cd49aa5ee36ba9c525d1d6"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    if ZIP_PATH.exists() and sha256(ZIP_PATH) == EXPECTED_SHA256:
        print(f"[ok] zip já presente e íntegro: {ZIP_PATH.name}")
    else:
        print(f"[..] baixando {URL}")
        urllib.request.urlretrieve(URL, ZIP_PATH)
        digest = sha256(ZIP_PATH)
        if digest != EXPECTED_SHA256:
            print(f"[erro] hash inesperado: {digest}", file=sys.stderr)
            return 1
        print("[ok] download concluído e hash conferido")

    csv_path = RAW_DIR / CSV_NAME
    if not csv_path.exists():
        with zipfile.ZipFile(ZIP_PATH) as zf:
            zf.extract(CSV_NAME, RAW_DIR)
        print(f"[ok] extraído: {csv_path.relative_to(ROOT)}")
    else:
        print(f"[ok] CSV já extraído: {csv_path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
