"""Gera docs/medidas_dax.md a partir do TMDL do modelo (fonte única da verdade).

Uso:
    python tools/gerar_doc_medidas.py

Lê pbip/ServiceDesk.SemanticModel/definition/tables/_Medidas.tmdl e lista cada medida com
pasta de exibição, formato, descrição e a expressão DAX. Falha se alguma medida não tiver
descrição ou pasta (regra do projeto).
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TMDL = ROOT / "pbip" / "ServiceDesk.SemanticModel" / "definition" / "tables" / "_Medidas.tmdl"
OUT = ROOT / "docs" / "medidas_dax.md"


def parse(text: str) -> list[dict]:
    measures, desc, cur = [], [], None
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("\t///"):
            desc.append(line.strip()[3:].strip())
        elif m := re.match(r"\tmeasure (.+?) =\s*(.*)$", line):
            name = m.group(1).strip("'").replace("''", "'")
            expr = [m.group(2)] if m.group(2) else []
            i += 1
            while i < len(lines) and lines[i].startswith("\t\t\t"):
                expr.append(lines[i][3:])
                i += 1
            cur = {"name": name, "desc": " ".join(desc), "expr": "\n".join(expr).strip(),
                   "folder": "", "format": ""}
            measures.append(cur)
            desc = []
            continue
        elif cur and (m := re.match(r"\t\t(displayFolder|formatString): (.+)$", line)):
            cur["folder" if m.group(1) == "displayFolder" else "format"] = m.group(2).strip()
        elif not line.startswith("\t\t"):
            desc = [] if not line.startswith("\t///") else desc
        i += 1
    return measures


def main() -> int:
    ms = parse(TMDL.read_text(encoding="utf-8"))
    missing = [m["name"] for m in ms if not m["desc"] or not m["folder"]]
    md = ["# Medidas DAX", "",
          f"> Gerado por `tools/gerar_doc_medidas.py` a partir do TMDL. {len(ms)} medidas, todas com "
          "descrição e pasta de exibição (tabela `_Medidas`).", ""]
    folders: dict[str, list[dict]] = {}
    for m in ms:
        folders.setdefault(m["folder"], []).append(m)
    md.append("| Pasta | Medidas |\n|---|---:|")
    md += [f"| {f} | {len(v)} |" for f, v in sorted(folders.items())]
    for f, v in sorted(folders.items()):
        md += ["", f"## {f}", ""]
        for m in v:
            md += [f"### {m['name']}", "", m["desc"], ""]
            if m["format"]:
                md += [f"Formato: `{m['format']}`", ""]
            md += ["```dax", m["expr"], "```", ""]
    OUT.write_text("\n".join(md), encoding="utf-8")
    print(f"[ok] {OUT.relative_to(ROOT)}: {len(ms)} medidas em {len(folders)} pastas")
    if missing:
        print(f"[erro] medidas sem descrição/pasta: {missing}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
