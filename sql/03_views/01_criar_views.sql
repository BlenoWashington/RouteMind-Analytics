-- =============================================================================
-- RouteMind Analytics — VIEWS (visões) para análise e Power BI
-- Rotaluz Distribuição (EMPRESA FICTÍCIA — DADOS SIMULADOS)
--
-- Uma VIEW é uma consulta SALVA no banco com um nome. Ela não guarda dados:
-- toda vez que alguém consulta a view, o banco roda a consulta por trás.
-- Vantagens:
--   * a regra de negócio (ex.: o que é "no prazo") fica escrita UMA vez;
--   * o Power BI e o Python leem tabelas prontas, sem refazer JOINs;
--   * todos na empresa usam a MESMA definição de cada indicador.
--
-- Como rodar: no terminal, na pasta do projeto:
--   & $psql -U postgres -d routemind -f sql/03_views/01_criar_views.sql
-- =============================================================================

-- CREATE OR REPLACE VIEW = cria a view, ou substitui se ela já existir.
-- Começamos apagando, porque views dependem umas das outras.
DROP VIEW IF EXISTS logistica.vw_kpis_mensais, logistica.vw_custos_mensais_veiculo,
                    logistica.vw_viagens, logistica.vw_entregas CASCADE;


-- -----------------------------------------------------------------------------
-- 1. vw_entregas — UMA LINHA POR ENTREGA, com tudo o que os KPIs precisam
-- -----------------------------------------------------------------------------
CREATE VIEW logistica.vw_entregas AS
WITH carga_pedido AS (
    SELECT
        i.id_pedido,
        SUM(i.quantidade)                     AS qtd_pedida,
        SUM(i.quantidade * pr.peso_unit_kg)   AS peso_kg,
        SUM(i.quantidade * pr.volume_unit_m3) AS volume_m3
    FROM logistica.itens_pedido AS i
    JOIN logistica.produtos     AS pr ON pr.id_produto = i.id_produto
    GROUP BY i.id_pedido
),
ocorrencias_entrega AS (
    SELECT id_entrega, COUNT(*) AS qtd_ocorrencias
    FROM logistica.ocorrencias
    GROUP BY id_entrega
),
-- Rateio do custo variável: o custo da viagem dividido igualmente entre as entregas da rota.
-- Permite analisar custo por região, cliente ou segmento.
custo_rateado AS (
    SELECT cv.id_viagem, cv.custo / qtd.entregas AS custo_por_entrega
    FROM (SELECT id_viagem, SUM(valor) AS custo FROM logistica.custos_viagem GROUP BY id_viagem) AS cv
    JOIN (SELECT id_viagem, COUNT(*) AS entregas FROM logistica.entregas GROUP BY id_viagem) AS qtd
      ON qtd.id_viagem = cv.id_viagem
)
SELECT
    e.id_entrega,
    e.id_pedido,
    e.id_viagem,
    p.id_cliente,
    v.id_cd,
    cd.nome_cd,
    c.id_regiao,
    r.nome_regiao,
    c.cidade,
    c.segmento,
    p.data_pedido,
    p.data_prometida,
    v.data_viagem,
    e.data_hora_prevista,
    e.data_hora_chegada,
    e.status_entrega,
    e.sequencia_parada,
    e.distancia_cd_km,
    cp.qtd_pedida,
    e.quantidade_entregue,
    ROUND(cp.peso_kg, 2)   AS peso_kg,
    ROUND(cp.volume_m3, 3) AS volume_m3,
    ROUND(cr.custo_por_entrega, 2) AS custo_variavel_rateado,

    -- Indicadores por entrega (1 = sim, 0 = não): a MÉDIA vira percentual.
    CASE WHEN e.status_entrega IN ('Entregue', 'Parcial')
          AND e.data_hora_chegada::DATE <= p.data_prometida
         THEN 1 ELSE 0 END                                       AS flag_otd,
    CASE WHEN e.status_entrega = 'Entregue'
          AND e.data_hora_chegada::DATE <= p.data_prometida
         THEN 1 ELSE 0 END                                       AS flag_otif,
    CASE WHEN e.status_entrega = 'Entregue' THEN 1 ELSE 0 END    AS flag_sucesso,
    CASE WHEN COALESCE(oe.qtd_ocorrencias, 0) > 0 THEN 1 ELSE 0 END AS flag_ocorrencia,
    COALESCE(oe.qtd_ocorrencias, 0)                              AS qtd_ocorrencias,

    -- Tempos (em horas e dias). Ficam vazios quando não houve entrega.
    e.data_hora_chegada::DATE - p.data_prometida                 AS dias_atraso,
    ROUND(EXTRACT(EPOCH FROM (e.data_hora_chegada - p.data_pedido)) / 3600, 1)
                                                                 AS lead_time_horas,
    ROUND(EXTRACT(EPOCH FROM (e.data_hora_chegada - v.saida_realizada)) / 3600, 1)
                                                                 AS horas_transporte
FROM logistica.entregas AS e
JOIN logistica.pedidos              AS p  ON p.id_pedido   = e.id_pedido
JOIN logistica.viagens              AS v  ON v.id_viagem   = e.id_viagem
JOIN logistica.clientes             AS c  ON c.id_cliente  = p.id_cliente
JOIN logistica.regioes              AS r  ON r.id_regiao   = c.id_regiao
JOIN logistica.centros_distribuicao AS cd ON cd.id_cd      = v.id_cd
JOIN carga_pedido                   AS cp ON cp.id_pedido  = e.id_pedido
LEFT JOIN ocorrencias_entrega       AS oe ON oe.id_entrega = e.id_entrega
LEFT JOIN custo_rateado             AS cr ON cr.id_viagem  = e.id_viagem;


-- -----------------------------------------------------------------------------
-- 2. vw_viagens — UMA LINHA POR VIAGEM: carga, ocupação, custo e tempos
-- -----------------------------------------------------------------------------
CREATE VIEW logistica.vw_viagens AS
WITH carga AS (
    SELECT id_viagem,
           COUNT(*)       AS entregas_na_rota,
           SUM(peso_kg)   AS peso_kg,
           SUM(volume_m3) AS volume_m3,
           AVG(flag_otd)  AS otd_viagem
    FROM logistica.vw_entregas
    GROUP BY id_viagem
),
custo AS (
    SELECT id_viagem, SUM(valor) AS custo_variavel
    FROM logistica.custos_viagem
    GROUP BY id_viagem
)
SELECT
    v.id_viagem,
    v.data_viagem,
    v.id_cd,
    cd.nome_cd,
    v.id_veiculo,
    ve.placa,
    ve.tipo_veiculo,
    v.id_motorista,
    v.km_previsto,
    v.km_realizado,
    v.km_estimado,
    cg.entregas_na_rota,
    ROUND(cg.peso_kg, 1)   AS peso_kg,
    ROUND(cg.volume_m3, 2) AS volume_m3,
    ROUND(GREATEST(cg.peso_kg / ve.capacidade_kg, cg.volume_m3 / ve.capacidade_m3), 4)
                                                     AS taxa_ocupacao,
    ROUND(cu.custo_variavel, 2)                      AS custo_variavel,
    ROUND(cu.custo_variavel / v.km_realizado, 2)     AS custo_variavel_por_km,
    ROUND(EXTRACT(EPOCH FROM (v.saida_realizada - v.saida_prevista)) / 60)
                                                     AS atraso_saida_min,
    ROUND(EXTRACT(EPOCH FROM (v.retorno_realizado - v.saida_realizada)) / 3600, 1)
                                                     AS duracao_horas,
    ROUND(cg.otd_viagem, 4)                          AS otd_viagem
FROM logistica.viagens AS v
JOIN logistica.veiculos             AS ve ON ve.id_veiculo = v.id_veiculo
JOIN logistica.centros_distribuicao AS cd ON cd.id_cd      = v.id_cd
JOIN carga                          AS cg ON cg.id_viagem  = v.id_viagem
JOIN custo                          AS cu ON cu.id_viagem  = v.id_viagem;


-- -----------------------------------------------------------------------------
-- 3. vw_custos_mensais_veiculo — custo COMPLETO por veículo e mês:
--    variável + fixo + DEPRECIAÇÃO (calculada aqui, como decidimos na Etapa 1)
-- -----------------------------------------------------------------------------
CREATE VIEW logistica.vw_custos_mensais_veiculo AS
WITH meses AS (
    SELECT DISTINCT DATE_TRUNC('month', data)::DATE AS mes
    FROM logistica.calendario
),
variavel AS (
    SELECT id_veiculo, DATE_TRUNC('month', data_viagem)::DATE AS mes,
           SUM(custo_variavel) AS custo_variavel,
           SUM(km_realizado)   AS km,
           COUNT(*)            AS viagens
    FROM logistica.vw_viagens
    GROUP BY 1, 2
),
fixo AS (
    SELECT id_veiculo, mes_referencia AS mes, SUM(valor) AS custo_fixo
    FROM logistica.custos_fixos_veiculo
    GROUP BY 1, 2
)
SELECT
    m.mes,
    ve.id_veiculo,
    ve.placa,
    ve.tipo_veiculo,
    ve.id_cd_base,
    COALESCE(va.viagens, 0)                  AS viagens,
    COALESCE(va.km, 0)                       AS km,
    ROUND(COALESCE(va.custo_variavel, 0), 2) AS custo_variavel,
    ROUND(COALESCE(fx.custo_fixo, 0), 2)     AS custo_fixo,
    -- Depreciação linear: só enquanto o veículo está dentro da vida útil.
    CASE WHEN m.mes < ve.data_aquisicao + (ve.vida_util_anos || ' years')::INTERVAL
         THEN ROUND((ve.valor_aquisicao - ve.valor_residual) / (ve.vida_util_anos * 12), 2)
         ELSE 0 END                          AS depreciacao
FROM meses AS m
CROSS JOIN logistica.veiculos AS ve              -- todas as combinações mês × veículo
LEFT JOIN variavel AS va ON va.id_veiculo = ve.id_veiculo AND va.mes = m.mes
LEFT JOIN fixo     AS fx ON fx.id_veiculo = ve.id_veiculo AND fx.mes = m.mes
WHERE m.mes >= DATE_TRUNC('month', ve.data_aquisicao);


-- -----------------------------------------------------------------------------
-- 4. vw_kpis_mensais — PAINEL MENSAL com os principais indicadores
-- -----------------------------------------------------------------------------
CREATE VIEW logistica.vw_kpis_mensais AS
WITH entregas_mes AS (
    SELECT
        DATE_TRUNC('month', data_prometida)::DATE AS mes,
        COUNT(*)                                  AS entregas,
        AVG(flag_otd)                             AS otd,
        AVG(flag_otif)                            AS otif,
        AVG(flag_sucesso)                         AS taxa_sucesso,
        AVG(flag_ocorrencia)                      AS taxa_ocorrencias,
        AVG(lead_time_horas)                      AS lead_time_medio_horas
    FROM logistica.vw_entregas
    GROUP BY 1
),
custos_mes AS (
    SELECT mes,
           SUM(custo_variavel)                    AS custo_variavel,
           SUM(custo_fixo)                        AS custo_fixo,
           SUM(depreciacao)                       AS depreciacao,
           SUM(custo_variavel + custo_fixo + depreciacao) AS custo_total,
           SUM(km)                                AS km
    FROM logistica.vw_custos_mensais_veiculo
    GROUP BY mes
)
SELECT
    en.mes,
    en.entregas,
    ROUND(100 * en.otd, 1)                        AS otd_perc,
    ROUND(100 * en.otif, 1)                       AS otif_perc,
    ROUND(100 * (1 - en.otd), 1)                  AS taxa_atraso_perc,
    ROUND(100 * en.taxa_sucesso, 1)               AS taxa_sucesso_perc,
    ROUND(100 * en.taxa_ocorrencias, 1)           AS taxa_ocorrencias_perc,
    ROUND(en.lead_time_medio_horas, 1)            AS lead_time_medio_horas,
    ROUND(cm.custo_variavel)                      AS custo_variavel,
    ROUND(cm.custo_fixo)                          AS custo_fixo,
    ROUND(cm.depreciacao)                         AS depreciacao,
    ROUND(cm.custo_total)                         AS custo_total,
    ROUND(cm.custo_total / en.entregas, 2)        AS custo_por_entrega,
    ROUND(cm.custo_total / NULLIF(cm.km, 0), 2)   AS custo_por_km
FROM entregas_mes AS en
JOIN custos_mes   AS cm ON cm.mes = en.mes
WHERE en.mes < '2026-12-01'                       -- dezembro/2026 ainda está incompleto
ORDER BY en.mes;


-- -----------------------------------------------------------------------------
-- 5. CONFERÊNCIA — as views foram criadas?
-- -----------------------------------------------------------------------------
SELECT table_name AS view_criada
FROM information_schema.views
WHERE table_schema = 'logistica'
ORDER BY table_name;
