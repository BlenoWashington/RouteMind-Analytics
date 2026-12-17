-- =============================================================================
-- RouteMind Analytics — Consultas SQL: NÍVEL BÁSICO
-- Rotaluz Distribuição (EMPRESA FICTÍCIA — DADOS SIMULADOS)
--
-- Como usar no pgAdmin (Query Tool, conectado ao banco "routemind"):
--   1. Selecione SÓ a consulta que quer rodar (do SELECT até o ponto e vírgula).
--   2. Aperte F5. O pgAdmin executa apenas o trecho selecionado.
--   3. O resultado aparece na grade de baixo (Data Output).
--
-- Linhas que começam com "--" são COMENTÁRIOS: o banco ignora.
-- =============================================================================


-- -----------------------------------------------------------------------------
-- 1. SELECT e FROM — "mostre ESTAS colunas DESTA tabela"
-- Pergunta: quais são os nossos centros de distribuição?
-- -----------------------------------------------------------------------------
SELECT id_cd, nome_cd, cidade, uf, capacidade_pallets
FROM logistica.centros_distribuicao;


-- -----------------------------------------------------------------------------
-- 2. WHERE — "só as linhas que atendem a esta condição" (um FILTRO)
-- Pergunta: quais veículos da frota são carretas?
-- -----------------------------------------------------------------------------
SELECT id_veiculo, placa, tipo_veiculo, capacidade_kg, id_cd_base
FROM logistica.veiculos
WHERE tipo_veiculo = 'Carreta';            -- texto sempre entre aspas simples


-- -----------------------------------------------------------------------------
-- 3. ORDER BY — ordenar o resultado
-- Pergunta: quais são os veículos mais ANTIGOS da frota?
-- ASC = crescente (padrão) | DESC = decrescente
-- LIMIT = mostrar só as primeiras N linhas
-- -----------------------------------------------------------------------------
SELECT placa, tipo_veiculo, data_aquisicao, valor_aquisicao
FROM logistica.veiculos
ORDER BY data_aquisicao ASC                -- mais antigo primeiro
LIMIT 10;


-- -----------------------------------------------------------------------------
-- 4. WHERE com várias condições: AND, OR, IN, BETWEEN
-- Pergunta: quais motoristas de Cajamar (CD 1) têm CNH D ou E
--           e foram admitidos entre 2020 e 2024?
-- -----------------------------------------------------------------------------
SELECT id_motorista, nome, categoria_cnh, data_admissao
FROM logistica.motoristas
WHERE id_cd_base = 1
  AND categoria_cnh IN ('D', 'E')                          -- IN = "está nesta lista"
  AND data_admissao BETWEEN '2020-01-01' AND '2024-12-31'  -- BETWEEN = "entre" (inclui as pontas)
ORDER BY data_admissao;


-- -----------------------------------------------------------------------------
-- 5. DISTINCT — valores sem repetição
-- Pergunta: que tipos de ocorrência existem na operação?
-- -----------------------------------------------------------------------------
SELECT DISTINCT tipo_ocorrencia
FROM logistica.ocorrencias
ORDER BY tipo_ocorrencia;


-- -----------------------------------------------------------------------------
-- 6. Funções de agregação: COUNT, SUM, AVG, MIN, MAX
-- Resumem MUITAS linhas em UM número.
-- Pergunta: qual o tamanho da operação de entregas?
-- AS dá um apelido (alias) para a coluna do resultado.
-- -----------------------------------------------------------------------------
SELECT
    COUNT(*)                         AS total_entregas,
    SUM(quantidade_entregue)         AS caixas_entregues,
    ROUND(AVG(distancia_cd_km), 1)   AS distancia_media_km,
    MIN(data_hora_prevista)::DATE    AS primeira_entrega,
    MAX(data_hora_prevista)::DATE    AS ultima_entrega
FROM logistica.entregas;


-- -----------------------------------------------------------------------------
-- 7. GROUP BY — agregar POR GRUPO
-- Pergunta: quantas entregas tivemos em cada status?
-- Regra: toda coluna do SELECT que NÃO é agregação precisa estar no GROUP BY.
-- -----------------------------------------------------------------------------
SELECT
    status_entrega,
    COUNT(*) AS quantidade
FROM logistica.entregas
GROUP BY status_entrega
ORDER BY quantidade DESC;


-- -----------------------------------------------------------------------------
-- 8. GROUP BY com cálculo de percentual
-- Mesma pergunta, agora com a PARTICIPAÇÃO de cada status no total.
-- O "* 100.0" força a conta com casas decimais.
-- -----------------------------------------------------------------------------
SELECT
    status_entrega,
    COUNT(*) AS quantidade,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM logistica.entregas), 2) AS percentual
FROM logistica.entregas
GROUP BY status_entrega
ORDER BY quantidade DESC;


-- -----------------------------------------------------------------------------
-- 9. HAVING — filtrar DEPOIS de agrupar
-- WHERE filtra LINHAS (antes de agrupar); HAVING filtra GRUPOS (depois).
-- Pergunta: quais clientes fizeram mais de 300 pedidos no período?
-- -----------------------------------------------------------------------------
SELECT
    id_cliente,
    COUNT(*) AS total_pedidos
FROM logistica.pedidos
GROUP BY id_cliente
HAVING COUNT(*) > 300
ORDER BY total_pedidos DESC;


-- -----------------------------------------------------------------------------
-- 10. Juntando tudo — pergunta de gestão de frota
-- Pergunta: quantos veículos de cada tipo temos, qual a capacidade total
--           e quanto foi investido em cada tipo?
-- -----------------------------------------------------------------------------
SELECT
    tipo_veiculo,
    COUNT(*)              AS qtd_veiculos,
    SUM(capacidade_kg)    AS capacidade_total_kg,
    SUM(valor_aquisicao)  AS investimento_total
FROM logistica.veiculos
WHERE ativo = TRUE
GROUP BY tipo_veiculo
ORDER BY investimento_total DESC;
