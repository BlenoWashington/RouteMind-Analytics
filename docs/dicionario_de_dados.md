# Dicionário de Dados — RouteMind Analytics

> ⚠️ **Todos os dados deste projeto são fictícios e simulados.**
> A empresa **Rotaluz Distribuição** não existe; foi criada apenas para fins de estudo e portfólio.

Este documento descreve cada tabela do banco de dados, suas colunas e como as tabelas se relacionam.

---

## 1. Visão geral do modelo

**Período simulado:** 01/12/2024 a 30/11/2026 (24 meses completos).

O modelo segue o formato **estrela** (*star schema*):

- **Tabelas dimensão** (cadastros): descrevem *quem*, *o quê* e *onde*.
- **Tabelas fato** (movimentos): registram *o que aconteceu*, com datas e números.

```
                         ┌──────────────┐
                         │   regioes    │
                         └──────┬───────┘
              ┌─────────────────┼──────────────────┐
              ▼                 ▼                  │
     ┌─────────────────┐  ┌───────────┐            │
     │centros_distrib. │  │ clientes  │            │
     └───┬────┬────┬───┘  └─────┬─────┘            │
         │    │    │            ▼                  │
         │    │    │      ┌───────────┐    ┌──────────────┐
         │    │    └─────►│  pedidos  │◄───┤ itens_pedido │◄── produtos
         │    │           └─────┬─────┘    └──────────────┘
         ▼    ▼                 │
  ┌──────────┐ ┌───────────┐    │
  │ veiculos │ │motoristas │    │
  └──┬───┬───┘ └─────┬─────┘    │
     │   │           ▼          ▼
     │   │     ┌───────────┐  ┌───────────┐   ┌──────────────────┐
     │   └────►│  viagens  │─►│ entregas  │──►│ previsoes_atraso │
     │         └─────┬─────┘  └─────┬─────┘   └──────────────────┘
     │               ▼              ▼
     │       ┌───────────────┐ ┌─────────────┐
     │       │ custos_viagem │ │ ocorrencias │
     │       └───────────────┘ └─────────────┘
     ▼
┌──────────────────────┐        ┌────────────┐
│ custos_fixos_veiculo │        │ calendario │  (liga-se a todas as datas)
└──────────────────────┘        └────────────┘
```

A seta aponta do lado **"1"** para o lado **"N"** (muitos).
Exemplo: `viagens ─► entregas` = uma viagem tem muitas entregas.

---

## 2. Regras de modelagem adotadas

1. **Toda tabela tem uma chave primária (PK)** com prefixo `id_`.
2. **A chave estrangeira (FK) fica sempre do lado do "muitos"** do relacionamento.
3. **Dados derivados não são armazenados.** Exemplos de valores que serão *calculados* (em views SQL ou medidas DAX), e não guardados:
   - atraso da entrega (data realizada − data prevista);
   - quantidade de entregas por viagem;
   - peso e volume carregados por viagem;
   - taxa de ocupação do veículo;
   - depreciação mensal do veículo;
   - classificação ABC de produtos e clientes.
4. **Nenhum dado pessoal real.** Nomes, placas e documentos são gerados artificialmente.

---

## 3. Tabelas dimensão (cadastros)

### 3.1 `regioes`
Regiões de entrega atendidas pela empresa.

| Coluna | Tipo | Chave | Descrição |
|---|---|---|---|
| id_regiao | inteiro | PK | Identificador da região |
| nome_regiao | texto | | Ex.: Grande SP, Interior SP, MG, RJ, PR, SC, Centro-Oeste |
| uf | texto (2) | | Sigla do estado principal da região |
| tipo_area | texto | | Capital/metropolitana ou interior |

### 3.2 `centros_distribuicao`
Os três CDs da operação.

| Coluna | Tipo | Chave | Descrição |
|---|---|---|---|
| id_cd | inteiro | PK | Identificador do CD |
| nome_cd | texto | | Ex.: CD Cajamar |
| cidade | texto | | Cidade do CD |
| uf | texto (2) | | Estado |
| id_regiao | inteiro | FK → regioes | Região onde o CD está |
| capacidade_pallets | inteiro | | Capacidade de armazenagem |

### 3.3 `clientes`
Empresas que recebem as entregas (B2B).

| Coluna | Tipo | Chave | Descrição |
|---|---|---|---|
| id_cliente | inteiro | PK | Identificador do cliente |
| nome_fantasia | texto | | Nome fictício |
| segmento | texto | | Varejo alimentar, farmácia, materiais de construção, e-commerce (ou "Não informado") |
| cidade | texto | | Cidade de entrega |
| uf | texto (2) | | Estado |
| id_regiao | inteiro | FK → regioes | Região de entrega |
| janela_inicio | hora | | Início do horário de recebimento |
| janela_fim | hora | | Fim do horário de recebimento |
| data_cadastro | data | | Início do relacionamento |

### 3.4 `produtos`
Itens transportados (SKUs).

| Coluna | Tipo | Chave | Descrição |
|---|---|---|---|
| id_produto | inteiro | PK | Identificador do produto (SKU) |
| descricao | texto | | Nome do produto |
| categoria | texto | | Alimentos, higiene, medicamentos, construção, eletrônicos... |
| peso_unit_kg | decimal | | Peso de uma unidade |
| volume_unit_m3 | decimal | | Volume de uma unidade (cubagem) |
| valor_unit | decimal | | Valor da mercadoria por unidade (R$) |

### 3.5 `veiculos`
Frota própria. Inclui os dados para calcular a **depreciação**.

| Coluna | Tipo | Chave | Descrição |
|---|---|---|---|
| id_veiculo | inteiro | PK | Identificador do veículo |
| placa | texto | | Placa fictícia |
| tipo_veiculo | texto | | VUC, 3/4, Toco, Truck, Carreta |
| capacidade_kg | decimal | | Peso máximo de carga |
| capacidade_m3 | decimal | | Volume máximo de carga |
| consumo_km_l | decimal | | Consumo médio de diesel |
| id_cd_base | inteiro | FK → centros_distribuicao | CD onde o veículo fica |
| data_aquisicao | data | | Data de compra |
| valor_aquisicao | decimal | | Valor pago (R$) |
| valor_residual | decimal | | Valor estimado ao fim da vida útil (R$) |
| vida_util_anos | inteiro | | Vida útil considerada para depreciação |
| ativo | booleano | | Se o veículo ainda está em operação |

**Depreciação mensal (calculada, não armazenada):**
`(valor_aquisicao − valor_residual) ÷ (vida_util_anos × 12)`

### 3.6 `motoristas`

| Coluna | Tipo | Chave | Descrição |
|---|---|---|---|
| id_motorista | inteiro | PK | Identificador do motorista |
| nome | texto | | Nome fictício |
| id_cd_base | inteiro | FK → centros_distribuicao | CD de lotação |
| data_admissao | data | | Data de contratação |
| categoria_cnh | texto | | C, D ou E |

### 3.7 `calendario`
Tabela de datas, essencial para análises por mês e dia da semana e para o Power BI.

| Coluna | Tipo | Chave | Descrição |
|---|---|---|---|
| data | data | PK | Cada dia do período analisado |
| ano | inteiro | | Ano |
| mes | inteiro | | Mês (1 a 12) |
| nome_mes | texto | | Janeiro, fevereiro... |
| dia_semana | texto | | Segunda, terça... |
| fim_de_semana | booleano | | Sábado ou domingo |
| feriado | booleano | | Feriado nacional |

---

## 4. Tabelas fato (movimentos)

### 4.1 `pedidos`
O que o cliente pediu e quando foi prometido.

| Coluna | Tipo | Chave | Descrição |
|---|---|---|---|
| id_pedido | inteiro | PK | Identificador do pedido |
| id_cliente | inteiro | FK → clientes | Quem pediu |
| id_cd | inteiro | FK → centros_distribuicao | CD que atende o pedido |
| data_pedido | data/hora | | Quando o pedido entrou |
| data_prometida | data | | Data de entrega prometida ao cliente |

### 4.2 `itens_pedido`
Produtos e quantidades de cada pedido (um pedido tem vários itens).

| Coluna | Tipo | Chave | Descrição |
|---|---|---|---|
| id_item | inteiro | PK | Identificador do item |
| id_pedido | inteiro | FK → pedidos | Pedido ao qual pertence |
| id_produto | inteiro | FK → produtos | Produto pedido |
| quantidade | inteiro | | Unidades pedidas |

### 4.3 `viagens`
Cada saída de um veículo do CD (rota). Uma viagem faz várias entregas.

| Coluna | Tipo | Chave | Descrição |
|---|---|---|---|
| id_viagem | inteiro | PK | Identificador da viagem |
| id_veiculo | inteiro | FK → veiculos | Veículo utilizado |
| id_motorista | inteiro | FK → motoristas | Motorista responsável |
| id_cd | inteiro | FK → centros_distribuicao | CD de origem |
| data_viagem | data | | Dia da viagem |
| saida_prevista | data/hora | | Horário planejado de saída |
| saida_realizada | data/hora | | Horário real de saída |
| retorno_realizado | data/hora | | Horário real de retorno ao CD |
| km_previsto | decimal | | Distância planejada da rota |
| km_realizado | decimal | | Distância percorrida de fato |
| km_estimado | booleano | | TRUE quando o km faltava no sistema e foi estimado na limpeza |
| tempo_estimado_min | inteiro | | Tempo de rota estimado no planejamento |

### 4.4 `entregas`
Cada parada para entregar um pedido.

| Coluna | Tipo | Chave | Descrição |
|---|---|---|---|
| id_entrega | inteiro | PK | Identificador da entrega |
| id_pedido | inteiro | FK → pedidos | Pedido entregue |
| id_viagem | inteiro | FK → viagens | Viagem em que saiu |
| sequencia_parada | inteiro | | Ordem da parada na rota (1ª, 2ª...) |
| distancia_cd_km | decimal | | Distância do CD até o cliente |
| data_hora_prevista | data/hora | | Chegada planejada |
| data_hora_chegada | data/hora | | Chegada real (vazio se não entregue) |
| quantidade_entregue | inteiro | | Unidades efetivamente entregues |
| status_entrega | texto | | Entregue, parcial, devolvida, não entregue |

### 4.5 `ocorrencias`
Problemas registrados durante a operação.

| Coluna | Tipo | Chave | Descrição |
|---|---|---|---|
| id_ocorrencia | inteiro | PK | Identificador da ocorrência |
| id_entrega | inteiro | FK → entregas | Entrega afetada |
| tipo_ocorrencia | texto | | Fora da janela de recebimento, trânsito, avaria, cliente ausente, recusa, endereço incorreto, quebra do veículo |
| data_hora | data/hora | | Quando ocorreu |
| descricao | texto | | Detalhe registrado |

### 4.6 `custos_viagem`
Custos **variáveis**, ligados a cada viagem.

| Coluna | Tipo | Chave | Descrição |
|---|---|---|---|
| id_custo | inteiro | PK | Identificador do lançamento |
| id_viagem | inteiro | FK → viagens | Viagem que gerou o custo |
| tipo_custo | texto | | Combustível, pedágio, diária, manutenção, pneus |
| valor | decimal | | Valor em R$ |
| valor_estimado | booleano | | TRUE quando o valor faltava no sistema e foi estimado na limpeza |

### 4.7 `custos_fixos_veiculo`
Custos **fixos** mensais de cada veículo (existem mesmo com o veículo parado).

| Coluna | Tipo | Chave | Descrição |
|---|---|---|---|
| id_custo_fixo | inteiro | PK | Identificador do lançamento |
| id_veiculo | inteiro | FK → veiculos | Veículo |
| mes_referencia | data | | Primeiro dia do mês de referência |
| tipo_custo | texto | | Seguro, IPVA/licenciamento, rastreamento |
| valor | decimal | | Valor em R$ |

> A depreciação **não** entra aqui: ela é calculada a partir da tabela `veiculos`.

### 4.8 `previsoes_atraso`
Resultados do modelo de Machine Learning (Etapa 9).

| Coluna | Tipo | Chave | Descrição |
|---|---|---|---|
| id_previsao | inteiro | PK | Identificador da previsão |
| id_entrega | inteiro | FK → entregas | Entrega avaliada |
| data_previsao | data/hora | | Quando a previsão foi feita (antes da saída) |
| probabilidade_atraso | decimal | | De 0 a 1 |
| classe_risco | texto | | Baixo, médio ou alto |
| modelo | texto | | Modelo usado (ex.: Random Forest v1) |
| status_real | texto | | Preenchido depois da entrega, para comparar com a previsão |

---

## 5. Perguntas de negócio que o modelo deve responder

| # | Pergunta | Tipo | Tabelas principais |
|---|---|---|---|
| 1 | Qual CD e qual região concentram mais atrasos, e isso piora ou melhora mês a mês? | Descritiva | entregas, viagens, centros_distribuicao, pedidos, clientes, regioes, calendario |
| 2 | Os atrasos têm mais relação com distância, número de paradas ou lotação do veículo? | Diagnóstica | viagens, entregas, veiculos, itens_pedido, produtos |
| 3 | Quais entregas de amanhã têm maior risco de atraso, e quanto isso pode custar? | Preditiva | previsoes_atraso, viagens, entregas, custos_viagem |
| 4 | A frota está bem aproveitada? Qual o custo real por km por tipo de veículo, incluindo depreciação? Vale manter veículos grandes com baixa ocupação? | Diagnóstica / financeira | veiculos, viagens, entregas, itens_pedido, produtos, custos_viagem, custos_fixos_veiculo |
