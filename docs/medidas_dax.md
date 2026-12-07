# Medidas DAX

> Gerado por `tools/gerar_doc_medidas.py` a partir do TMDL. 50 medidas, todas com descrição e pasta de exibição (tabela `_Medidas`).

| Pasta | Medidas |
|---|---:|
| 1. Volume | 3 |
| 2. SLA | 5 |
| 3. Tempo de resolução | 5 |
| 4. Backlog | 4 |
| 5. Retrabalho e ping-pong | 8 |
| 6. Base de conhecimento | 6 |
| 7. Fluxo do incidente | 6 |
| 8. Rótulos e cores | 13 |

## 1. Volume

### Incidentes

Quantidade de incidentes. Pela relação ativa, o filtro de data aplica a data de ABERTURA.

Formato: `#,0`

```dax
COUNTROWS ( fact_incident )
```

### Incidentes Resolvidos

Incidentes pela data de RESOLUÇÃO (ativa a relação inativa resolved_date → dim_date).

Formato: `#,0`

```dax
CALCULATE (
    [Incidentes],
    USERELATIONSHIP ( fact_incident[resolved_date], dim_date[date] ),
    NOT ISBLANK ( fact_incident[resolved_date] )
)
```

### Incidentes Fechados

Incidentes pela data de FECHAMENTO (relação inativa closed_date → dim_date).

Formato: `#,0`

```dax
CALCULATE (
    [Incidentes],
    USERELATIONSHIP ( fact_incident[closed_date], dim_date[date] )
)
```


## 2. SLA

### Incidentes no SLA

Incidentes que cumpriram o SLA (made_sla da última versão).

Formato: `#,0`

```dax
CALCULATE ( [Incidentes], fact_incident[made_sla] = TRUE () )
```

### Incidentes Fora do SLA

Incidentes que violaram o SLA.

Formato: `#,0`

```dax
CALCULATE ( [Incidentes], fact_incident[made_sla] = FALSE () )
```

### SLA %

Percentual de incidentes que cumpriram o SLA.

Formato: `0.0%`

```dax
DIVIDE ( [Incidentes no SLA], [Incidentes] )
```

### Meta SLA %

Meta de SLA adotada como premissa do portfólio (o dataset não informa a meta contratual).

Formato: `0%`

```dax
0.80
```

### SLA vs Meta (p.p.)

Diferença entre o SLA e a meta, em pontos percentuais.

Formato: `+0.0;-0.0;0.0`

```dax
IF ( NOT ISBLANK ( [SLA %] ), ( [SLA %] - [Meta SLA %] ) * 100 )
```


## 3. Tempo de resolução

### MTTR (h)

Tempo médio de resolução (abertura → resolução), em horas. Sensível a outliers: ver a mediana.

Formato: `#,0.0`

```dax
AVERAGE ( fact_incident[resolution_hours] )
```

### MTTR Mediana (h)

Mediana do tempo de resolução, em horas. Métrica principal: a distribuição é muito assimétrica.

Formato: `#,0.0`

```dax
MEDIAN ( fact_incident[resolution_hours] )
```

### MTTR P90 (h)

Percentil 90 do tempo de resolução, em horas.

Formato: `#,0`

```dax
PERCENTILE.INC ( fact_incident[resolution_hours], 0.9 )
```

### MTTR sem Outliers (h)

MTTR excluindo o 1% de incidentes mais demorados (acima do P99).

Formato: `#,0.0`

```dax
CALCULATE ( [MTTR (h)], fact_incident[is_outlier_p99] = FALSE () )
```

### Incidentes sem Resolução

Incidentes fechados sem data de resolução na origem (fora do MTTR).

Formato: `#,0`

```dax
CALCULATE ( [Incidentes], ISBLANK ( fact_incident[resolved_at] ) )
```


## 4. Backlog

### Backlog na Data

Incidentes abertos no fim do dia: abertos até a data e ainda não resolvidos (sem resolução, vale o fechamento).

Formato: `#,0`

```dax
VAR _Data = MAX ( dim_date[date] )
RETURN
    CALCULATE (
        [Incidentes],
        REMOVEFILTERS ( dim_date ),
        fact_incident[opened_date] <= _Data,
        fact_incident[backlog_exit_date] > _Data
    )
```

### Backlog Médio Diário

Média do backlog diário no período selecionado (só dias dentro do intervalo coberto pelos dados).

Formato: `#,0`

```dax
VAR _Inicio = CALCULATE ( MIN ( fact_incident[opened_date] ), REMOVEFILTERS () )
VAR _Fim = CALCULATE ( MAX ( fact_incident[backlog_exit_date] ), REMOVEFILTERS () )
RETURN
    AVERAGEX (
        FILTER ( VALUES ( dim_date[date] ), dim_date[date] >= _Inicio && dim_date[date] <= _Fim ),
        [Backlog na Data]
    )
```

### Backlog Pico

Maior backlog diário no período selecionado.

Formato: `#,0`

```dax
VAR _Inicio = CALCULATE ( MIN ( fact_incident[opened_date] ), REMOVEFILTERS () )
VAR _Fim = CALCULATE ( MAX ( fact_incident[backlog_exit_date] ), REMOVEFILTERS () )
RETURN
    MAXX (
        FILTER ( VALUES ( dim_date[date] ), dim_date[date] >= _Inicio && dim_date[date] <= _Fim ),
        [Backlog na Data]
    )
```

### Aging Médio do Backlog (dias)

Idade média, em dias, dos incidentes em backlog na data.

Formato: `#,0.0`

```dax
VAR _Data = MAX ( dim_date[date] )
RETURN
    CALCULATE (
        AVERAGEX ( fact_incident, DATEDIFF ( fact_incident[opened_date], _Data, DAY ) ),
        REMOVEFILTERS ( dim_date ),
        fact_incident[opened_date] <= _Data,
        fact_incident[backlog_exit_date] > _Data
    )
```


## 5. Retrabalho e ping-pong

### Taxa de Reabertura %

Percentual de incidentes reabertos ao menos uma vez.

Formato: `0.0%`

```dax
DIVIDE ( CALCULATE ( [Incidentes], fact_incident[reopen_count] > 0 ), [Incidentes] )
```

### Incidentes Reabertos

Incidentes reabertos ao menos uma vez.

Formato: `#,0`

```dax
CALCULATE ( [Incidentes], fact_incident[reopen_count] > 0 )
```

### Reatribuições

Total de reatribuições (no detalhe, as do incidente em foco).

Formato: `#,0`

```dax
SUM ( fact_incident[reassignment_count] )
```

### Reatribuição Média

Média de reatribuições por incidente (contador do ServiceNow).

Formato: `#,0.00`

```dax
AVERAGE ( fact_incident[reassignment_count] )
```

### % com Reatribuição

Percentual de incidentes com ao menos uma reatribuição.

Formato: `0.0%`

```dax
DIVIDE ( CALCULATE ( [Incidentes], fact_incident[reassignment_count] > 0 ), [Incidentes] )
```

### Trocas de Grupo

Trocas de grupo entre atualizações consecutivas (origem → destino). Filtros de incidente chegam via fact_incident.

Formato: `#,0`

```dax
COUNTROWS ( fact_reassignment )
```

### SLA % dos Incidentes com Troca

SLA dos incidentes que tiveram as trocas no contexto (ex.: um par origem → destino).

Formato: `0.0%`

```dax
CALCULATE (
    [SLA %],
    TREATAS ( VALUES ( fact_reassignment[incident_number] ), fact_incident[incident_number] )
)
```

### MTTR Mediana dos Incidentes com Troca (h)

Mediana do tempo de resolução dos incidentes que tiveram as trocas no contexto.

Formato: `#,0.0`

```dax
CALCULATE (
    [MTTR Mediana (h)],
    TREATAS ( VALUES ( fact_reassignment[incident_number] ), fact_incident[incident_number] )
)
```


## 6. Base de conhecimento

### % com Base de Conhecimento

Percentual de incidentes com artigo da base de conhecimento.

Formato: `0.0%`

```dax
DIVIDE ( CALCULATE ( [Incidentes], fact_incident[knowledge] = TRUE () ), [Incidentes] )
```

### SLA % com Artigo

SLA dos incidentes com artigo da base de conhecimento.

Formato: `0.0%`

```dax
CALCULATE ( [SLA %], fact_incident[knowledge] = TRUE () )
```

### SLA % sem Artigo

SLA dos incidentes sem artigo.

Formato: `0.0%`

```dax
CALCULATE ( [SLA %], fact_incident[knowledge] = FALSE () )
```

### MTTR Mediana com Artigo (h)

Mediana do tempo de resolução com artigo.

Formato: `#,0.0`

```dax
CALCULATE ( [MTTR Mediana (h)], fact_incident[knowledge] = TRUE () )
```

### MTTR Mediana sem Artigo (h)

Mediana do tempo de resolução sem artigo.

Formato: `#,0.0`

```dax
CALCULATE ( [MTTR Mediana (h)], fact_incident[knowledge] = FALSE () )
```

### Diferença MTTR Mediana com vs sem Artigo (h)

Positivo = incidentes com artigo demoram mais. Correlação, não causa: o artigo tende a aparecer nos casos difíceis.

Formato: `+#,0.0;-#,0.0;0.0`

```dax
[MTTR Mediana com Artigo (h)] - [MTTR Mediana sem Artigo (h)]
```


## 7. Fluxo do incidente

### Horas em Estado

Total de horas entre atualizações, atribuído ao estado do evento.

Formato: `#,0`

```dax
SUM ( fact_incident_event[duration_hours] )
```

### Incidentes no Estado

Incidentes que passaram pelo estado.

Formato: `#,0`

```dax
DISTINCTCOUNT ( fact_incident_event[incident_number] )
```

### Horas Médias por Incidente no Estado

Horas médias que um incidente que passa pelo estado fica nele.

Formato: `#,0.0`

```dax
DIVIDE ( [Horas em Estado], [Incidentes no Estado] )
```

### Horas Medianas por Passagem

Mediana da duração de cada passagem pelo estado.

Formato: `#,0.0`

```dax
MEDIAN ( fact_incident_event[duration_hours] )
```

### % Passou por Espera

Percentual de incidentes que passaram por algum estado Aguardando…

Formato: `0.0%`

```dax
DIVIDE ( CALCULATE ( [Incidentes], fact_incident[had_waiting_state] = TRUE () ), [Incidentes] )
```

### % do Tempo em Espera

Parcela do tempo de atendimento (antes da resolução) gasta em estados de espera.

Formato: `0.0%`

```dax
DIVIDE (
    CALCULATE ( [Horas em Estado], dim_state[fase] = "Em espera" ),
    CALCULATE ( [Horas em Estado], dim_state[fase] IN { "Aberto", "Em espera" } )
)
```


## 8. Rótulos e cores

### Subtítulo Incidentes

Texto de apoio do cartão de incidentes.

```dax
FORMAT ( [Incidentes Fora do SLA], "#,0" ) & " fora do SLA"
```

### Subtítulo SLA

Distância do SLA para a meta, com ícone (status nunca só por cor).

```dax
VAR _Dif = [SLA vs Meta (p.p.)]
RETURN
    IF (
        NOT ISBLANK ( _Dif ),
        IF ( _Dif >= 0, "▲ ", "▼ " ) & FORMAT ( ABS ( _Dif ), "0.0" ) & " p.p. "
            & IF ( _Dif >= 0, "acima", "abaixo" ) & " da meta"
    )
```

### Subtítulo MTTR

Texto de apoio do cartão de MTTR.

```dax
"Média " & FORMAT ( [MTTR (h)], "#,0" ) & " h · P90 " & FORMAT ( [MTTR P90 (h)], "#,0" ) & " h"
```

### Subtítulo Backlog

Texto de apoio do cartão de backlog.

```dax
"Pico de " & FORMAT ( [Backlog Pico], "#,0" ) & " incidentes"
```

### Subtítulo Reabertura

Texto de apoio do cartão de reabertura.

```dax
FORMAT ( [Incidentes Reabertos], "#,0" ) & " incidentes reabertos"
```

### Subtítulo Reatribuição

Texto de apoio do cartão de reatribuição.

```dax
FORMAT ( [% com Reatribuição], "0%" ) & " com reatribuição"
```

### Cor Status SLA

Cor do texto de status do SLA (verde = na meta, vermelho = abaixo).

```dax
IF ( NOT ISBLANK ( [SLA %] ), IF ( [SLA %] >= [Meta SLA %], "#006C10", "#DC3C3D" ) )
```

### Cor Fundo SLA

Fundo condicional da matriz: verde na meta, âmbar até 15 p.p. abaixo, vermelho mais de 15 p.p. abaixo.

```dax
VAR _Sla = [SLA %]
RETURN
    SWITCH (
        TRUE (),
        ISBLANK ( _Sla ), BLANK (),
        _Sla >= [Meta SLA %], "#D7F2DC",
        _Sla >= [Meta SLA %] - 0.15, "#FDEFC7",
        "#F9D4D4"
    )
```

### Título do Incidente

Título dinâmico da página de detalhe.

```dax
"Incidente " & SELECTEDVALUE ( fact_incident[incident_number], "— selecione um incidente" )
```

### Prioridade do Incidente

Prioridade do incidente em foco. Usa RELATED porque o filtro de drill-through está na fato e não chega à dimensão.

```dax
IF ( HASONEVALUE ( fact_incident[incident_number] ), MAXX ( fact_incident, RELATED ( dim_priority[prioridade] ) ), "—" )
```

### Grupo Final do Incidente

Grupo final do incidente em foco (RELATED a partir da fato, pelo mesmo motivo).

```dax
IF ( HASONEVALUE ( fact_incident[incident_number] ), MAXX ( fact_incident, RELATED ( dim_group[group_name] ) ), "—" )
```

### Status SLA do Incidente

Resultado de SLA do incidente selecionado.

```dax
SELECTEDVALUE ( fact_incident[status_sla], "—" )
```

### Período dos Dados

Intervalo de abertura coberto pelo dataset.

```dax
"Abertos de " & FORMAT ( CALCULATE ( MIN ( fact_incident[opened_date] ), REMOVEFILTERS () ), "dd/MM/yyyy" )
    & " a " & FORMAT ( CALCULATE ( MAX ( fact_incident[opened_date] ), REMOVEFILTERS () ), "dd/MM/yyyy" )
```
