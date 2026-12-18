# Relatório executivo: nível de serviço da Rotaluz Distribuição

> **Rotaluz Distribuição é uma empresa fictícia.** Todos os dados deste projeto foram gerados por simulação. Período analisado: entregas com data prometida entre 01/12/2024 e 30/11/2026 (38.336 entregas).

**Para quem é:** diretoria de operações e gerentes dos centros de distribuição (CDs).
**Pergunta central:** por que 22% das entregas chegam depois do prazo, e o que fazer primeiro?

---

## Resumo

- **A empresa entrega no prazo 77,7% das vezes**, longe da meta de 90%. São 8.539 entregas atrasadas em dois anos, e o indicador piorou: caiu de 79,2% no primeiro ano para 76,4% no segundo e fechou novembro de 2026 em 71,4%.
- **O CD Contagem é o maior problema.** Com 23% das entregas, ele concentra 42% dos atrasos. Seu OTD é de 60,5% e caiu de 64,9% para 56,4% entre o primeiro e o segundo ano.
- **Rotas com muitas paradas atrasam.** Até a 2ª parada, o OTD é de 91%. Da 5ª em diante, cai para 56%. Essas últimas paradas são 24% das entregas, mas respondem por 47% dos atrasos.
- **"Fora da janela de recebimento" é a ocorrência dominante**, com 57% de todas as ocorrências. Quando ela acontece, só 17% dessas entregas chegam no prazo.
- **Prioridade recomendada:** (1) redesenhar a operação de Contagem, (2) limitar e resequenciar rotas longas e (3) confirmar a janela com o cliente antes da saída, usando o modelo preditivo para escolher quem contatar.

---

## 1. Situação atual

| Indicador | Resultado | Meta | Situação |
|---|---|---|---|
| OTD (entrega no prazo) | 77,7% | 90% | Abaixo |
| OTIF (no prazo e completa) | 76,2% | 90% | Abaixo |
| Taxa de ocorrências | 16,5% das entregas | | Alta |
| Lead time médio | 90,6 h | | |
| Custo por entrega | R$ 490,51 | | |
| Ocupação da frota | 60,2% | | Baixa |
| Sucesso na 1ª tentativa | 96,0% | | Bom |

O problema é de **prazo**, não de entrega: 96% das entregas são concluídas na primeira tentativa, mas uma em cada cinco chega depois do dia prometido.

As 8.539 entregas atrasadas consumiram cerca de **R$ 4,2 milhões** em custo logístico, calculado como o custo médio por entrega vezes o número de entregas atrasadas. Esse valor não é um custo extra. Ele mostra quanto da operação foi gasto em entregas que não cumpriram o que foi prometido ao cliente.

---

## 2. Onde os atrasos se concentram

### 2.1 Pareto das ocorrências

![Pareto das ocorrências](../images/fig10_pareto_ocorrencias.png)

Dois tipos de ocorrência, **fora da janela de recebimento** e **trânsito**, somam 73% dos registros. A janela de recebimento sozinha responde por 57%. Ela também é a mais grave para o prazo: entregas com qualquer ocorrência têm OTD de 34%, contra 86% das entregas sem ocorrência.

A ocorrência "fora da janela" cresce ao longo da rota. Atinge 5% das entregas na 1ª e 2ª paradas, 13% na 3ª e 4ª, e 16% da 5ª em diante. O caminhão chega depois que o cliente parou de receber.

### 2.2 Posição na rota e centro de distribuição

![OTD por CD e posição na rota](../images/fig12_otd_cd_posicao.png)

O padrão se repete nos três CDs, mas Contagem está em outro patamar:

| CD | Entregas | OTD | Parte dos atrasos | Entregas acima de 500 km | Prazo prometido médio |
|---|---|---|---|---|---|
| Cajamar | 22.640 (59%) | 83,2% | 44% | 0,4% | 2,8 dias |
| São José dos Pinhais | 6.688 (17%) | 82,3% | 14% | 11% | 2,7 dias |
| **Contagem** | **9.008 (23%)** | **60,5%** | **42%** | **60%** | 5,1 dias |

Em Contagem, 60% das entregas ficam a mais de 500 km do CD e as viagens rodam em média 1.440 km. Mesmo nas duas primeiras paradas o OTD é de 79%, abaixo da meta. Da 5ª parada em diante, só 31% chegam no prazo. As regiões atendidas por Contagem são exatamente as piores do painel: Minas Gerais (56,1%) e Centro-Oeste (64,3%).

### 2.3 Curva ABC: quais clientes são afetados

![Curva ABC dos clientes](../images/fig11_curva_abc.png)

A carteira é concentrada: **218 clientes (44% da carteira) geram 80% do volume em caixas** (classe A). Os 134 clientes da classe C somam apenas 5%.

| Classe | Clientes | Parte do volume | OTD |
|---|---|---|---|
| A | 218 | 80,0% | 77,4% |
| B | 148 | 15,0% | 78,2% |
| C | 134 | 5,0% | 81,2% |

O OTD dos clientes A é o mais baixo das três classes. Os atrasos não estão escondidos em clientes pequenos: atingem justamente quem sustenta o faturamento. Isso aumenta a urgência das ações.

*Observação:* no painel do Power BI a classe A aparece com 219 clientes. A diferença de um cliente vem da base usada (o painel lê o banco PostgreSQL; este relatório, os arquivos CSV processados) e não muda nenhuma conclusão.

---

## 3. Causas: diagrama de Ishikawa

![Diagrama de Ishikawa](../images/fig13_ishikawa_atrasos.png)

O diagrama organiza as causas possíveis nas seis categorias clássicas (os 6M). Cada causa vem acompanhada da evidência encontrada nos dados. Algumas ainda são **hipóteses a confirmar com a operação**, como a relação entre a idade do veículo e o atraso, que não é linear e pode refletir em qual CD cada veículo trabalha.

As causas com evidência mais forte são:

1. **Método:** rotas com muitas paradas e uma sequência que não considera a janela de cada cliente.
2. **Medida:** em Contagem, o prazo prometido não acompanha a distância real das rotas.
3. **Meio ambiente:** distância e trânsito, que pesam mais nas rotas longas.

A IA do Power BI (página "Causas dos Atrasos") chegou de forma independente ao mesmo ranking: posição na rota (5ª parada ou mais: chance de atraso 2,9 vezes maior), CD Contagem (2,3 vezes), Minas Gerais (2,2 vezes) e Centro-Oeste (1,8 vez).

---

## 4. Priorização: matriz GUT

Cada problema recebeu uma nota de 1 a 5 em três critérios. A pontuação final é G × U × T.

- **Gravidade (G):** impacto no cliente e no OTD.
- **Urgência (U):** quanto tempo dá para esperar antes de agir.
- **Tendência (T):** se o problema piora sozinho. 1 = estável, 3 = piora devagar, 5 = piora rápido.

| # | Problema | Evidência | G | U | T | GUT |
|---|---|---|---|---|---|---|
| 1 | OTD do CD Contagem | 60,5%, caindo de 64,9% para 56,4% | 5 | 5 | 5 | **125** |
| 2 | Rotas com 5 ou mais paradas | OTD de 56%; 47% dos atrasos | 4 | 4 | 3 | **48** |
| 3 | Entregas fora da janela de recebimento | 57% das ocorrências; OTD de 17% quando ocorre | 5 | 4 | 2 | **40** |
| 4 | Trânsito | 16% das ocorrências | 3 | 2 | 3 | 18 |
| 5 | Avaria da carga | 11% das ocorrências | 3 | 3 | 2 | 18 |
| 6 | Saída do CD com mais de 60 min de atraso | OTD de 72% nessas viagens | 2 | 3 | 2 | 12 |
| 7 | Cadastro: endereço incorreto e cliente ausente | 10% das ocorrências | 2 | 2 | 2 | 8 |

As notas são a avaliação do analista a partir dos dados. Numa empresa real, elas seriam validadas com os gestores de cada área.

---

## 5. Plano de ação: 5W2H

As três primeiras prioridades da matriz GUT viram ações concretas.

### Ação 1: redesenhar a operação do CD Contagem

| Pergunta | Resposta |
|---|---|
| **O quê** (What) | Revisar a malha de rotas de Contagem e ajustar o prazo prometido à distância real |
| **Por quê** (Why) | Contagem tem 23% das entregas e 42% dos atrasos, e o OTD está caindo |
| **Onde** (Where) | CD Contagem, rotas para Minas Gerais e Centro-Oeste |
| **Quem** (Who) | Gerente do CD Contagem, com a equipe de planejamento de transporte |
| **Quando** (When) | Diagnóstico em janeiro/2027; piloto em fevereiro e março/2027 |
| **Como** (How) | (a) Separar as rotas acima de 500 km e calcular o prazo por faixa de distância. (b) Avaliar um ponto de apoio (cross-docking) no Centro-Oeste. (c) Comparar o tempo real de cada rota com o prazo prometido |
| **Quanto** (How much) | Baixo na fase de diagnóstico (horas da equipe). O ponto de apoio exige estudo de viabilidade próprio |

### Ação 2: limitar e resequenciar as rotas longas

| Pergunta | Resposta |
|---|---|
| **O quê** | Limitar o número de paradas por rota e ordenar as paradas pela janela de recebimento de cada cliente |
| **Por quê** | Da 5ª parada em diante, o OTD é de 56% e a ocorrência "fora da janela" triplica |
| **Onde** | Os três CDs, começando por Cajamar, que tem 70% das viagens com 5 ou mais paradas |
| **Quem** | Analista de roteirização de cada CD |
| **Quando** | Regra definida em janeiro/2027; aplicação gradual a partir de fevereiro/2027 |
| **Como** | Teto de 4 paradas para rotas acima de 200 km. Clientes com janela curta nas primeiras posições. Clientes classe A priorizados na sequência |
| **Quanto** | Pode exigir mais viagens. O custo extra deve ser comparado ao ganho em OTD e ao aproveitamento da frota, hoje com 60% de ocupação |

### Ação 3: confirmar a janela com o cliente antes da saída

| Pergunta | Resposta |
|---|---|
| **O quê** | Contatar no dia anterior os clientes das entregas com alto risco de atraso |
| **Por quê** | "Fora da janela" é 57% das ocorrências, e cliente ausente mais 7% |
| **Onde** | Atendimento ao cliente, a partir da "Fila de prioridades" do painel preditivo |
| **Quem** | Coordenação de atendimento ao cliente |
| **Quando** | A partir de janeiro/2027, todos os dias |
| **Como** | O modelo preditivo identifica 82,9% dos atrasos (recall). Entre as entregas de risco alto, 72% de fato atrasaram. A equipe confirma a janela ou renegocia o horário antes de o caminhão sair |
| **Quanto** | Baixo: rotina diária da equipe atual, usando o painel que já existe |

---

## 6. Ganho esperado

Cada ação foi simulada isoladamente sobre os dados dos dois anos:

| Cenário | Entregas que passariam a chegar no prazo | Ganho no OTD |
|---|---|---|
| Contagem atingir o OTD de São José dos Pinhais (82,3%) | cerca de 1.970 | +5,1 pontos |
| Entregas da 5ª parada em diante atingirem o OTD da 3ª e 4ª (75,2%) | cerca de 1.730 | +4,5 pontos |
| Ocorrências "fora da janela" caírem pela metade | cerca de 1.350 | +3,5 pontos |

**Os ganhos não devem ser somados**, porque os grupos se sobrepõem: muitas entregas de Contagem também são últimas paradas e também ficam fora da janela. Uma simulação combinada, que desconta essas sobreposições, leva o OTD a **cerca de 88%** se as três ações atingirem 100% do alvo. Como isso raramente acontece, a meta proposta para junho/2027 é **85%**. Chegar aos 90% exige ainda as ações sobre trânsito e avarias.

---

## 7. Acompanhamento: ciclo PDCA

| Etapa | O que fazer |
|---|---|
| **Plan (planejar)** | Metas: OTD de Contagem acima de 75% até março/2027; OTD geral acima de 85% até junho/2027. Plano de ação definido acima |
| **Do (executar)** | Piloto em Contagem (ação 1) e nas rotas longas de Cajamar (ação 2); fila diária de contatos (ação 3) |
| **Check (verificar)** | Reunião mensal com o painel do Power BI: OTD por CD, OTD por posição na rota, Pareto das ocorrências e acerto do modelo (previsto × real) |
| **Act (agir)** | O que funcionar no piloto vira regra para os três CDs. O que não funcionar volta ao Ishikawa para rever a causa |

Os indicadores para acompanhar já estão no painel: página **Visão Geral** (OTD contra a meta), **Desempenho Operacional** (comparativo dos CDs), **Causas dos Atrasos** (influenciadores) e **Curva ABC** (OTD dos clientes A).

---

## Metodologia e limitações

- **Fonte:** arquivos em `data/processed/`, os mesmos carregados no PostgreSQL e no Power BI. O OTD segue a regra da view `vw_entregas`: entrega concluída (total ou parcial) até a data prometida.
- **Período:** data prometida entre 01/12/2024 e 30/11/2026, igual ao filtro do painel.
- **Curva ABC:** volume em caixas por cliente. Classe A até 80% do volume acumulado, B até 95%, C o restante.
- **Limitações:** os dados são simulados, então as relações encontradas refletem as regras da simulação. As notas da matriz GUT e os prazos do 5W2H são propostas do analista. Os ganhos esperados são simulações simples, sem efeitos colaterais como mais viagens ou mais custo.

*Painel completo: ver `images/dashboard/` e o projeto em `powerbi/`.*
