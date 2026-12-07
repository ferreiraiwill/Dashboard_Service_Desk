# Portfólio BI — Projeto 1: Operação de Service Desk (ServiceNow)

## Contexto
Projeto 1 de 5 do portfólio Power BI para vaga de BI Analyst em Managed Services.
Público: gestor técnico de BI. Idioma: português do Brasil.
Dataset: UCI 498 — Incident management process enriched event log (ServiceNow, real, anonimizado).
Cada projeto do portfólio vive em um repositório próprio com esta mesma estrutura.

## Regras
- Nunca editar arquivos em data/raw/. Toda transformação sai em data/processed/ (Parquet).
- ETL em Python + DuckDB; lógica de conjunto em arquivos .sql (etl/sql/, executados em ordem).
- Nomes: tabelas fact_* e dim_*, colunas em snake_case, medidas em português com espaço.
- Dimensões com chave substituta inteira e membro -1 = "Não informado".
- Toda medida DAX tem descrição e fica numa pasta de exibição.
- Antes de transformar uma fonte nova, fazer profiling e gravar em docs/.
- Cada etapa termina com testes de qualidade (etl/quality.py) e o resultado em docs/data_quality.md.
- Não inventar colunas: confirmar nomes em docs/profiling.md / docs/data_dictionary.md antes de usar.
- Power BI salvo como PBIP (TMDL) em pbip/.

## Comandos
- Ambiente: python -m venv .venv && .venv\Scripts\pip install -r requirements.txt
- Dado bruto: python etl/00_download.py
- Profiling: python etl/profiling.py
- ETL + qualidade: python etl/01_servicenow.py
- Testes: python -m pytest -q
- Catálogo de medidas (após editar o modelo): python tools/gerar_doc_medidas.py
- Relatório (layout, tema, formatação condicional): python tools/gerar_relatorio.py (Desktop fechado)
- Regra de cor: status sempre via medidas 'Nível …'/'Cor …' no DAX; metas são premissas na pasta 9. Metas
- Power BI: abrir pbip/ServiceDesk.pbip; parâmetro PastaDados aponta para data/processed/
