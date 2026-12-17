# Medidas DAX — RouteMind Analytics

> Rotaluz Distribuição — empresa fictícia, dados simulados.

**DAX** (*Data Analysis Expressions*, expressões de análise de dados) é a linguagem de fórmulas do Power BI. Uma **medida** é um cálculo que se adapta aos filtros: a mesma medida `OTD %` mostra o OTD geral, de um CD ou de um mês, dependendo do que está selecionado na página.

**Como criar uma medida:** no Power BI, clique na tabela `_Medidas` (ver guia, passo 4) → **Página Inicial → Nova medida** → cole a fórmula → Enter. Depois, em **Ferramentas de medida**, ajuste o **formato** (porcentagem, moeda etc.) indicado em cada uma.

Os nomes de tabela abaixo seguem o nome que o Power BI dá ao importar as views do esquema `logistica` (ex.: `logistica vw_entregas`). Se o seu Power BI mostrar outro nome, ajuste na fórmula.

---

## 1. Nível de serviço (tabela `logistica vw_entregas`)

```dax
Total Entregas = COUNTROWS ( 'logistica vw_entregas' )
```
Formato: número inteiro.

```dax
OTD % = AVERAGE ( 'logistica vw_entregas'[flag_otd] )
```
Formato: porcentagem, 1 casa decimal. *Funciona porque `flag_otd` vale 1 (no prazo) ou 0: a média é o percentual.*

```dax
OTIF % = AVERAGE ( 'logistica vw_entregas'[flag_otif] )
```

```dax
Taxa de Atraso % = 1 - [OTD %]
```

```dax
Taxa de Ocorrências % = AVERAGE ( 'logistica vw_entregas'[flag_ocorrencia] )
```

```dax
Índice de Sucesso % = AVERAGE ( 'logistica vw_entregas'[flag_sucesso] )
```

```dax
Lead Time Médio (h) = AVERAGE ( 'logistica vw_entregas'[lead_time_horas] )
```
Formato: decimal, 1 casa.

```dax
Tempo Médio de Transporte (h) = AVERAGE ( 'logistica vw_entregas'[horas_transporte] )
```

```dax
Meta OTD = 0.90
```
*Meta de referência para comparar no gráfico (premissa do projeto).*

```dax
Entregas Atrasadas = CALCULATE ( [Total Entregas], 'logistica vw_entregas'[flag_otd] = 0 )
```

---

## 2. Custos (tabela `logistica vw_custos_mensais_veiculo`)

```dax
Custo Variável = SUM ( 'logistica vw_custos_mensais_veiculo'[custo_variavel] )
```
Formato: moeda R$, sem casas decimais.

```dax
Custo Fixo = SUM ( 'logistica vw_custos_mensais_veiculo'[custo_fixo] )
```

```dax
Depreciação = SUM ( 'logistica vw_custos_mensais_veiculo'[depreciacao] )
```

```dax
Custo Logístico Total = [Custo Variável] + [Custo Fixo] + [Depreciação]
```

```dax
Km Rodados = SUM ( 'logistica vw_custos_mensais_veiculo'[km] )
```

```dax
Custo por Entrega = DIVIDE ( [Custo Logístico Total], [Total Entregas] )
```
Formato: moeda R$, 2 casas. *`DIVIDE` evita erro de divisão por zero (devolve vazio).*

```dax
Custo por Km = DIVIDE ( [Custo Logístico Total], [Km Rodados] )
```

```dax
Custo Mês Anterior =
CALCULATE ( [Custo Logístico Total], DATEADD ( 'logistica calendario'[data], -1, MONTH ) )
```
*Exige que a tabela `calendario` esteja marcada como **tabela de datas** (guia, passo 3).*

```dax
Variação Custo vs Mês Anterior % =
DIVIDE ( [Custo Logístico Total] - [Custo Mês Anterior], [Custo Mês Anterior] )
```

---

## 3. Frota e viagens (tabela `logistica vw_viagens`)

```dax
Total Viagens = COUNTROWS ( 'logistica vw_viagens' )
```

```dax
Taxa de Ocupação % = AVERAGE ( 'logistica vw_viagens'[taxa_ocupacao] )
```

```dax
Viagens Abaixo de 50% =
DIVIDE (
    CALCULATE ( [Total Viagens], 'logistica vw_viagens'[taxa_ocupacao] < 0.5 ),
    [Total Viagens]
)
```

```dax
Entregas por Viagem = DIVIDE ( SUM ( 'logistica vw_viagens'[entregas_na_rota] ), [Total Viagens] )
```

```dax
Custo Variável por Km (viagens) =
DIVIDE ( SUM ( 'logistica vw_viagens'[custo_variavel] ), SUM ( 'logistica vw_viagens'[km_realizado] ) )
```

```dax
Veículos Utilizados = DISTINCTCOUNT ( 'logistica vw_viagens'[id_veiculo] )
```

```dax
Entregas por Veículo = DIVIDE ( SUM ( 'logistica vw_viagens'[entregas_na_rota] ), [Veículos Utilizados] )
```

---

## 4. Inteligência preditiva (tabela `logistica previsoes_atraso`)

```dax
Entregas Analisadas = COUNTROWS ( 'logistica previsoes_atraso' )
```

```dax
Entregas Alto Risco =
CALCULATE ( [Entregas Analisadas], 'logistica previsoes_atraso'[classe_risco] = "Alto" )
```

```dax
% Alto Risco = DIVIDE ( [Entregas Alto Risco], [Entregas Analisadas] )
```

```dax
Probabilidade Média de Atraso = AVERAGE ( 'logistica previsoes_atraso'[probabilidade_atraso] )
```

```dax
Atrasos Previstos =
CALCULATE ( [Entregas Analisadas], 'logistica previsoes_atraso'[probabilidade_atraso] >= 0.5 )
```
*O modelo marca "com risco de atraso" a partir de 50% de probabilidade.*

```dax
Atrasos Reais =
CALCULATE ( [Entregas Analisadas], 'logistica previsoes_atraso'[status_real] = "Atrasou" )
```

```dax
Taxa Real de Atraso = DIVIDE ( [Atrasos Reais], [Entregas Analisadas] )
```

```dax
Atrasos Avisados =
CALCULATE (
    [Entregas Analisadas],
    'logistica previsoes_atraso'[probabilidade_atraso] >= 0.5,
    'logistica previsoes_atraso'[status_real] = "Atrasou"
)
```

```dax
Recall do Modelo = DIVIDE ( [Atrasos Avisados], [Atrasos Reais] )
```
*Dos atrasos que aconteceram, quantos o modelo avisou antes.*

```dax
Precisão do Modelo = DIVIDE ( [Atrasos Avisados], [Atrasos Previstos] )
```
*Dos alertas de risco, quantos atrasaram de verdade.*

---

## 5. Medidas de texto para os títulos (opcional, deixa o dashboard "vivo")

```dax
Título OTD =
"OTD de " & FORMAT ( [OTD %], "0.0%" ) & " — meta de " & FORMAT ( [Meta OTD], "0%" )
```
*Use em **Título → fx (formatação condicional)** de um visual, para o título mudar com os filtros.*
