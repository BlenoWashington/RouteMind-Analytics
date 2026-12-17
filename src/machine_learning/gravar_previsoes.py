"""
Grava as previsões do modelo na tabela logistica.previsoes_atraso
(Rotaluz Distribuição — EMPRESA FICTÍCIA, DADOS SIMULADOS).

Simula a central de controle: para cada entrega do período de TESTE
(abr–nov/2026, que o modelo não viu no treino), a previsão é feita 2 horas
antes da saída prevista do veículo. O status real é gravado junto, para o
Power BI comparar "previsto × realizado".

Rodar: python -m src.machine_learning.gravar_previsoes
"""

import pandas as pd
from sqlalchemy import text

from src.config.conexao import criar_engine
from src.machine_learning.preparar_dados import (DATA_CORTE_TESTE, VARIAVEIS_CATEGORICAS,
                                                 VARIAVEIS_NUMERICAS, montar_base)
from src.machine_learning.sistema_risco import LIMIAR_ALTO, LIMIAR_MEDIO, carregar_modelo

ANTECEDENCIA_HORAS = 2

artefato = carregar_modelo()
base = montar_base()
teste = base[base["data_viagem"] >= DATA_CORTE_TESTE].copy()

probabilidade = artefato["modelo"].predict_proba(teste[VARIAVEIS_NUMERICAS + VARIAVEIS_CATEGORICAS])[:, 1]
teste["probabilidade_atraso"] = probabilidade.round(4)
teste["classe_risco"] = pd.cut(probabilidade, [-0.01, LIMIAR_MEDIO, LIMIAR_ALTO, 1.01],
                               right=False, labels=["Baixo", "Médio", "Alto"]).astype(str)
teste["data_previsao"] = (teste["data_viagem"]
                          + pd.to_timedelta(teste["hora_saida_prevista"], unit="h")
                          - pd.Timedelta(hours=ANTECEDENCIA_HORAS))
teste["status_real"] = teste["atrasou"].map({1: "Atrasou", 0: "No prazo"})
teste["modelo"] = artefato["nome"]

engine = criar_engine()
with engine.begin() as conexao:
    conexao.execute(text("TRUNCATE logistica.previsoes_atraso RESTART IDENTITY"))
    teste[["id_entrega", "data_previsao", "probabilidade_atraso", "classe_risco",
           "modelo", "status_real"]].to_sql("previsoes_atraso", conexao, schema="logistica",
                                            if_exists="append", index=False, method="multi",
                                            chunksize=2000)

resumo = teste.groupby("classe_risco")["atrasou"].agg(entregas="size", taxa_real_de_atraso="mean")
print(f"✅ {len(teste):,} previsões gravadas em logistica.previsoes_atraso".replace(",", "."))
print(resumo.reindex(["Baixo", "Médio", "Alto"]).round(3).to_string())
