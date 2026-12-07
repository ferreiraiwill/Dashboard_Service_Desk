# Operação de Service Desk — onde o SLA quebra e por quê?

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![DuckDB](https://img.shields.io/badge/DuckDB-SQL-FFF000?logo=duckdb&logoColor=black)
![Power BI](https://img.shields.io/badge/Power%20BI-PBIP%20%2F%20TMDL-F2C811?logo=powerbi&logoColor=black)
![Testes](https://img.shields.io/badge/testes%20de%20qualidade-57%20aprovados-2ea44f)
![Dado](https://img.shields.io/badge/dado-real%2C%20anonimizado-blue)

> **Projeto 1 de 5** do portfólio de BI para Managed Services.
> Dado **real e anonimizado** do log de auditoria de uma instância **ServiceNow**.

![Visão executiva](docs/img/01_visao_executiva.png)

## O problema

O gestor de um Service Desk precisa responder toda semana: **estamos cumprindo o SLA? Onde ele quebra, e por quê?**
Este projeto transforma o log bruto do ServiceNow (uma linha por *atualização*, não por incidente)
num modelo estrela pronto para responder a isso. O resultado é um relatório Power BI com SLA, MTTR,
backlog, reabertura, reatribuição entre grupos e uso da base de conhecimento.

## Principais achados

> Números do período completo (24.918 incidentes, fev/2016 a fev/2017). Foram calculados em SQL sobre o
> modelo estrela e conferidos, um a um, contra as medidas DAX do relatório.
> A meta de SLA de 80% é uma premissa: o dataset não traz a meta contratual.

1. **Reatribuição é o principal fator de quebra de SLA.** Incidentes resolvidos sem trocar de grupo
   cumprem o SLA em **78%** dos casos, com mediana de **0,7 h**. Com 4 ou mais reatribuições,
   o SLA cai para **19%** e a mediana sobe para **239 h**.
   O ping-pong se concentra em poucos pares: **Group 20 ⇄ Group 70** somam 1.870 trocas e **Group 70 ⇄ Group 39**, 1.406.
   Os incidentes que vão de Group 70 para Group 20 cumprem o SLA em só **36,6%** dos casos, com mediana de 167 h.
   → *Ação:* revisar o roteamento inicial e os critérios de aceite desses pares de grupos.
2. **Os incidentes críticos e altos quase nunca cumprem o SLA:** 1,9% e 0,5%, contra 64,5% dos moderados.
   → *Ação:* revisar se a meta de SLA para P1/P2 é factível ou se falta escalonamento automático.
3. **Esperar pelo usuário custa caro.** 23% dos incidentes passam por um estado "Aguardando…"
   (usuário, fornecedor, problema) e cumprem o SLA em apenas **29%** dos casos, contra 74% dos demais.
   A espera ocupa **39%** do tempo de atendimento. Quem aguarda fornecedor fica, em média, **1.046 h** nesse estado.
   → *Ação:* avaliar se o relógio do SLA deveria pausar nesses estados (prática comum no ServiceNow).
4. **A base de conhecimento aparece onde o problema é difícil, e isso não prova que ela piora o atendimento.**
   Incidentes com artigo têm SLA de 27% contra 70%, porque o artigo é usado nos casos complexos.
   É uma correlação, não uma causa. O relatório compara categorias equivalentes antes de concluir.

## O relatório

Relatório **bilíngue (inglês padrão / português)**: uma capa e sete páginas em **1920 × 1080** no Power BI Desktop, salvas como **PBIP** (relatório em PBIR e modelo em TMDL, ambos texto e versionados).
O público são os **gestores das áreas**: toda página tem formatação condicional que mostra, de imediato, o que está na meta e o que pede ação.

| Página | Responde | |
|---|---|---|
| **Capa** | Pergunta de negócio, os quatro KPIs do período, leitura rápida e entrada no relatório | [captura](docs/img/00_capa.png) |
| **Visão executiva** | SLA vs. meta, MTTR, backlog, reabertura e reatribuição, com tendência semanal | [captura](docs/img/01_visao_executiva.png) |
| **SLA por grupo** | Matriz grupo × prioridade com status por cor e drill até o analista; ranking de onde o SLA quebra em volume | [captura](docs/img/02_sla_por_grupo.png) |
| **Fluxo do incidente** | Quanto tempo o chamado passa em cada estado e o custo da espera | [captura](docs/img/03_fluxo_incidente.png) |
| **Ping-pong** | Pares de grupos com mais trocas e o efeito das reatribuições no SLA e no MTTR | [captura](docs/img/04_ping_pong.png) |
| **Base de conhecimento** | Uso do artigo e a comparação por categoria (correlação ≠ causa) | [captura](docs/img/05_base_conhecimento.png) |
| **Detalhe do incidente** | Drill-through (oculta na navegação): linha do tempo de eventos de um incidente | [captura](docs/img/06_detalhe_incidente.png) |
| **Sobre** | Fonte, método, atualização, limitações e legenda de cores | [captura](docs/img/07_sobre.png) |

<table>
<tr><td><img src="docs/img/00_capa.png" alt="Capa"></td><td><img src="docs/img/01_visao_executiva.png" alt="Visão executiva"></td></tr>
<tr><td><img src="docs/img/02_sla_por_grupo.png" alt="SLA por grupo"></td><td><img src="docs/img/04_ping_pong.png" alt="Ping-pong"></td></tr>
<tr><td><img src="docs/img/03_fluxo_incidente.png" alt="Fluxo do incidente"></td><td><img src="docs/img/06_detalhe_incidente.png" alt="Detalhe do incidente"></td></tr>
</table>

**Idioma:** o switch de bandeiras (🇺🇸 ⇄ 🇧🇷), na capa e na navegação, leva à mesma página no outro idioma.
O gerador monta cada página duas vezes (EN e PT). Cada página filtra a tabela desconectada `dim_idioma`, e as
medidas de texto (subtítulos dos cartões, título e status do incidente) respondem no idioma da página, com números
formatados em `en-US` no inglês. Os rótulos que vêm dos dados usam colunas `_en` criadas no ETL
([dicionário](docs/data_dictionary.md#colunas-em-inglês-switch-de-idioma)). A versão PT fica fora das abas e só é
acessada pelo switch. O separador decimal dos valores numéricos e os nomes de mês nos eixos seguem o idioma de quem
abre o relatório no Power BI Service (no Desktop, o do modelo, pt-BR). [Visão executiva em PT](docs/img/01_visao_executiva_pt.png).

**Modelo semântico:** 73 medidas DAX em 9 pastas de exibição, todas com descrição. O catálogo completo está em
[`docs/medidas_dax.md`](docs/medidas_dax.md), gerado a partir do TMDL. Outras escolhas de modelagem:
medidas implícitas desabilitadas, chaves técnicas ocultas, `dim_date` marcada como tabela de datas e
ordenação por colunas numéricas (meses, dias, prioridade, estados).

**Validação:** os KPIs do relatório foram conferidos contra o SQL (SLA 63,42%, MTTR 178,2 h,
mediana 22,1 h, P90 381,5 h, 17.914 trocas). A consulta mais pesada, o backlog diário com aging,
roda em **127 ms** no motor do Power BI, bem abaixo do limite de 1 s por visual.

**Design:** moldura azul-marinho, tela branca, navegação lateral entre páginas e cards cinza-claro
sem borda. Azul-marinho (`#274C77`) é o valor medido, cinza tracejado é a meta e azul-aço (`#6096BA`)
são os títulos. Não há eixo duplo. Os botões de navegação e a segmentação de prioridade (botões sem o
número, "Crítica" a "Baixa") têm efeito de mouse: creme ao passar o mouse e amarelo (`#F3DE8A`) ao clicar
ou quando selecionados. A marca "Service Desk" volta à capa. No rodapé, o ícone do LinkedIn é um botão para o perfil do autor,
separado do nome por uma linha vertical. O fundo da capa é um SVG gerado pelo próprio script. O relatório inteiro (layout, tema e formatação) é gerado por
[`tools/gerar_relatorio.py`](tools/gerar_relatorio.py), versionado e reprodutível.

**Formatação condicional para decisão:** verde = na meta, âmbar = atenção, vermelho = crítico. O status
sempre vem com número, ícone (✔ ▲ ✖) ou rótulo, nunca só pela cor. As regras ficam no DAX (medidas
`Nível …` e `Cor …`), então mudar uma meta atualiza todas as páginas de uma vez.

| Onde | O que a cor mostra |
|---|---|
| Incidentes por semana | Coluna âmbar quando a semana passa da média do período; linha média tracejada com rótulos de dados |
| Cartões de KPI | Valor e linha de apoio de SLA, MTTR, reabertura e reatribuição contra a meta |
| Barras de SLA e MTTR | Cada barra pintada pelo próprio status (prioridade, faixa de reatribuição, espera, artigo) |
| Matriz e tabelas | Fundo da célula de SLA e MTTR; barras de dados no volume fora do SLA e nas trocas |
| Fluxo do incidente | Estados de espera em âmbar, separados dos estados de atendimento |
| Detalhe do incidente | Resultado do SLA; intervalos de 24 h ou mais sem atualização (âmbar) e 72 h ou mais (vermelho) |

**Metas de referência:** o dataset não traz as metas contratuais. As metas abaixo são premissas, ajustáveis
na pasta `9. Metas (premissas)` do modelo:

| Indicador | Meta | Atenção | Crítico |
|---|---|---|---|
| SLA | ≥ 80% | até 15 p.p. abaixo | mais de 15 p.p. abaixo |
| MTTR mediano | ≤ 24 h | até 48 h | acima de 48 h |
| Reabertura | ≤ 2% | até 3% | acima de 3% |
| Reatribuição média | ≤ 0,8 | até 1,0 | acima de 1,0 |

**Correção encontrada no caminho:** as taxas (`SLA %`, reabertura, reatribuição etc.) ficavam vazias quando
o valor real era 0%. Isso escondia justamente os piores casos, como grupos com 0% de SLA em incidentes
críticos. Agora o numerador soma `+ 0` e o 0% aparece.

## Status

- [x] Download reprodutível com verificação de hash
- [x] Profiling da fonte ([`docs/profiling.md`](docs/profiling.md))
- [x] ETL Python + DuckDB → modelo estrela em Parquet
- [x] Testes de qualidade automatizados ([`docs/data_quality.md`](docs/data_quality.md))
- [x] Dicionário de dados ([`docs/data_dictionary.md`](docs/data_dictionary.md))
- [x] Modelo semântico Power BI (PBIP/TMDL) com medidas documentadas ([`docs/medidas_dax.md`](docs/medidas_dax.md))
- [x] Relatório com 7 páginas, incluindo drill-through e página "Sobre"
- [x] Capturas de tela
- [ ] GIF de navegação e publicação no Power BI Service

## Arquitetura

```mermaid
flowchart LR
    A["UCI 498<br/>incident_event_log.csv<br/>141.712 linhas"] -->|etl/00_download.py| B["data/raw/"]
    B -->|"etl/sql/*.sql<br/>DuckDB"| C["Modelo estrela<br/>data/processed/*.parquet"]
    C -->|etl/quality.py| D["57 testes<br/>docs/data_quality.md"]
    C --> E["Power BI Desktop<br/>PBIP / TMDL"]
    E --> F["Power BI Service"]
```

## Modelo estrela

```mermaid
erDiagram
    fact_incident ||--o{ fact_incident_event : "incident_number"
    fact_incident ||--o{ fact_reassignment : "incident_number"
    dim_date ||--o{ fact_incident : "opened_date (ativa) / resolved_date / closed_date"
    dim_priority ||--o{ fact_incident : priority_key
    dim_category ||--o{ fact_incident : category_key
    dim_group ||--o{ fact_incident : group_key
    dim_analyst ||--o{ fact_incident : analyst_key
    dim_ci ||--o{ fact_incident : ci_key
    dim_channel ||--o{ fact_incident : channel_key
    dim_location ||--o{ fact_incident : location_key
    dim_state ||--o{ fact_incident_event : state_key
    dim_group ||--o{ fact_reassignment : "from_group_key / to_group_key"
```

| Tabela | Grão | Linhas |
|---|---|---:|
| `fact_incident` | 1 incidente (última versão do `number`) | 24.918 |
| `fact_incident_event` | 1 atualização do incidente, com duração até a próxima | 141.712 |
| `fact_reassignment` | 1 troca de grupo (origem → destino) | 17.914 |
| 9 dimensões | `dim_date`, `dim_group`, `dim_analyst`, `dim_category`, `dim_priority`, `dim_ci`, `dim_channel`, `dim_location`, `dim_state` | — |

**Decisões de modelagem que dá para defender:**
- **Reconstrução do incidente:** o log tem uma linha por atualização. O incidente é a versão com maior
  `sys_mod_count` (`ROW_NUMBER() OVER (PARTITION BY number ORDER BY sys_mod_count DESC)`).
- **Datas role-playing:** uma única `dim_date` com relação ativa em `opened_date` e inativas em
  `resolved_date`/`closed_date`, ativadas nas medidas com `USERELATIONSHIP`.
- **Ordem dos eventos por tempo, não por contador:** 5 pares (`number`, `sys_mod_count`) se repetem na
  origem. A ordem cronológica garante que nenhuma duração entre eventos fique negativa, e isso é testado.
- **Membro "Não informado" (-1)** em todas as dimensões, para que nenhum fato fique órfão.
- **`fact_reassignment` separada** para a matriz grupo de origem × destino, sem relações bidirecionais.

Detalhes em [`docs/data_dictionary.md`](docs/data_dictionary.md).

## Qualidade de dados

O ETL só termina com sucesso se as **53 regras** de qualidade passarem. O pytest roda essas regras
e mais 4 testes que corrompem dados de propósito para provar que as regras detectam o erro. Os grupos de regra:
reconciliação com a fonte (linhas e incidentes), unicidade de chaves, integridade referencial de todas as FKs,
ordem das datas, calendário contínuo e regras de negócio (por exemplo, a prioridade seguir a matriz impacto × urgência).
Resultado e % de nulos por coluna em [`docs/data_quality.md`](docs/data_quality.md). Profiling da
fonte em [`docs/profiling.md`](docs/profiling.md).

## Como reproduzir

```bash
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt   # Linux/Mac: .venv/bin/pip
python etl/00_download.py      # baixa e confere o hash do dataset (UCI)
python etl/profiling.py        # opcional: regenera docs/profiling.md
python etl/01_servicenow.py    # gera data/processed/*.parquet + docs/data_quality.md (~2 s)
python -m pytest -q            # 57 testes
```

Depois, abra `pbip/ServiceDesk.pbip` no Power BI Desktop. Em **Transformar dados → Editar parâmetros**,
aponte `PastaDados` para a sua pasta `data/processed/` e clique em **Atualizar**.

Para regenerar o catálogo de medidas após editar o modelo: `python tools/gerar_doc_medidas.py`.
Para regenerar o relatório (layout e formatação), com o Power BI Desktop fechado: `python tools/gerar_relatorio.py`.

## Estrutura

```
├── etl/
│   ├── 00_download.py        # download idempotente com verificação SHA-256
│   ├── profiling.py          # profiling da fonte → docs/profiling.md
│   ├── 01_servicenow.py      # orquestra o SQL, exporta Parquet, roda a qualidade
│   ├── quality.py            # testes de qualidade (usados pelo ETL e pelo pytest)
│   └── sql/                  # 01_stg → 02_dims → 03/04_fatos → 05_dim_date
├── tests/test_quality.py
├── pbip/
│   ├── ServiceDesk.pbip      # abra este arquivo no Power BI Desktop
│   ├── ServiceDesk.SemanticModel/   # modelo em TMDL (tabelas, relações, 73 medidas)
│   └── ServiceDesk.Report/          # relatório em PBIR (7 páginas, tema)
├── tools/gerar_doc_medidas.py      # TMDL → docs/medidas_dax.md
├── tools/gerar_relatorio.py        # gera o relatório PBIR (layout, tema, formatação condicional)
├── docs/                     # profiling, qualidade, dicionário, medidas, capturas
└── data/raw|processed/       # fora do Git (reprodutível)
```

## Limitações do dado

- **Período:** 98% dos incidentes foram abertos entre 29/02 e 31/05/2016. De junho/2016 a fevereiro/2017
  há só uma cauda de poucas dezenas por mês. As tendências usam as 13 semanas completas, de 29/02 a 29/05/2016
  (`dim_date[is_main_period]`).
- **Meta de SLA:** 80% é uma premissa do portfólio, ajustável na medida `Meta SLA %`.
- **Todos os incidentes estão fechados.** Por isso o backlog é sempre histórico ("aberto na data X").
- **1.556 incidentes fechados sem `resolved_at`** ficam fora do MTTR e são mantidos nas contagens.
- **SLA:** o dataset traz só o resultado (`made_sla`), sem a meta em horas por prioridade nem as pausas do relógio.
- **Fechamento em lote:** 3.114 incidentes foram fechados em 24/03/2016, o que sugere uma rotina de fechamento automático.
  O tempo em "Resolvido" (cerca de 5 dias até o fechamento automático) é separado do tempo de atendimento.
- **Anonimização:** grupos, analistas, categorias e locais são códigos (`Group 56`), sem semântica de negócio.
- `cmdb_ci` vem vazio em 99,7% dos eventos, então a análise por item de configuração é limitada.

## Fonte e licença

- **Dataset:** Amaral, C., Fantinato, M., & Peres, S. (2018). *Incident management process enriched
  event log* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C57S4H, sob licença
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). O dado não é redistribuído neste repositório.
- **Código e documentação:** [MIT](LICENSE).
