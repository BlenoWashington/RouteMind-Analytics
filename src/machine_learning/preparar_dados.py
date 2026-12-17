"""
Prepara a BASE DE MODELAGEM para prever atrasos nas entregas da Rotaluz
Distribuição (EMPRESA FICTÍCIA — DADOS SIMULADOS).

Regra de ouro (evitar VAZAMENTO DE DADOS — data leakage):
    o modelo só pode usar informações que já existem ANTES de a entrega sair
    do CD. Tudo o que só se sabe depois (horário real de saída, chegada,
    ocorrências, km realizado, custos) fica DE FORA.

Uso:
    from src.machine_learning.preparar_dados import montar_base, dividir_treino_teste
    base = montar_base()
    X_treino, X_teste, y_treino, y_teste = dividir_treino_teste(base)

Ou, no terminal: python -m src.machine_learning.preparar_dados
(salva data/processed/base_modelagem.csv)
"""

from pathlib import Path

import numpy as np
import pandas as pd

from src.config.conexao import criar_engine

RAIZ_PROJETO = Path(__file__).resolve().parents[2]
FIM_PERIODO = "2026-12-01"
DATA_CORTE_TESTE = "2026-04-01"      # treino: até mar/2026 | teste: abr a nov/2026
JANELA_HISTORICO_DIAS = 90           # histórico de atraso da região: últimos 90 dias
DEFASAGEM_RESULTADO_DIAS = 3         # resultado de uma entrega só é "conhecido" 3 dias após o prazo

# Variáveis disponíveis ANTES da saída, agrupadas por tipo.
VARIAVEIS_NUMERICAS = [
    "distancia_cd_km",          # distância entre CD e cliente
    "sequencia_parada",         # posição planejada da parada na rota
    "entregas_na_rota",         # quantidade de entregas planejadas na rota
    "peso_kg", "volume_m3",     # tamanho da carga do pedido
    "taxa_ocupacao_planejada",  # carga planejada ÷ capacidade do veículo
    "tempo_estimado_min",       # tempo de rota estimado no planejamento
    "hora_saida_prevista",      # horário planejado de saída (ex.: 5.5 = 5h30)
    "folga_dias_uteis",         # dias úteis entre a saída e o prazo prometido
    "hora_fim_janela",          # horário em que o cliente para de receber
    "idade_veiculo_anos",
    "historico_atraso_regiao",  # % de atraso da região nos 90 dias anteriores
]
VARIAVEIS_CATEGORICAS = [
    "nome_regiao", "nome_cd", "tipo_veiculo", "segmento", "dia_semana", "mes",
]
ALVO = "atrasou"   # 1 = entrega atrasada ou com falha | 0 = no prazo


def montar_base() -> pd.DataFrame:
    """Lê o banco e monta uma linha por entrega com as variáveis de PLANEJAMENTO."""
    engine = criar_engine()
    consulta = f"""
        SELECT
            e.id_entrega, e.data_viagem, e.data_prometida,
            e.distancia_cd_km, e.sequencia_parada, e.peso_kg, e.volume_m3,
            e.nome_regiao, e.nome_cd, e.segmento,
            v.tipo_veiculo, v.entregas_na_rota, v.taxa_ocupacao AS taxa_ocupacao_planejada,
            vi.tempo_estimado_min, vi.saida_prevista,
            c.janela_fim, ve.data_aquisicao,
            1 - e.flag_otd AS atrasou
        FROM logistica.vw_entregas AS e
        JOIN logistica.vw_viagens  AS v  ON v.id_viagem   = e.id_viagem
        JOIN logistica.viagens     AS vi ON vi.id_viagem  = e.id_viagem
        JOIN logistica.clientes    AS c  ON c.id_cliente  = e.id_cliente
        JOIN logistica.veiculos    AS ve ON ve.id_veiculo = v.id_veiculo
        WHERE e.data_prometida < '{FIM_PERIODO}'
    """
    df = pd.read_sql(consulta, engine)
    feriados = pd.read_sql("SELECT data FROM logistica.calendario WHERE feriado", engine)["data"]

    df["data_viagem"] = pd.to_datetime(df["data_viagem"])
    df["data_prometida"] = pd.to_datetime(df["data_prometida"])
    saida = pd.to_datetime(df["saida_prevista"])

    # --- Variáveis de calendário e horário (conhecidas no planejamento) ---
    df["dia_semana"] = df["data_viagem"].dt.dayofweek.map(
        dict(enumerate(["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"])))
    df["mes"] = df["data_viagem"].dt.month.astype(str)
    df["hora_saida_prevista"] = saida.dt.hour + saida.dt.minute / 60
    df["hora_fim_janela"] = pd.to_datetime(df["janela_fim"].astype(str), format="%H:%M:%S").dt.hour
    df["idade_veiculo_anos"] = (df["data_viagem"] - pd.to_datetime(df["data_aquisicao"])).dt.days / 365

    # Folga: quantos dias úteis existem entre a saída e o prazo prometido.
    # Negativa = o pedido já saiu do CD com o prazo vencido (esperou veículo).
    # np.busday_count conta dias úteis (seg–sex), descontando os feriados.
    df["folga_dias_uteis"] = np.busday_count(
        df["data_viagem"].values.astype("datetime64[D]"),
        df["data_prometida"].values.astype("datetime64[D]"),
        holidays=pd.to_datetime(feriados).values.astype("datetime64[D]"))

    df["historico_atraso_regiao"] = historico_atraso_regiao(df)

    colunas = ["id_entrega", "data_viagem"] + VARIAVEIS_NUMERICAS + VARIAVEIS_CATEGORICAS + [ALVO]
    return df[colunas].sort_values("data_viagem").reset_index(drop=True)


def historico_atraso_regiao(df: pd.DataFrame) -> pd.Series:
    """% de atraso da região nos 90 dias ANTERIORES, usando só resultados já conhecidos.

    Para evitar vazamento: uma entrega só entra no histórico depois que o seu
    resultado já poderia ser conhecido (data prometida + 3 dias).
    """
    resultado = df[["nome_regiao", "data_prometida", ALVO]].copy()
    resultado["conhecido_em"] = resultado["data_prometida"] + pd.Timedelta(days=DEFASAGEM_RESULTADO_DIAS)

    historico = []
    for regiao, grupo in resultado.groupby("nome_regiao"):
        diario = (grupo.groupby("conhecido_em")[ALVO].agg(["sum", "count"])
                  .asfreq("D", fill_value=0))
        janela = diario.rolling(f"{JANELA_HISTORICO_DIAS}D").sum()
        taxa = (janela["sum"] / janela["count"]).rename("historico").reset_index()
        taxa["nome_regiao"] = regiao
        historico.append(taxa)
    historico = pd.concat(historico).rename(columns={"conhecido_em": "data"}).dropna()

    # merge_asof: para cada entrega, pega o último histórico disponível ANTES da data da viagem.
    consulta = df[["nome_regiao", "data_viagem"]].reset_index().sort_values("data_viagem")
    # As duas datas precisam ter o mesmo "tipo" de precisão para o merge_asof.
    consulta["data_viagem"] = consulta["data_viagem"].astype("datetime64[ns]")
    historico["data"] = historico["data"].astype("datetime64[ns]")
    juntado = pd.merge_asof(consulta, historico.sort_values("data"),
                            left_on="data_viagem", right_on="data", by="nome_regiao",
                            allow_exact_matches=False, direction="backward")
    serie = juntado.set_index("index")["historico"].reindex(df.index)
    # No começo do período ainda não há histórico: usa a média geral como valor neutro.
    return serie.fillna(serie.mean())


def dividir_treino_teste(base: pd.DataFrame):
    """Divisão TEMPORAL: o modelo aprende com o passado e é testado no 'futuro'."""
    treino = base[base["data_viagem"] < DATA_CORTE_TESTE]
    teste = base[base["data_viagem"] >= DATA_CORTE_TESTE]
    variaveis = VARIAVEIS_NUMERICAS + VARIAVEIS_CATEGORICAS
    return treino[variaveis], teste[variaveis], treino[ALVO], teste[ALVO]


if __name__ == "__main__":
    base = montar_base()
    saida = RAIZ_PROJETO / "data" / "processed" / "base_modelagem.csv"
    base.to_csv(saida, index=False, sep=";", encoding="utf-8-sig")
    X_treino, X_teste, y_treino, y_teste = dividir_treino_teste(base)
    print(f"Base de modelagem: {len(base):,} entregas × {len(VARIAVEIS_NUMERICAS) + len(VARIAVEIS_CATEGORICAS)} variáveis"
          .replace(",", "."))
    print(f"Treino (até mar/2026): {len(X_treino):,} | taxa de atraso {y_treino.mean():.1%}".replace(",", "."))
    print(f"Teste  (abr–nov/2026): {len(X_teste):,} | taxa de atraso {y_teste.mean():.1%}".replace(",", "."))
    print(f"✅ Salva em {saida}")
