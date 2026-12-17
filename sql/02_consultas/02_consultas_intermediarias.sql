-- =============================================================================
-- RouteMind Analytics — Consultas SQL: NÍVEL INTERMEDIÁRIO
-- Rotaluz Distribuição (EMPRESA FICTÍCIA — DADOS SIMULADOS)
--
-- Novos comandos: JOIN (juntar tabelas), CASE WHEN (regras "se... então"),
-- funções de data (DATE_TRUNC, EXTRACT) e LEFT JOIN.
--
-- Como usar no pgAdmin: selecione UMA consulta (do SELECT até o ;) e aperte F5.
-- =============================================================================


-- -----------------------------------------------------------------------------
-- 1. INNER JOIN — juntar duas tabelas pela chave
-- A tabela "entregas" não tem a data PROMETIDA ao cliente: ela está em "pedidos".
-- O JOIN liga as duas pela coluna em comum (id_pedido).
-- "e" e "p" são APELIDOS das tabelas, para escrever menos.
-- -----------------------------------------------------------------------------
SELECT
    e.id_entrega,
    p.data_prometida,
    e.data_hora_chegada,
    e.status_entrega
FROM logistica.entregas AS e
INNER JOIN logistica.pedidos AS p
        ON p.id_pedido = e.id_pedido       -- a "ponte" entre as tabelas
LIMIT 20;


-- -----------------------------------------------------------------------------
-- 2. CASE WHEN — classificar cada linha com uma regra de negócio
-- Regra do OTD (On Time Delivery, entrega no prazo):
--   a entrega precisa ter ACONTECIDO (Entregue ou Parcial)
--   e a data de chegada precisa ser ATÉ a data prometida.
-- -----------------------------------------------------------------------------
SELECT
    e.id_entrega,
    p.data_prometida,
    e.data_hora_chegada::DATE AS data_chegada,     -- ::DATE corta a hora
    e.status_entrega,
    CASE
        WHEN e.status_entrega IN ('Não entregue', 'Devolvida') THEN 'Falha na entrega'
        WHEN e.data_hora_chegada::DATE <= p.data_prometida      THEN 'No prazo'
        ELSE 'Atrasada'
    END AS situacao_prazo
FROM logistica.entregas AS e
JOIN logistica.pedidos AS p ON p.id_pedido = e.id_pedido   -- JOIN = INNER JOIN
LIMIT 20;


-- -----------------------------------------------------------------------------
-- 3. OTD e OTIF da operação inteira
-- Truque: CASE devolve 1 (atende) ou 0 (não atende); a MÉDIA disso é o percentual.
-- OTIF (On Time In Full) = no prazo E completo (status 'Entregue', sem falta).
-- -----------------------------------------------------------------------------
SELECT
    COUNT(*) AS total_entregas,
    ROUND(100.0 * AVG(CASE WHEN e.status_entrega IN ('Entregue', 'Parcial')
                            AND e.data_hora_chegada::DATE <= p.data_prometida
                           THEN 1 ELSE 0 END), 1) AS otd_percentual,
    ROUND(100.0 * AVG(CASE WHEN e.status_entrega = 'Entregue'
                            AND e.data_hora_chegada::DATE <= p.data_prometida
                           THEN 1 ELSE 0 END), 1) AS otif_percentual
FROM logistica.entregas AS e
JOIN logistica.pedidos AS p ON p.id_pedido = e.id_pedido;


-- -----------------------------------------------------------------------------
-- 4. OTD POR CENTRO DE DISTRIBUIÇÃO — três tabelas no JOIN
-- Caminho: entregas → pedidos (prazo) e entregas → viagens → CD (nome).
-- Pergunta do diretor: qual CD tem o pior desempenho de prazo?
-- -----------------------------------------------------------------------------
SELECT
    cd.nome_cd,
    COUNT(*) AS entregas,
    ROUND(100.0 * AVG(CASE WHEN e.status_entrega IN ('Entregue', 'Parcial')
                            AND e.data_hora_chegada::DATE <= p.data_prometida
                           THEN 1 ELSE 0 END), 1) AS otd_percentual
FROM logistica.entregas AS e
JOIN logistica.pedidos              AS p  ON p.id_pedido = e.id_pedido
JOIN logistica.viagens              AS v  ON v.id_viagem = e.id_viagem
JOIN logistica.centros_distribuicao AS cd ON cd.id_cd    = v.id_cd
GROUP BY cd.nome_cd
ORDER BY otd_percentual;                    -- pior primeiro


-- -----------------------------------------------------------------------------
-- 5. OTD POR REGIÃO DE ENTREGA
-- Caminho: entregas → pedidos → clientes → regioes.
-- Pergunta do diretor: qual região apresenta o maior índice de atrasos?
-- -----------------------------------------------------------------------------
SELECT
    r.nome_regiao,
    COUNT(*) AS entregas,
    ROUND(100.0 * AVG(CASE WHEN e.status_entrega IN ('Entregue', 'Parcial')
                            AND e.data_hora_chegada::DATE <= p.data_prometida
                           THEN 1 ELSE 0 END), 1) AS otd_percentual
FROM logistica.entregas AS e
JOIN logistica.pedidos  AS p ON p.id_pedido  = e.id_pedido
JOIN logistica.clientes AS c ON c.id_cliente = p.id_cliente
JOIN logistica.regioes  AS r ON r.id_regiao  = c.id_regiao
GROUP BY r.nome_regiao
ORDER BY otd_percentual;


-- -----------------------------------------------------------------------------
-- 6. FUNÇÕES DE DATA — evolução mensal do OTD
-- DATE_TRUNC('month', data) "arredonda" a data para o 1º dia do mês,
-- permitindo agrupar por mês. TO_CHAR formata a data como texto (ex.: 2025-03).
-- -----------------------------------------------------------------------------
SELECT
    TO_CHAR(DATE_TRUNC('month', p.data_prometida), 'YYYY-MM') AS mes,
    COUNT(*) AS entregas,
    ROUND(100.0 * AVG(CASE WHEN e.status_entrega IN ('Entregue', 'Parcial')
                            AND e.data_hora_chegada::DATE <= p.data_prometida
                           THEN 1 ELSE 0 END), 1) AS otd_percentual
FROM logistica.entregas AS e
JOIN logistica.pedidos AS p ON p.id_pedido = e.id_pedido
GROUP BY DATE_TRUNC('month', p.data_prometida)
ORDER BY DATE_TRUNC('month', p.data_prometida);


-- -----------------------------------------------------------------------------
-- 7. EXTRACT — atraso por dia da semana da viagem
-- EXTRACT(ISODOW FROM data) devolve o dia da semana: 1 = segunda ... 7 = domingo.
-- Pergunta: existe dia da semana com mais atrasos?
-- -----------------------------------------------------------------------------
SELECT
    EXTRACT(ISODOW FROM v.data_viagem) AS dia_semana_num,
    TO_CHAR(v.data_viagem, 'TMDay')    AS dia_semana,
    COUNT(*) AS entregas,
    ROUND(100.0 * AVG(CASE WHEN e.status_entrega IN ('Entregue', 'Parcial')
                            AND e.data_hora_chegada::DATE <= p.data_prometida
                           THEN 0 ELSE 1 END), 1) AS taxa_atraso_ou_falha
FROM logistica.entregas AS e
JOIN logistica.pedidos AS p ON p.id_pedido = e.id_pedido
JOIN logistica.viagens AS v ON v.id_viagem = e.id_viagem
GROUP BY 1, 2                              -- 1 e 2 = 1ª e 2ª colunas do SELECT
ORDER BY 1;


-- -----------------------------------------------------------------------------
-- 8. LEFT JOIN — manter TODAS as linhas da tabela da esquerda
-- INNER JOIN mostra só o que tem par nas duas tabelas.
-- LEFT JOIN mantém todas as entregas, mesmo as SEM ocorrência (ficam com NULL).
-- Pergunta: quantas entregas tiveram pelo menos uma ocorrência?
-- -----------------------------------------------------------------------------
SELECT
    CASE WHEN o.id_ocorrencia IS NULL THEN 'Sem ocorrência'
         ELSE 'Com ocorrência' END AS situacao,
    COUNT(DISTINCT e.id_entrega) AS entregas
FROM logistica.entregas AS e
LEFT JOIN logistica.ocorrencias AS o ON o.id_entrega = e.id_entrega
GROUP BY 1;


-- -----------------------------------------------------------------------------
-- 9. CUSTO POR KM POR TIPO DE VEÍCULO (sua pergunta 4, primeira parte)
-- Somente custos VARIÁVEIS por enquanto; fixos e depreciação entram na Etapa 6.
-- Uma subconsulta soma os custos de cada viagem antes do JOIN, para não
-- multiplicar os km (cada viagem tem vários lançamentos de custo).
-- -----------------------------------------------------------------------------
SELECT
    ve.tipo_veiculo,
    COUNT(*)                                        AS viagens,
    ROUND(SUM(cv.custo_viagem))                     AS custo_variavel_total,
    ROUND(SUM(v.km_realizado))                      AS km_total,
    ROUND(SUM(cv.custo_viagem) / SUM(v.km_realizado), 2) AS custo_por_km
FROM logistica.viagens AS v
JOIN logistica.veiculos AS ve ON ve.id_veiculo = v.id_veiculo
JOIN (SELECT id_viagem, SUM(valor) AS custo_viagem
      FROM logistica.custos_viagem
      GROUP BY id_viagem) AS cv ON cv.id_viagem = v.id_viagem
GROUP BY ve.tipo_veiculo
ORDER BY custo_por_km DESC;
