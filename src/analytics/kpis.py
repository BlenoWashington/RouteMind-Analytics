"""
Cálculo dos 14 KPIs logísticos da Rotaluz Distribuição
(EMPRESA FICTÍCIA — DADOS SIMULADOS).

Cada KPI é uma FUNÇÃO pequena e reutilizável, que recebe as tabelas (DataFrames)
lidas das views do banco e devolve o resultado. As mesmas funções servem para o
número geral, para um mês, para um CD ou para uma região: basta filtrar a tabela
antes de chamar a função.

Como rodar (na pasta do projeto, com o .venv ativo):
    python -m src.analytics.kpis

Saída: tabela-resumo na tela e o arquivo reports/kpis_resumo.csv.
As fórmulas e interpretações estão documentadas em docs/kpis_logisticos.md.
"""

from pathlib import Path

import pandas as pd

from src.config.conexao import criar_engine

RAIZ_PROJETO = Path(__file__).resolve().parents[2]
FIM_PERIODO = "2026-12-01"   # dezembro/2026 ainda está incompleto


# =============================================================================
# 1. Leitura das views
# =============================================================================
def carregar_views() -> dict[str, pd.DataFrame]:
    """Lê as views de indicadores do banco e devolve um dicionário de tabelas."""
    engine = criar_engine()
    entregas = pd.read_sql(
        f"SELECT * FROM logistica.vw_entregas WHERE data_prometida < '{FIM_PERIODO}'", engine)
    viagens = pd.read_sql(
        f"SELECT * FROM logistica.vw_viagens WHERE data_viagem < '{FIM_PERIODO}'", engine)
    custos = pd.read_sql(
        f"SELECT * FROM logistica.vw_custos_mensais_veiculo WHERE mes < '{FIM_PERIODO}'", engine)
    dias_uteis = pd.read_sql(
        f"""SELECT COUNT(*) AS n FROM logistica.calendario
            WHERE NOT fim_de_semana AND NOT feriado AND data < '{FIM_PERIODO}'""", engine)["n"].iloc[0]
    return {"entregas": entregas, "viagens": viagens, "custos": custos, "dias_uteis": int(dias_uteis)}


# =============================================================================
# 2. KPIs de NÍVEL DE SERVIÇO (tabela de entregas)
# =============================================================================
def otif(entregas: pd.DataFrame) -> float:
    """KPI 1 — % de entregas no prazo E completas (On Time In Full)."""
    return entregas["flag_otif"].mean() * 100


def otd(entregas: pd.DataFrame) -> float:
    """KPI 2 — % de entregas realizadas até a data prometida (On Time Delivery)."""
    return entregas["flag_otd"].mean() * 100


def lead_time_medio_horas(entregas: pd.DataFrame) -> float:
    """KPI 3 — tempo médio do pedido até a chegada ao cliente, em horas."""
    return entregas["lead_time_horas"].mean()


def taxa_atraso(entregas: pd.DataFrame) -> float:
    """KPI 6 — % de entregas que NÃO foram feitas no prazo (complemento do OTD)."""
    return 100 - otd(entregas)


def taxa_ocorrencias(entregas: pd.DataFrame) -> float:
    """KPI 7 — % de entregas com pelo menos uma ocorrência registrada."""
    return entregas["flag_ocorrencia"].mean() * 100


def tempo_medio_entrega_horas(entregas: pd.DataFrame) -> float:
    """KPI 13 — tempo médio de transporte: da saída do CD até a chegada, em horas."""
    return entregas["horas_transporte"].mean()


def indice_sucesso(entregas: pd.DataFrame) -> float:
    """KPI 14 — % de entregas concluídas com status 'Entregue' (sem falha nem falta)."""
    return entregas["flag_sucesso"].mean() * 100


# =============================================================================
# 3. KPIs de CUSTO (custos mensais por veículo)
# =============================================================================
def custo_total(custos: pd.DataFrame) -> float:
    """Custo logístico completo: variável + fixo + depreciação."""
    return (custos["custo_variavel"] + custos["custo_fixo"] + custos["depreciacao"]).sum()


def custo_por_entrega(custos: pd.DataFrame, entregas: pd.DataFrame) -> float:
    """KPI 4 — custo logístico total dividido pelo número de entregas."""
    return custo_total(custos) / len(entregas)


def custo_por_km(custos: pd.DataFrame) -> float:
    """KPI 5 — custo logístico total dividido pelos km rodados."""
    return custo_total(custos) / custos["km"].sum()


def evolucao_mensal_custos(custos: pd.DataFrame) -> pd.DataFrame:
    """KPI 12 — custo por mês, separado por tipo, com variação sobre o mês anterior."""
    mensal = custos.groupby("mes")[["custo_variavel", "custo_fixo", "depreciacao"]].sum()
    mensal["custo_total"] = mensal.sum(axis=1)
    mensal["variacao_perc"] = mensal["custo_total"].pct_change() * 100   # pct_change = LAG do SQL
    return mensal.round(1)


# =============================================================================
# 4. KPIs de FROTA (tabela de viagens)
# =============================================================================
def produtividade_por_veiculo(viagens: pd.DataFrame, dias_uteis: int) -> pd.DataFrame:
    """KPI 8 — entregas e km por veículo por dia útil, agrupado por tipo de veículo."""
    por_tipo = viagens.groupby("tipo_veiculo").agg(
        veiculos=("id_veiculo", "nunique"),
        entregas=("entregas_na_rota", "sum"),
        km=("km_realizado", "sum"),
    )
    por_tipo["entregas_por_veiculo_dia"] = por_tipo["entregas"] / por_tipo["veiculos"] / dias_uteis
    por_tipo["km_por_veiculo_dia"] = por_tipo["km"] / por_tipo["veiculos"] / dias_uteis
    return por_tipo.round(1)


def taxa_ocupacao(viagens: pd.DataFrame) -> float:
    """KPI 9 — ocupação média dos veículos (o maior entre peso e volume ÷ capacidade)."""
    return viagens["taxa_ocupacao"].mean() * 100


# =============================================================================
# 5. KPIs POR DIMENSÃO (CD e região) — reutilizam as funções acima
# =============================================================================
def desempenho_por(entregas: pd.DataFrame, coluna: str) -> pd.DataFrame:
    """KPIs 10 e 11 — painel de serviço agrupado por uma dimensão (CD ou região)."""
    linhas = []
    for valor, grupo in entregas.groupby(coluna):
        linhas.append({
            coluna: valor,
            "entregas": len(grupo),
            "otd_perc": otd(grupo),
            "otif_perc": otif(grupo),
            "taxa_ocorrencias_perc": taxa_ocorrencias(grupo),
            "lead_time_horas": lead_time_medio_horas(grupo),
        })
    return pd.DataFrame(linhas).sort_values("otd_perc").round(1)


# =============================================================================
# 6. Execução: resumo geral
# =============================================================================
def resumo_geral(dados: dict) -> pd.DataFrame:
    """Monta a tabela com os KPIs gerais da operação."""
    e, v, c = dados["entregas"], dados["viagens"], dados["custos"]
    kpis = [
        ("01", "OTIF", otif(e), "%"),
        ("02", "OTD", otd(e), "%"),
        ("03", "Lead time médio", lead_time_medio_horas(e), "horas"),
        ("04", "Custo por entrega", custo_por_entrega(c, e), "R$"),
        ("05", "Custo por km", custo_por_km(c), "R$/km"),
        ("06", "Taxa de entregas atrasadas", taxa_atraso(e), "%"),
        ("07", "Taxa de ocorrências", taxa_ocorrencias(e), "%"),
        ("09", "Taxa de ocupação dos veículos", taxa_ocupacao(v), "%"),
        ("13", "Tempo médio de entrega (transporte)", tempo_medio_entrega_horas(e), "horas"),
        ("14", "Índice de entregas com sucesso", indice_sucesso(e), "%"),
    ]
    return pd.DataFrame(kpis, columns=["kpi", "indicador", "valor", "unidade"]).round(2)


if __name__ == "__main__":
    dados = carregar_views()
    resumo = resumo_geral(dados)

    print("\n=== KPIs GERAIS — Rotaluz Distribuição (dados fictícios) — dez/2024 a nov/2026 ===")
    print(resumo.to_string(index=False))

    print("\n=== KPI 08 — Produtividade por tipo de veículo ===")
    print(produtividade_por_veiculo(dados["viagens"], dados["dias_uteis"]).to_string())

    print("\n=== KPI 10 — Desempenho por centro de distribuição ===")
    print(desempenho_por(dados["entregas"], "nome_cd").to_string(index=False))

    print("\n=== KPI 11 — Desempenho por região ===")
    print(desempenho_por(dados["entregas"], "nome_regiao").to_string(index=False))

    print("\n=== KPI 12 — Evolução mensal dos custos (últimos 6 meses) ===")
    print(evolucao_mensal_custos(dados["custos"]).tail(6).to_string())

    saida = RAIZ_PROJETO / "reports" / "kpis_resumo.csv"
    saida.parent.mkdir(exist_ok=True)
    resumo.to_csv(saida, index=False, sep=";", encoding="utf-8-sig")
    print(f"\n✅ Resumo salvo em {saida}")
