-- =============================================================================
-- RouteMind Analytics — Criação das tabelas
-- Rotaluz Distribuição (EMPRESA FICTÍCIA — DADOS SIMULADOS)
--
-- DDL = Data Definition Language (Linguagem de Definição de Dados):
-- a parte do SQL que CRIA a estrutura do banco (esquemas, tabelas, regras).
--
-- Como rodar: no pgAdmin, conectado ao banco "routemind", abra o Query Tool,
-- cole este arquivo inteiro e aperte F5 (Execute).
-- O script pode ser rodado mais de uma vez: ele apaga e recria as tabelas.
-- =============================================================================

-- -----------------------------------------------------------------------------
-- 1. ESQUEMA
-- Um esquema (schema) é uma "pasta" dentro do banco que agrupa tabelas.
-- "logistica" guardará os dados LIMPOS e validados, prontos para análise.
-- -----------------------------------------------------------------------------
DROP SCHEMA IF EXISTS logistica CASCADE;   -- apaga a versão anterior (se existir)
CREATE SCHEMA logistica;

-- -----------------------------------------------------------------------------
-- 2. TABELAS DIMENSÃO (cadastros)
-- Criadas primeiro, porque as tabelas fato apontam para elas.
-- -----------------------------------------------------------------------------

CREATE TABLE logistica.regioes (
    id_regiao      INTEGER      PRIMARY KEY,               -- chave primária
    nome_regiao    VARCHAR(50)  NOT NULL,                  -- NOT NULL = obrigatório
    uf             CHAR(2)      NOT NULL,
    tipo_area      VARCHAR(20)  NOT NULL
        CHECK (tipo_area IN ('Metropolitana', 'Interior'))  -- só aceita esses valores
);

CREATE TABLE logistica.centros_distribuicao (
    id_cd               INTEGER      PRIMARY KEY,
    nome_cd             VARCHAR(60)  NOT NULL,
    cidade              VARCHAR(60)  NOT NULL,
    uf                  CHAR(2)      NOT NULL,
    id_regiao           INTEGER      NOT NULL
        REFERENCES logistica.regioes (id_regiao),          -- chave estrangeira
    capacidade_pallets  INTEGER      CHECK (capacidade_pallets > 0)
);

CREATE TABLE logistica.clientes (
    id_cliente     INTEGER      PRIMARY KEY,
    nome_fantasia  VARCHAR(120) NOT NULL,
    segmento       VARCHAR(40),
    cidade         VARCHAR(60)  NOT NULL,
    uf             CHAR(2)      NOT NULL,
    id_regiao      INTEGER      NOT NULL REFERENCES logistica.regioes (id_regiao),
    janela_inicio  TIME         NOT NULL,
    janela_fim     TIME         NOT NULL,
    data_cadastro  DATE,
    CHECK (janela_fim > janela_inicio)                     -- a janela precisa fazer sentido
);

CREATE TABLE logistica.produtos (
    id_produto      INTEGER       PRIMARY KEY,
    descricao       VARCHAR(120)  NOT NULL,
    categoria       VARCHAR(40)   NOT NULL,
    peso_unit_kg    NUMERIC(8,2)  NOT NULL CHECK (peso_unit_kg > 0),
    volume_unit_m3  NUMERIC(8,4)  NOT NULL CHECK (volume_unit_m3 > 0),
    valor_unit      NUMERIC(10,2) NOT NULL CHECK (valor_unit > 0)
);

CREATE TABLE logistica.veiculos (
    id_veiculo       INTEGER       PRIMARY KEY,
    placa            VARCHAR(10)   NOT NULL UNIQUE,        -- UNIQUE = não pode repetir
    tipo_veiculo     VARCHAR(10)   NOT NULL
        CHECK (tipo_veiculo IN ('VUC', '3/4', 'Toco', 'Truck', 'Carreta')),
    capacidade_kg    NUMERIC(8,0)  NOT NULL CHECK (capacidade_kg > 0),
    capacidade_m3    NUMERIC(6,1)  NOT NULL CHECK (capacidade_m3 > 0),
    consumo_km_l     NUMERIC(5,2)  NOT NULL CHECK (consumo_km_l > 0),
    id_cd_base       INTEGER       NOT NULL REFERENCES logistica.centros_distribuicao (id_cd),
    data_aquisicao   DATE          NOT NULL,
    valor_aquisicao  NUMERIC(12,2) NOT NULL CHECK (valor_aquisicao > 0),
    valor_residual   NUMERIC(12,2) NOT NULL CHECK (valor_residual >= 0),
    vida_util_anos   INTEGER       NOT NULL CHECK (vida_util_anos > 0),
    ativo            BOOLEAN       NOT NULL DEFAULT TRUE
);

CREATE TABLE logistica.motoristas (
    id_motorista   INTEGER      PRIMARY KEY,
    nome           VARCHAR(100) NOT NULL,
    id_cd_base     INTEGER      NOT NULL REFERENCES logistica.centros_distribuicao (id_cd),
    data_admissao  DATE         NOT NULL,
    categoria_cnh  CHAR(1)      NOT NULL CHECK (categoria_cnh IN ('C', 'D', 'E'))
);

CREATE TABLE logistica.calendario (
    data           DATE         PRIMARY KEY,
    ano            INTEGER      NOT NULL,
    mes            INTEGER      NOT NULL CHECK (mes BETWEEN 1 AND 12),
    nome_mes       VARCHAR(12)  NOT NULL,
    dia_semana     VARCHAR(10)  NOT NULL,
    fim_de_semana  BOOLEAN      NOT NULL,
    feriado        BOOLEAN      NOT NULL
);

-- -----------------------------------------------------------------------------
-- 3. TABELAS FATO (movimentos)
-- -----------------------------------------------------------------------------

CREATE TABLE logistica.pedidos (
    id_pedido       INTEGER    PRIMARY KEY,
    id_cliente      INTEGER    NOT NULL REFERENCES logistica.clientes (id_cliente),
    id_cd           INTEGER    NOT NULL REFERENCES logistica.centros_distribuicao (id_cd),
    data_pedido     TIMESTAMP  NOT NULL,                   -- TIMESTAMP = data + hora
    data_prometida  DATE       NOT NULL,
    CHECK (data_prometida >= data_pedido::DATE)            -- não se promete para o passado
);

CREATE TABLE logistica.itens_pedido (
    id_item     INTEGER  PRIMARY KEY,
    id_pedido   INTEGER  NOT NULL REFERENCES logistica.pedidos (id_pedido),
    id_produto  INTEGER  NOT NULL REFERENCES logistica.produtos (id_produto),
    quantidade  INTEGER  NOT NULL CHECK (quantidade > 0)
);

CREATE TABLE logistica.viagens (
    id_viagem           INTEGER       PRIMARY KEY,
    id_veiculo          INTEGER       NOT NULL REFERENCES logistica.veiculos (id_veiculo),
    id_motorista        INTEGER       NOT NULL REFERENCES logistica.motoristas (id_motorista),
    id_cd               INTEGER       NOT NULL REFERENCES logistica.centros_distribuicao (id_cd),
    data_viagem         DATE          NOT NULL,
    saida_prevista      TIMESTAMP     NOT NULL,
    saida_realizada     TIMESTAMP     NOT NULL,
    retorno_realizado   TIMESTAMP     NOT NULL,
    km_previsto         NUMERIC(8,1)  NOT NULL CHECK (km_previsto > 0),
    km_realizado        NUMERIC(8,1)  NOT NULL CHECK (km_realizado > 0),
    km_estimado         BOOLEAN       NOT NULL DEFAULT FALSE,  -- TRUE = km faltava e foi estimado na limpeza
    tempo_estimado_min  INTEGER       NOT NULL CHECK (tempo_estimado_min > 0),
    CHECK (retorno_realizado > saida_realizada)
);

CREATE TABLE logistica.entregas (
    id_entrega           INTEGER       PRIMARY KEY,
    id_pedido            INTEGER       NOT NULL UNIQUE      -- cada pedido tem UMA entrega
        REFERENCES logistica.pedidos (id_pedido),
    id_viagem            INTEGER       NOT NULL REFERENCES logistica.viagens (id_viagem),
    sequencia_parada     INTEGER       NOT NULL CHECK (sequencia_parada > 0),
    distancia_cd_km      NUMERIC(8,1)  NOT NULL CHECK (distancia_cd_km > 0),
    data_hora_prevista   TIMESTAMP     NOT NULL,
    data_hora_chegada    TIMESTAMP,                         -- vazio se não entregue
    quantidade_entregue  INTEGER       NOT NULL CHECK (quantidade_entregue >= 0),
    status_entrega       VARCHAR(15)   NOT NULL
        CHECK (status_entrega IN ('Entregue', 'Parcial', 'Devolvida', 'Não entregue'))
);

CREATE TABLE logistica.ocorrencias (
    id_ocorrencia    INTEGER      PRIMARY KEY,
    id_entrega       INTEGER      NOT NULL REFERENCES logistica.entregas (id_entrega),
    tipo_ocorrencia  VARCHAR(40)  NOT NULL,
    data_hora        TIMESTAMP    NOT NULL,
    descricao        VARCHAR(200)
);

CREATE TABLE logistica.custos_viagem (
    id_custo    INTEGER        PRIMARY KEY,
    id_viagem   INTEGER        NOT NULL REFERENCES logistica.viagens (id_viagem),
    tipo_custo  VARCHAR(20)    NOT NULL
        CHECK (tipo_custo IN ('Combustível', 'Pedágio', 'Manutenção', 'Pneus', 'Diária')),
    valor       NUMERIC(12,2)  NOT NULL CHECK (valor > 0),
    valor_estimado  BOOLEAN    NOT NULL DEFAULT FALSE      -- TRUE = valor faltava e foi estimado na limpeza
);

CREATE TABLE logistica.custos_fixos_veiculo (
    id_custo_fixo   INTEGER        PRIMARY KEY,
    id_veiculo      INTEGER        NOT NULL REFERENCES logistica.veiculos (id_veiculo),
    mes_referencia  DATE           NOT NULL,
    tipo_custo      VARCHAR(25)    NOT NULL,
    valor           NUMERIC(12,2)  NOT NULL CHECK (valor > 0)
);

CREATE TABLE logistica.previsoes_atraso (
    id_previsao           SERIAL        PRIMARY KEY,        -- SERIAL = número automático
    id_entrega            INTEGER       NOT NULL REFERENCES logistica.entregas (id_entrega),
    data_previsao         TIMESTAMP     NOT NULL DEFAULT NOW(),
    probabilidade_atraso  NUMERIC(5,4)  NOT NULL CHECK (probabilidade_atraso BETWEEN 0 AND 1),
    classe_risco          VARCHAR(10)   NOT NULL CHECK (classe_risco IN ('Baixo', 'Médio', 'Alto')),
    modelo                VARCHAR(50)   NOT NULL,
    status_real           VARCHAR(15)
);

-- -----------------------------------------------------------------------------
-- 4. ÍNDICES
-- Um índice funciona como o índice de um livro: acelera buscas e JOINs
-- nas colunas mais consultadas (principalmente as chaves estrangeiras).
-- -----------------------------------------------------------------------------
CREATE INDEX idx_pedidos_cliente      ON logistica.pedidos (id_cliente);
CREATE INDEX idx_pedidos_data         ON logistica.pedidos (data_pedido);
CREATE INDEX idx_itens_pedido         ON logistica.itens_pedido (id_pedido);
CREATE INDEX idx_viagens_data         ON logistica.viagens (data_viagem);
CREATE INDEX idx_viagens_veiculo      ON logistica.viagens (id_veiculo);
CREATE INDEX idx_entregas_viagem      ON logistica.entregas (id_viagem);
CREATE INDEX idx_ocorrencias_entrega  ON logistica.ocorrencias (id_entrega);
CREATE INDEX idx_custos_viagem        ON logistica.custos_viagem (id_viagem);

-- -----------------------------------------------------------------------------
-- 5. CONFERÊNCIA: lista as tabelas criadas no esquema "logistica"
-- -----------------------------------------------------------------------------
SELECT table_name AS tabela_criada
FROM information_schema.tables
WHERE table_schema = 'logistica'
ORDER BY table_name;
