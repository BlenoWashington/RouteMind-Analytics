-- =============================================================================
-- RouteMind Analytics — Os 14 KPIs logísticos em SQL
-- Rotaluz Distribuição (EMPRESA FICTÍCIA — DADOS SIMULADOS)
--
-- Todas as consultas usam as VIEWS (sql/03_views/01_criar_views.sql), onde as
-- regras de negócio já estão definidas. Período: dez/2024 a nov/2026.
-- Documentação completa de cada KPI: docs/kpis_logisticos.md
-- =============================================================================


-- KPIs 01, 02, 03, 06, 07, 13 e 14 — NÍVEL DE SERVIÇO (uma consulta, vários KPIs)
SELECT
    COUNT(*)                                     AS total_entregas,
    ROUND(100 * AVG(flag_otif), 1)               AS kpi01_otif_perc,
    ROUND(100 * AVG(flag_otd), 1)                AS kpi02_otd_perc,
    ROUND(AVG(lead_time_horas), 1)               AS kpi03_lead_time_horas,
    ROUND(100 * (1 - AVG(flag_otd)), 1)          AS kpi06_taxa_atraso_perc,
    ROUND(100 * AVG(flag_ocorrencia), 1)         AS kpi07_taxa_ocorrencias_perc,
    ROUND(AVG(horas_transporte), 1)              AS kpi13_tempo_transporte_horas,
    ROUND(100 * AVG(flag_sucesso), 1)            AS kpi14_indice_sucesso_perc
FROM logistica.vw_entregas
WHERE data_prometida < '2026-12-01';


-- KPIs 04 e 05 — CUSTO POR ENTREGA e CUSTO POR KM (custo completo)
WITH custo AS (
    SELECT SUM(custo_variavel + custo_fixo + depreciacao) AS total,
           SUM(km)                                        AS km
    FROM logistica.vw_custos_mensais_veiculo
    WHERE mes < '2026-12-01'
),
volume AS (
    SELECT COUNT(*) AS entregas
    FROM logistica.vw_entregas
    WHERE data_prometida < '2026-12-01'
)
SELECT
    ROUND(custo.total)                        AS custo_total,
    ROUND(custo.total / volume.entregas, 2)   AS kpi04_custo_por_entrega,
    ROUND(custo.total / custo.km, 2)          AS kpi05_custo_por_km
FROM custo, volume;


-- KPI 08 — PRODUTIVIDADE POR VEÍCULO (por tipo), por dia útil
WITH dias AS (
    SELECT COUNT(*) AS uteis
    FROM logistica.calendario
    WHERE NOT fim_de_semana AND NOT feriado AND data < '2026-12-01'
)
SELECT
    v.tipo_veiculo,
    COUNT(DISTINCT v.id_veiculo)                                              AS veiculos,
    ROUND(SUM(v.entregas_na_rota)::NUMERIC / COUNT(DISTINCT v.id_veiculo) / d.uteis, 1)
                                                                              AS entregas_por_veiculo_dia,
    ROUND(SUM(v.km_realizado) / COUNT(DISTINCT v.id_veiculo) / d.uteis, 1)    AS km_por_veiculo_dia
FROM logistica.vw_viagens AS v
CROSS JOIN dias AS d
WHERE v.data_viagem < '2026-12-01'
GROUP BY v.tipo_veiculo, d.uteis
ORDER BY entregas_por_veiculo_dia DESC;


-- KPI 09 — TAXA DE OCUPAÇÃO DOS VEÍCULOS (geral e por tipo)
SELECT
    COALESCE(tipo_veiculo, 'TOTAL')                               AS tipo_veiculo,
    ROUND(100 * AVG(taxa_ocupacao), 1)                            AS kpi09_ocupacao_perc,
    ROUND(100.0 * AVG(CASE WHEN taxa_ocupacao < 0.5 THEN 1 ELSE 0 END), 1) AS viagens_abaixo_50_perc
FROM logistica.vw_viagens
WHERE data_viagem < '2026-12-01'
GROUP BY ROLLUP (tipo_veiculo)              -- ROLLUP acrescenta a linha de TOTAL
ORDER BY kpi09_ocupacao_perc;


-- KPI 10 — DESEMPENHO POR CENTRO DE DISTRIBUIÇÃO
SELECT
    nome_cd,
    COUNT(*)                              AS entregas,
    ROUND(100 * AVG(flag_otd), 1)         AS otd_perc,
    ROUND(100 * AVG(flag_otif), 1)        AS otif_perc,
    ROUND(100 * AVG(flag_ocorrencia), 1)  AS ocorrencias_perc,
    ROUND(AVG(lead_time_horas), 1)        AS lead_time_horas
FROM logistica.vw_entregas
WHERE data_prometida < '2026-12-01'
GROUP BY nome_cd
ORDER BY otd_perc;


-- KPI 11 — DESEMPENHO POR REGIÃO
SELECT
    nome_regiao,
    COUNT(*)                              AS entregas,
    ROUND(100 * AVG(flag_otd), 1)         AS otd_perc,
    ROUND(100 * AVG(flag_otif), 1)        AS otif_perc,
    ROUND(100 * AVG(flag_ocorrencia), 1)  AS ocorrencias_perc,
    ROUND(AVG(lead_time_horas), 1)        AS lead_time_horas
FROM logistica.vw_entregas
WHERE data_prometida < '2026-12-01'
GROUP BY nome_regiao
ORDER BY otd_perc;


-- KPI 12 — EVOLUÇÃO MENSAL DOS CUSTOS LOGÍSTICOS
SELECT
    TO_CHAR(mes, 'YYYY-MM')                                         AS mes,
    custo_variavel, custo_fixo, depreciacao, custo_total,
    ROUND(100.0 * (custo_total / LAG(custo_total) OVER (ORDER BY mes) - 1), 1) AS variacao_perc
FROM logistica.vw_kpis_mensais
ORDER BY mes;
