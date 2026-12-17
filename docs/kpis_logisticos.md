# Os 14 KPIs logísticos do RouteMind Analytics

> ⚠️ **Dados fictícios e simulados.** A Rotaluz Distribuição não existe. Os números abaixo vêm da base simulada do projeto (dez/2024 a nov/2026, 38.336 entregas) e servem para demonstrar o método de análise.

**Onde está o cálculo de cada KPI:**

| Ferramenta | Arquivo |
|---|---|
| Regras de negócio (base de todos os KPIs) | `sql/03_views/01_criar_views.sql` |
| Cálculo em SQL | `sql/02_consultas/04_kpis.sql` |
| Cálculo em Python | `src/analytics/kpis.py` (rodar: `python -m src.analytics.kpis`) |

Os resultados em SQL e em Python foram conferidos e **são idênticos**.

---

## Painel-resumo

| # | KPI | Resultado | Leitura rápida |
|---|---|---|---|
| 01 | OTIF | **76,2%** | 🔴 1 em cada 4 entregas falha em prazo ou quantidade |
| 02 | OTD | **77,7%** | 🔴 Abaixo das metas usuais de 90%+ em distribuição B2B |
| 03 | Lead time médio | **90,6 h** (~3,8 dias) | Puxado para cima por Contagem (153 h) |
| 04 | Custo por entrega | **R$ 490,51** | Custo completo: variável + fixo + depreciação |
| 05 | Custo por km | **R$ 2,95** | Carreta custa 2,8x o VUC por km |
| 06 | Taxa de atraso | **22,3%** | Concentrada em MG, Centro-Oeste e RJ |
| 07 | Taxa de ocorrências | **16,5%** | "Fora da janela de recebimento" lidera |
| 08 | Produtividade por veículo | **0,9 a 2,1 entregas/dia** | Frota ociosa em Cajamar e SJP |
| 09 | Taxa de ocupação | **60,2%** | 🔴 Carretas rodam com 22% |
| 10 | Desempenho por CD | Contagem: **60,5%** de OTD | 🔴 Principal gargalo |
| 11 | Desempenho por região | MG: **56,1%** / Grande SP: **93,0%** | Diferença de 37 pontos |
| 12 | Evolução mensal dos custos | ~R$ 780 mil/mês | Picos em janeiro (IPVA) |
| 13 | Tempo médio de entrega | **17,8 h** de transporte | Média distorcida por rotas longas (mediana: 7,7 h) |
| 14 | Índice de sucesso | **96,0%** | Bom, mas esconde o problema de prazo |

---

## 01. OTIF — *On Time In Full* (no prazo e completo)

**Fórmula**
```
OTIF = entregas no prazo E com a quantidade completa ÷ total de entregas × 100
```

**Conceito.** É o indicador mais exigente de nível de serviço: a entrega só "conta" se chegou **até a data prometida** e **sem falta de mercadoria**. Uma entrega no prazo, mas com avaria, falha no OTIF.

**SQL**
```sql
SELECT ROUND(100 * AVG(flag_otif), 1) AS otif_perc
FROM logistica.vw_entregas;
```

**Python**
```python
def otif(entregas):
    return entregas["flag_otif"].mean() * 100
```

**Importância.** É o KPI que o **cliente** enxerga. Grandes redes varejistas costumam ter metas de OTIF em contrato e aplicar multas quando o fornecedor não atinge.

**Interpretação gerencial.** OTIF de **76,2%**: cerca de 1 em cada 4 entregas decepciona o cliente. A diferença para o OTD (77,7%) é pequena (1,5 ponto), o que mostra que **o problema da Rotaluz é prazo, não quantidade**. A prioridade é atacar atrasos.

---

## 02. OTD — *On Time Delivery* (entrega no prazo)

**Fórmula**
```
OTD = entregas realizadas até a data prometida ÷ total de entregas × 100
```

**Conceito.** Mede só a pontualidade. A entrega precisa ter acontecido (status *Entregue* ou *Parcial*) e a data de chegada precisa ser **menor ou igual** à data prometida. Falhas (*Não entregue*, *Devolvida*) contam como fora do prazo.

**SQL**
```sql
SELECT ROUND(100 * AVG(flag_otd), 1) AS otd_perc
FROM logistica.vw_entregas;
```

**Python**
```python
def otd(entregas):
    return entregas["flag_otd"].mean() * 100
```

**Importância.** É o termômetro diário da operação de transporte e a base para cobrar transportadoras e roteirizadores.

**Interpretação gerencial.** **77,7%** no geral, mas a média esconde realidades muito diferentes: **93,0%** na Grande SP contra **56,1%** em Minas Gerais (KPI 11). Melhorar o OTD geral passa por resolver poucas regiões.

---

## 03. Lead time de entrega

**Fórmula**
```
Lead time = data e hora da chegada ao cliente − data e hora do pedido
```

**Conceito.** Tempo total do ciclo, do momento em que o cliente faz o pedido até receber: inclui separação no CD, espera pela expedição, transporte e descarga.

**SQL**
```sql
SELECT ROUND(AVG(lead_time_horas), 1) AS lead_time_medio_horas
FROM logistica.vw_entregas;
```

**Python**
```python
def lead_time_medio_horas(entregas):
    return entregas["lead_time_horas"].mean()
```

**Importância.** Define o prazo que a empresa consegue prometer comercialmente e o estoque que o cliente precisa manter.

**Interpretação gerencial.** **90,6 horas** (cerca de 3,8 dias) em média. Em Contagem, sobe para **153,5 horas** (6,4 dias), mais que o dobro de Cajamar (72,0 h). Parte disso é distância (rotas para o Centro-Oeste), parte é **espera por veículo** no CD.

---

## 04. Custo por entrega

**Fórmula**
```
Custo por entrega = custo logístico total ÷ número de entregas
Custo logístico total = custos variáveis + custos fixos + depreciação
```

**Conceito.** Quanto custa, em média, levar um pedido até o cliente, considerando **todos** os custos da frota.

**SQL**
```sql
SELECT SUM(custo_variavel + custo_fixo + depreciacao)
       / (SELECT COUNT(*) FROM logistica.vw_entregas) AS custo_por_entrega
FROM logistica.vw_custos_mensais_veiculo;
```

**Python**
```python
def custo_por_entrega(custos, entregas):
    return custo_total(custos) / len(entregas)
```

**Importância.** Base para formar o preço do frete e avaliar se vale atender clientes pequenos ou distantes.

**Interpretação gerencial.** **R$ 490,51** por entrega. Como a depreciação e os custos fixos existem mesmo com o veículo parado, **mais entregas por viagem** (consolidação) reduzem esse número diretamente.

---

## 05. Custo por quilômetro

**Fórmula**
```
Custo por km = custo logístico total ÷ km rodados
```

**Conceito.** Custo de cada km percorrido pela frota. Permite comparar veículos e rotas de tamanhos diferentes.

**SQL**
```sql
SELECT SUM(custo_variavel + custo_fixo + depreciacao) / SUM(km) AS custo_por_km
FROM logistica.vw_custos_mensais_veiculo;
```

**Python**
```python
def custo_por_km(custos):
    return custo_total(custos) / custos["km"].sum()
```

**Importância.** É o indicador clássico de gestão de frota, usado para comparar frota própria com frota terceirizada.

**Interpretação gerencial.** **R$ 2,95/km** no custo completo. Só no custo variável, a Carreta custa **R$ 3,67/km** contra **R$ 1,32/km** do VUC (2,8 vezes mais). Usar carreta para carga pequena é o desperdício mais caro da operação (ver KPI 09).

---

## 06. Taxa de entregas atrasadas

**Fórmula**
```
Taxa de atraso = 100% − OTD
```

**Conceito.** O "lado negativo" do OTD: percentual de entregas que não chegaram no prazo (atrasadas ou com falha).

**SQL**
```sql
SELECT ROUND(100 * (1 - AVG(flag_otd)), 1) AS taxa_atraso_perc
FROM logistica.vw_entregas;
```

**Python**
```python
def taxa_atraso(entregas):
    return 100 - otd(entregas)
```

**Importância.** Comunicar o problema pelo lado negativo costuma mobilizar mais a equipe: "22 de cada 100 clientes receberam atrasado".

**Interpretação gerencial.** **22,3%**, o que equivale a cerca de **8.500 entregas atrasadas** em 24 meses. A taxa piora em novembro e dezembro (pico de volume, chuva e feriados).

---

## 07. Taxa de ocorrências

**Fórmula**
```
Taxa de ocorrências = entregas com pelo menos uma ocorrência ÷ total de entregas × 100
```

**Conceito.** Mede a frequência de problemas registrados na rua: fora da janela de recebimento, trânsito, avaria, cliente ausente, recusa, endereço incorreto e quebra de veículo.

**SQL**
```sql
SELECT ROUND(100 * AVG(flag_ocorrencia), 1) AS taxa_ocorrencias_perc
FROM logistica.vw_entregas;
```

**Python**
```python
def taxa_ocorrencias(entregas):
    return entregas["flag_ocorrencia"].mean() * 100
```

**Importância.** As ocorrências são as **causas registradas** dos atrasos: é o ponto de partida para o Pareto e o Ishikawa (Etapa 11).

**Interpretação gerencial.** **16,5%** das entregas tiveram ocorrência. No Centro-Oeste, a taxa dobra (**32,1%**). O tipo mais comum é **"fora da janela de recebimento"**, um problema de **planejamento** (horário de saída e sequência de paradas), não de execução.

---

## 08. Produtividade por veículo

**Fórmula**
```
Entregas por veículo por dia útil = total de entregas ÷ nº de veículos ÷ dias úteis
km por veículo por dia útil       = km rodados ÷ nº de veículos ÷ dias úteis
```

**Conceito.** Quanto cada veículo produz por dia de trabalho. Mostra se a frota está bem dimensionada.

**SQL**
```sql
SELECT tipo_veiculo,
       SUM(entregas_na_rota)::NUMERIC / COUNT(DISTINCT id_veiculo) / 500 AS entregas_por_veiculo_dia
FROM logistica.vw_viagens
GROUP BY tipo_veiculo;      -- 500 = dias úteis do período
```

**Python**
```python
def produtividade_por_veiculo(viagens, dias_uteis):
    ...  # ver src/analytics/kpis.py
```

**Importância.** Veículo parado também gera custo (depreciação, seguro, IPVA). Baixa produtividade indica **frota ociosa**; produtividade no limite indica **gargalo**.

**Interpretação gerencial.** De **0,9 a 2,1 entregas por veículo por dia útil**, um patamar baixo para distribuição urbana. Por CD, os veículos de Cajamar e de São José dos Pinhais ficam em rota cerca de **6,6 horas por dia útil**, enquanto os de Contagem ficam **24 horas por dia** (rotas longas, sem folga). **A frota está mal distribuída**: sobra em SP e PR e falta em MG.

---

## 09. Taxa de ocupação dos veículos

**Fórmula**
```
Ocupação da viagem = MAIOR valor entre (peso carregado ÷ capacidade em kg)
                                    e (volume carregado ÷ capacidade em m³)
```

**Conceito.** Quanto da capacidade do veículo foi usada. Considera peso **e** volume, porque o que "enche" primeiro limita a carga (carga leve e volumosa enche pelo volume).

**SQL**
```sql
SELECT ROUND(100 * AVG(taxa_ocupacao), 1) AS ocupacao_perc
FROM logistica.vw_viagens;
```

**Python**
```python
def taxa_ocupacao(viagens):
    return viagens["taxa_ocupacao"].mean() * 100
```

**Importância.** Ocupação baixa significa pagar por capacidade que não é usada: diesel, pedágio por eixo e depreciação de um veículo maior que o necessário.

**Interpretação gerencial.** **60,2%** de ocupação média, mas as **carretas rodam com 22,4%**, e **98,8% das viagens de carreta saem com menos da metade da capacidade**. Trocar carretas por Trucks nessas rotas é a ação de redução de custo mais imediata.

---

## 10. Desempenho por centro de distribuição

**Fórmula.** Os KPIs de serviço (OTD, OTIF, ocorrências, lead time) calculados **por CD**.

**SQL**
```sql
SELECT nome_cd, ROUND(100 * AVG(flag_otd), 1) AS otd_perc
FROM logistica.vw_entregas
GROUP BY nome_cd;
```

**Python**
```python
desempenho_por(entregas, "nome_cd")
```

**Importância.** Permite comparar unidades, identificar boas práticas e direcionar investimento.

**Interpretação gerencial.**

| CD | OTD | Ocorrências | Lead time |
|---|---|---|---|
| Contagem | **60,5%** 🔴 | 25,0% | 153,5 h |
| São José dos Pinhais | 82,3% | 15,4% | 68,6 h |
| Cajamar | 83,2% | 13,5% | 72,0 h |

Contagem está **23 pontos abaixo** dos outros CDs, e a tendência é de **piora** (de 67% no fim de 2024 para 43% no último trimestre). Contagem atende 24% dos pedidos com 20% da frota, incluindo as rotas mais longas.

---

## 11. Desempenho por região

**Fórmula.** Os KPIs de serviço calculados **por região de entrega**.

**SQL**
```sql
SELECT nome_regiao, ROUND(100 * AVG(flag_otd), 1) AS otd_perc
FROM logistica.vw_entregas
GROUP BY nome_regiao;
```

**Python**
```python
desempenho_por(entregas, "nome_regiao")
```

**Importância.** Mostra onde o problema está geograficamente e orienta decisões de malha (novo CD, transportadora parceira, revisão de prazos).

**Interpretação gerencial.** Minas Gerais (**56,1%**), Centro-Oeste (**64,3%**) e Rio de Janeiro (**69,0%**) puxam o OTD para baixo. A Grande SP, perto do maior CD, chega a **93,0%**. Para MG e Centro-Oeste, a causa principal é **capacidade de frota em Contagem**; para o RJ, **trânsito e distância** (440 km em rota de mesmo dia).

---

## 12. Evolução mensal dos custos logísticos

**Fórmula**
```
Custo do mês = variável + fixo + depreciação
Variação = custo do mês ÷ custo do mês anterior − 1
```

**SQL** (função de janela `LAG`)
```sql
SELECT mes, custo_total,
       custo_total / LAG(custo_total) OVER (ORDER BY mes) - 1 AS variacao
FROM logistica.vw_kpis_mensais;
```

**Python** (`pct_change` faz o mesmo que o `LAG`)
```python
evolucao_mensal_custos(custos)
```

**Importância.** Acompanha o orçamento e mostra se o custo cresce no mesmo ritmo do volume ou mais rápido.

**Interpretação gerencial.** Cerca de **R$ 780 mil por mês**, com **picos em janeiro** (cerca de R$ 1,1 milhão) por causa do **IPVA e licenciamento** pagos de uma vez. Para análise de tendência, o ideal é olhar o custo **sem** esse efeito sazonal, ou o custo por entrega.

---

## 13. Tempo médio de entrega (transporte)

**Fórmula**
```
Tempo de transporte = data e hora da chegada ao cliente − data e hora da saída do CD
```

**Conceito.** Diferente do lead time (KPI 03), mede **só o tempo na rua**, sem a espera no CD.

**SQL**
```sql
SELECT ROUND(AVG(horas_transporte), 1) AS media,
       PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY horas_transporte) AS mediana
FROM logistica.vw_entregas;
```

**Python**
```python
def tempo_medio_entrega_horas(entregas):
    return entregas["horas_transporte"].mean()
```

**Importância.** Separa o problema do **transporte** do problema do **CD**: se o lead time é alto mas o transporte é rápido, o gargalo está na expedição.

**Interpretação gerencial.** Média de **17,8 h**, mas **mediana de 7,7 h**: poucas rotas muito longas (Cuiabá, 85 h) puxam a média para cima. **Quando média e mediana são tão diferentes, a mediana descreve melhor a entrega "típica"** (veremos isso na Etapa 7).

---

## 14. Índice de entregas realizadas com sucesso

**Fórmula**
```
Índice de sucesso = entregas com status "Entregue" ÷ total de entregas × 100
```

**Conceito.** Percentual de entregas concluídas sem falha (não entregue ou devolvida) e sem falta (parcial), **independentemente do prazo**.

**SQL**
```sql
SELECT ROUND(100 * AVG(flag_sucesso), 1) AS indice_sucesso_perc
FROM logistica.vw_entregas;
```

**Python**
```python
def indice_sucesso(entregas):
    return entregas["flag_sucesso"].mean() * 100
```

**Importância.** Mede a qualidade da execução na ponta: manuseio, conferência e contato com o cliente.

**Interpretação gerencial.** **96,0%** parece um ótimo número, e é exatamente por isso que ele não pode ser olhado sozinho: **96% das entregas acontecem, mas só 78% acontecem no prazo**. Um relatório que mostrasse apenas este indicador esconderia o principal problema da empresa.

---

## Conclusão: o que os 14 KPIs dizem juntos

1. **O problema central é prazo, não execução**: índice de sucesso de 96%, mas OTD de 77,7%.
2. **O atraso tem endereço**: CD Contagem e as regiões que ele atende (MG e Centro-Oeste).
3. **A frota está mal dimensionada**: ociosa em SP e PR, sobrecarregada em MG.
4. **Há desperdício de custo claro**: carretas rodando com 22% de ocupação, a R$ 3,67 por km.

Essas hipóteses serão testadas estatisticamente na **Etapa 7** e transformadas em plano de ação na **Etapa 11**.
