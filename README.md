<p align="center">
  <img src="images/logo_routemind.png" alt="RouteMind Analytics" width="420">
</p>

# RouteMind Analytics

**Projeto de análise de dados e análise preditiva aplicado à logística de uma distribuidora.**
Do dado bruto ao plano de ação: geração e limpeza de dados, banco PostgreSQL, SQL, KPIs, análise exploratória, machine learning, painel no Power BI e relatório executivo com ferramentas da qualidade.

> **Aviso:** a Rotaluz Distribuição é uma **empresa fictícia** e **todos os dados são simulados**. Nenhum dado real de pessoas ou empresas foi usado.

![Visão Geral do painel](images/dashboard/01_visao_geral.png)

---

## O problema de negócio

A Rotaluz Distribuição atende 500 clientes a partir de 3 centros de distribuição (Cajamar/SP, Contagem/MG e São José dos Pinhais/PR). A meta é entregar 90% dos pedidos no prazo, mas a operação fica bem abaixo disso. As perguntas do projeto são:

1. Qual é o nível de serviço real e quanto ele custa?
2. Onde e por que as entregas atrasam?
3. Dá para prever um atraso antes de o caminhão sair?
4. O que a empresa deve fazer primeiro?

## Principais resultados

| | |
|---|---|
| **OTD (entrega no prazo)** | 77,7%, contra a meta de 90%, e em queda: 71,4% em novembro/2026 |
| **CD Contagem** | 23% das entregas e 42% dos atrasos; OTD de 60,5% |
| **Rotas longas** | Da 5ª parada em diante o OTD cai para 56%: 24% das entregas e 47% dos atrasos |
| **Ocorrências** | "Fora da janela de recebimento" é 57% de todas as ocorrências |
| **Curva ABC** | 44% dos clientes geram 80% do volume e têm o pior OTD da carteira |
| **Modelo preditivo** | Regressão logística com ROC AUC de 0,90; identifica 83% dos atrasos (recall). No risco alto, 72% das entregas de fato atrasaram |
| **Plano de ação** | Três ações priorizadas pela matriz GUT, com potencial de levar o OTD a cerca de 88% |

Os detalhes estão no **[relatório executivo](reports/relatorio_executivo.md)**.

---

## Painel no Power BI

Seis páginas com navegação lateral, tooltips e um tema próprio (grafite com acento verde-azulado). O painel é versionado como código, no formato de projeto do Power BI (`.pbip`), e gerado pelo script [`powerbi/gerar_dashboard.py`](powerbi/gerar_dashboard.py).

| Página | O que mostra |
|---|---|
| Visão Geral | KPIs com tendência e meta, nível de serviço mês a mês, OTD por região e por CD |
| Custos | Custo total, por entrega e por km; composição mensal; veículos mais caros |
| Operação | Ocorrências, ocupação da frota e comparativo dos CDs com semáforo |
| Preditiva | Risco de atraso por entrega, acerto do modelo e fila de prioridades |
| Causas (IA) | Principais influenciadores e árvore de decomposição dos atrasos |
| Curva ABC | Classificação dos clientes com corte da classe A ajustável e Pareto das ocorrências |

<p>
  <img src="images/dashboard/04_preditiva.png" width="49%" alt="Página Preditiva">
  <img src="images/dashboard/06_curva_abc.png" width="49%" alt="Página Curva ABC">
</p>
<p>
  <img src="images/dashboard/05_causas_ia.png" width="49%" alt="Página Causas dos Atrasos">
  <img src="images/dashboard/03_operacao.png" width="49%" alt="Página Operação">
</p>

---

## Como o projeto foi construído

| Etapa | O que foi feito | Onde está |
|---|---|---|
| 1. Geração dos dados | Base simulada com semente fixa: 15 tabelas, 38.557 pedidos, 135 mil itens, 8.834 viagens e 60 veículos, com problemas de qualidade inseridos de propósito | [`src/data_generation/`](src/data_generation/) |
| 2. Qualidade dos dados | Investigação e limpeza de duplicados, valores 10x e 100x maiores, textos com "R$" e vazios. Cada valor estimado fica sinalizado | [`notebooks/01`](notebooks/01_investigacao_qualidade.ipynb), [`src/data_processing/`](src/data_processing/) |
| 3. Banco de dados | Modelo relacional no PostgreSQL (esquema `logistica`) e carga dos dados limpos | [`sql/01_ddl/`](sql/01_ddl/) |
| 4. SQL | 29 consultas, das básicas às avançadas (CTEs, funções de janela, Curva ABC), os 14 KPIs em SQL e 4 views analíticas | [`sql/02_consultas/`](sql/02_consultas/), [`sql/03_views/`](sql/03_views/) |
| 5. KPIs | 14 indicadores logísticos (OTD, OTIF, lead time, custo por km, ocupação…) documentados e calculados em Python | [`docs/kpis_logisticos.md`](docs/kpis_logisticos.md), [`src/analytics/kpis.py`](src/analytics/kpis.py) |
| 6. Análise exploratória | Distribuições, custos, fatores de atraso e evolução por CD | [`notebooks/02`](notebooks/02_analise_exploratoria.ipynb) |
| 7. Machine learning | Três modelos comparados (regressão logística, árvore de decisão e random forest) com validação temporal, sem vazamento de dados | [`notebooks/03`](notebooks/03_preparacao_ml.ipynb), [`notebooks/04`](notebooks/04_modelos_preditivos.ipynb), [`src/machine_learning/`](src/machine_learning/) |
| 8. Sistema de risco | Classificação de cada entrega em risco baixo, médio ou alto, com sugestão de ação preventiva | [`src/machine_learning/sistema_risco.py`](src/machine_learning/sistema_risco.py) |
| 9. Power BI | Modelo estrela, cerca de 95 medidas DAX e 6 páginas interativas | [`powerbi/`](powerbi/), [`docs/guia_powerbi.md`](docs/guia_powerbi.md) |
| 10. Relatório executivo | Pareto, Curva ABC, Ishikawa, matriz GUT, 5W2H e PDCA | [`reports/relatorio_executivo.md`](reports/relatorio_executivo.md) |

### Destaques técnicos

- **Reprodutível:** a mesma semente aleatória gera sempre os mesmos dados, e cada etapa roda por um script.
- **Qualidade de dados como na vida real:** os problemas foram inseridos de propósito e tratados com regras de negócio documentadas. Nenhuma informação é apagada sem motivo, e todo valor estimado fica sinalizado.
- **Modelo honesto:** divisão temporal entre treino e teste (o modelo nunca vê o futuro), validação cruzada temporal (`TimeSeriesSplit`) e comparação treino × teste para controlar o sobreajuste (overfitting).
- **Painel como código:** o relatório do Power BI é gerado e versionado em texto (PBIR e TMDL), o que permite revisar cada mudança no Git.

---

## Tecnologias

| Área | Ferramentas |
|---|---|
| Linguagem | Python 3 (pandas, NumPy, Faker) |
| Banco de dados | PostgreSQL, SQLAlchemy, psycopg |
| Análise e gráficos | Jupyter, Matplotlib, Seaborn, SciPy |
| Machine learning | scikit-learn, joblib |
| Visualização | Power BI Desktop (DAX, TMDL, PBIR) |
| Versionamento | Git e GitHub |

---

## Estrutura do repositório

```
RouteMind-Analytics/
├── data/
│   ├── raw/              # dados gerados, com os problemas de qualidade
│   └── processed/        # dados limpos + relatório da limpeza
├── docs/                 # dicionário de dados, KPIs e guia do Power BI
├── images/               # figuras das análises e prints do painel
├── models/               # modelo treinado e métricas
├── notebooks/            # investigação, exploração e modelagem
├── powerbi/              # projeto do Power BI (.pbip) e script gerador
├── reports/              # relatório executivo e resumo dos KPIs
├── sql/                  # criação das tabelas, consultas e views
└── src/                  # código Python de cada etapa
```

---

## Como reproduzir

**Pré-requisitos:** Python 3.10 ou mais recente, PostgreSQL e Power BI Desktop (para abrir o painel).

```bash
# 1. Clonar e criar o ambiente virtual
git clone https://github.com/BlenoWashington/RouteMind-Analytics.git
cd RouteMind-Analytics
python -m venv .venv
.venv\Scripts\activate          # no Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt

# 2. Configurar a conexão com o banco
#    Copie .env.example para .env e preencha a sua senha do PostgreSQL

# 3. Gerar e limpar os dados
python src/data_generation/executar_tudo.py
python src/data_processing/limpar_dados.py

# 4. Criar o banco: crie o banco "routemind" e rode, nesta ordem,
#    sql/01_ddl/01_criar_tabelas.sql e depois:
python src/data_processing/carregar_banco.py
#    e por fim sql/03_views/01_criar_views.sql

# 5. KPIs, modelo e previsões
python -m src.analytics.kpis
python -m src.machine_learning.treinar_modelos
python -m src.machine_learning.gravar_previsoes

# 6. Figuras do relatório executivo
python src/analytics/figuras_relatorio.py
```

Depois, abra `powerbi/RouteMind_Analytics.pbip` no Power BI Desktop e clique em **Atualizar**.

---

## Autor

**Bleno Washington**
[GitHub](https://github.com/BlenoWashington)

Projeto de portfólio em análise de dados. Sugestões e feedback são bem-vindos.
