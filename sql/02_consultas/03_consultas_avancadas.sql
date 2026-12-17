-- =============================================================================
-- RouteMind Analytics — Consultas SQL: NÍVEL AVANÇADO
-- Rotaluz Distribuição (EMPRESA FICTÍCIA — DADOS SIMULADOS)
--
-- Novos recursos:
--   * SUBCONSULTA: uma consulta dentro de outra
--   * CTE (WITH): "tabelas temporárias com nome", que organizam consultas longas
--   * FUNÇÕES DE JANELA (OVER): cálculos que olham para OUTRAS linhas
--     (ranking, mês anterior, acumulado) SEM juntar tudo numa linha só
--
-- Como usar no pgAdmin: selecione UMA consulta inteira (do WITH ou SELECT até o ;)
-- e aperte F5.
-- =============================================================================


-- -----------------------------------------------------------------------------
-- 1. SUBCONSULTA — clientes com OTD ABAIXO da média da empresa
-- A subconsulta dentro do HAVING calcula a média geral; a consulta de fora
-- compara cada cliente com ela.
-- Uso prático: lista de clientes para o time comercial acompanhar de perto.
-- -----------------------------------------------------------------------------
SELECT
    c.id_cliente,
    c.nome_fantasia,
    c.cidade,
    COUNT(*) AS entregas,
    ROUND(100.0 * AVG(CASE WHEN e.status_entrega IN ('Entregue', 'Parcial')
                            AND e.data_hora_chegada::DATE <= p.data_prometida
                           THEN 1 ELSE 0 END), 1) AS otd_cliente
FROM logistica.entregas AS e
JOIN logistica.pedidos  AS p ON p.id_pedido  = e.id_pedido
JOIN logistica.clientes AS c ON c.id_cliente = p.id_cliente
GROUP BY c.id_cliente, c.nome_fantasia, c.cidade
HAVING COUNT(*) >= 50                                       -- só clientes relevantes
   AND AVG(CASE WHEN e.status_entrega IN ('Entregue', 'Parcial')
                 AND e.data_hora_chegada::DATE <= p.data_prometida
                THEN 1 ELSE 0 END)
       < (SELECT AVG(CASE WHEN e2.status_entrega IN ('Entregue', 'Parcial')
                           AND e2.data_hora_chegada::DATE <= p2.data_prometida
                          THEN 1 ELSE 0 END)
          FROM logistica.entregas e2
          JOIN logistica.pedidos  p2 ON p2.id_pedido = e2.id_pedido)
ORDER BY otd_cliente
LIMIT 15;


-- -----------------------------------------------------------------------------
-- 2. CTE (WITH) — escrever a regra do OTD UMA VEZ e reutilizar
-- Compare com a consulta 1: a regra fica num só lugar, e a consulta final
-- fica curta e legível. Em empresas, CTEs são o padrão para SQL de análise.
-- Pergunta: OTD por CD e por trimestre — o problema de Contagem é recente ou antigo?
-- -----------------------------------------------------------------------------
WITH base_entregas AS (
    SELECT
        v.id_cd,
        p.data_prometida,
        CASE WHEN e.status_entrega IN ('Entregue', 'Parcial')
              AND e.data_hora_chegada::DATE <= p.data_prometida
             THEN 1 ELSE 0 END AS no_prazo
    FROM logistica.entregas AS e
    JOIN logistica.pedidos  AS p ON p.id_pedido = e.id_pedido
    JOIN logistica.viagens  AS v ON v.id_viagem = e.id_viagem
)
SELECT
    cd.nome_cd,
    TO_CHAR(DATE_TRUNC('quarter', b.data_prometida), 'YYYY-"T"Q') AS trimestre,
    COUNT(*)                          AS entregas,
    ROUND(100.0 * AVG(b.no_prazo), 1) AS otd_percentual
FROM base_entregas AS b
JOIN logistica.centros_distribuicao AS cd ON cd.id_cd = b.id_cd
WHERE b.data_prometida < '2026-12-01'                       -- ignora o mês incompleto
GROUP BY cd.nome_cd, DATE_TRUNC('quarter', b.data_prometida)
ORDER BY cd.nome_cd, DATE_TRUNC('quarter', b.data_prometida);


-- -----------------------------------------------------------------------------
-- 3. FUNÇÃO DE JANELA: RANK() — ranking DENTRO de cada grupo
-- PARTITION BY = "reinicia o ranking para cada tipo de veículo".
-- Pergunta do diretor: qual veículo possui maior custo operacional por km,
-- comparado com veículos do MESMO tipo?
-- -----------------------------------------------------------------------------
WITH custo_por_veiculo AS (
    SELECT
        ve.id_veiculo,
        ve.placa,
        ve.tipo_veiculo,
        DATE_PART('year', AGE(DATE '2026-11-30', ve.data_aquisicao)) AS idade_anos,
        SUM(cv.valor)                                           AS custo_variavel,
        (SELECT SUM(km_realizado) FROM logistica.viagens v2
          WHERE v2.id_veiculo = ve.id_veiculo)                  AS km_total
    FROM logistica.veiculos AS ve
    JOIN logistica.viagens       AS v  ON v.id_veiculo = ve.id_veiculo
    JOIN logistica.custos_viagem AS cv ON cv.id_viagem = v.id_viagem
    GROUP BY ve.id_veiculo, ve.placa, ve.tipo_veiculo, ve.data_aquisicao
)
SELECT
    tipo_veiculo,
    placa,
    idade_anos,
    ROUND(custo_variavel / km_total, 2) AS custo_por_km,
    RANK() OVER (PARTITION BY tipo_veiculo
                 ORDER BY custo_variavel / km_total DESC) AS ranking_no_tipo
FROM custo_por_veiculo
ORDER BY tipo_veiculo, ranking_no_tipo;


-- -----------------------------------------------------------------------------
-- 4. FUNÇÃO DE JANELA: LAG() — comparar com o mês ANTERIOR
-- LAG(coluna) "olha uma linha para trás" na ordem definida.
-- Pergunta do diretor: como evoluíram os custos logísticos ao longo dos meses?
-- -----------------------------------------------------------------------------
WITH custos_mes AS (
    SELECT
        DATE_TRUNC('month', v.data_viagem)::DATE AS mes,
        SUM(cv.valor)                            AS custo_variavel
    FROM logistica.custos_viagem AS cv
    JOIN logistica.viagens       AS v ON v.id_viagem = cv.id_viagem
    WHERE v.data_viagem < '2026-12-01'
    GROUP BY 1
)
SELECT
    TO_CHAR(mes, 'YYYY-MM')                            AS mes,
    ROUND(custo_variavel)                              AS custo_variavel,
    ROUND(LAG(custo_variavel) OVER (ORDER BY mes))     AS mes_anterior,
    ROUND(100.0 * (custo_variavel / LAG(custo_variavel) OVER (ORDER BY mes) - 1), 1)
                                                       AS variacao_percentual,
    ROUND(SUM(custo_variavel) OVER (PARTITION BY DATE_PART('year', mes)
                                    ORDER BY mes))     AS acumulado_no_ano
FROM custos_mes
ORDER BY mes;


-- -----------------------------------------------------------------------------
-- 5. CURVA ABC DE CLIENTES com função de janela (SOMA ACUMULADA)
-- Classe A = clientes que somam os primeiros 80% do volume (caixas);
-- B = os próximos 15%; C = os 5% finais.
-- Uso prático: priorizar atendimento e negociação com os clientes classe A.
-- -----------------------------------------------------------------------------
WITH volume_cliente AS (
    SELECT p.id_cliente, SUM(i.quantidade) AS caixas
    FROM logistica.pedidos      AS p
    JOIN logistica.itens_pedido AS i ON i.id_pedido = p.id_pedido
    GROUP BY p.id_cliente
),
acumulado AS (
    SELECT
        id_cliente,
        caixas,
        SUM(caixas) OVER (ORDER BY caixas DESC) * 1.0
            / SUM(caixas) OVER ()                    AS perc_acumulado
    FROM volume_cliente
)
SELECT
    CASE WHEN perc_acumulado <= 0.80 THEN 'A'
         WHEN perc_acumulado <= 0.95 THEN 'B'
         ELSE 'C' END                                AS classe_abc,
    COUNT(*)                                         AS qtd_clientes,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS perc_clientes,
    SUM(caixas)                                      AS caixas,
    ROUND(100.0 * SUM(caixas) / SUM(SUM(caixas)) OVER (), 1) AS perc_volume
FROM acumulado
GROUP BY 1
ORDER BY 1;


-- -----------------------------------------------------------------------------
-- 6. ROTAS COM MAIOR TEMPO DE TRANSPORTE
-- Tempo real de transporte = da saída do CD até a chegada no cliente.
-- Subtrair dois TIMESTAMP dá um INTERVAL; EXTRACT(EPOCH ...) converte em segundos.
-- Pergunta do diretor: quais rotas apresentam maior tempo de transporte?
-- -----------------------------------------------------------------------------
SELECT
    cd.nome_cd                                         AS origem,
    c.cidade                                           AS destino,
    COUNT(*)                                           AS entregas,
    ROUND(AVG(e.distancia_cd_km))                      AS distancia_media_km,
    ROUND(AVG(EXTRACT(EPOCH FROM (e.data_hora_chegada - v.saida_realizada)) / 3600), 1)
                                                       AS horas_medias_ate_cliente,
    ROUND(PERCENTILE_CONT(0.9) WITHIN GROUP (
          ORDER BY EXTRACT(EPOCH FROM (e.data_hora_chegada - v.saida_realizada)) / 3600)::NUMERIC, 1)
                                                       AS horas_p90
FROM logistica.entregas AS e
JOIN logistica.viagens              AS v  ON v.id_viagem  = e.id_viagem
JOIN logistica.pedidos              AS p  ON p.id_pedido  = e.id_pedido
JOIN logistica.clientes             AS c  ON c.id_cliente = p.id_cliente
JOIN logistica.centros_distribuicao AS cd ON cd.id_cd     = v.id_cd
WHERE e.data_hora_chegada IS NOT NULL
GROUP BY cd.nome_cd, c.cidade
ORDER BY horas_medias_ate_cliente DESC
LIMIT 10;


-- -----------------------------------------------------------------------------
-- 7. TAXA DE OCUPAÇÃO DOS VEÍCULOS (sua pergunta 4, segunda parte)
-- Ocupação = MAIOR entre (peso carregado ÷ capacidade em kg) e
--            (volume carregado ÷ capacidade em m³). O que "enche" primeiro manda.
-- GREATEST() devolve o maior valor entre os informados.
-- -----------------------------------------------------------------------------
WITH carga_viagem AS (
    SELECT
        e.id_viagem,
        SUM(i.quantidade * pr.peso_unit_kg)   AS peso_kg,
        SUM(i.quantidade * pr.volume_unit_m3) AS volume_m3
    FROM logistica.entregas     AS e
    JOIN logistica.itens_pedido AS i  ON i.id_pedido   = e.id_pedido
    JOIN logistica.produtos     AS pr ON pr.id_produto = i.id_produto
    GROUP BY e.id_viagem
),
ocupacao AS (
    SELECT
        ve.tipo_veiculo,
        GREATEST(cg.peso_kg / ve.capacidade_kg, cg.volume_m3 / ve.capacidade_m3) AS taxa
    FROM carga_viagem AS cg
    JOIN logistica.viagens  AS v  ON v.id_viagem  = cg.id_viagem
    JOIN logistica.veiculos AS ve ON ve.id_veiculo = v.id_veiculo
)
SELECT
    tipo_veiculo,
    COUNT(*)                                                      AS viagens,
    ROUND(100 * AVG(taxa), 1)                                     AS ocupacao_media_perc,
    ROUND(100.0 * AVG(CASE WHEN taxa < 0.5 THEN 1 ELSE 0 END), 1) AS perc_viagens_abaixo_50
FROM ocupacao
GROUP BY tipo_veiculo
ORDER BY ocupacao_media_perc;
