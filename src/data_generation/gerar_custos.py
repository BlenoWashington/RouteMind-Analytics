"""
Gera os CUSTOS da operação da Rotaluz Distribuição
(EMPRESA FICTÍCIA — DADOS SIMULADOS):

  - custos_viagem:        custos VARIÁVEIS de cada viagem
                          (combustível, pedágio, manutenção, pneus, diária)
  - custos_fixos_veiculo: custos FIXOS mensais de cada veículo
                          (seguro, IPVA/licenciamento, rastreamento)

A DEPRECIAÇÃO não é gerada aqui: ela é calculada a partir da tabela veiculos.
Todos os preços e taxas abaixo são PREMISSAS SIMULADAS para fins de estudo.

Depende de: veiculos.csv e viagens.csv (em data/raw).
"""

# --- 1. Importação das bibliotecas -----------------------------------------
from pathlib import Path

import numpy as np
import pandas as pd

# --- 2. Configurações e premissas --------------------------------------------
SEMENTE = 42
rng = np.random.default_rng(SEMENTE)

RAIZ_PROJETO = Path(__file__).resolve().parents[2]
PASTA_RAW = RAIZ_PROJETO / "data" / "raw"

# Diesel: começa em R$ 6,10/litro e sobe em média 0,4% ao mês (premissa simulada).
DIESEL_INICIAL = 6.10
REAJUSTE_DIESEL_MES = 0.004

# Taxas por km, por tipo de veículo (premissas simuladas).
# Pedágio cresce com o número de eixos; manutenção e pneus, com o porte.
TAXAS_POR_KM = {
    #           pedágio  manutenção  pneus
    "VUC":     (0.08,    0.18,       0.06),
    "3/4":     (0.08,    0.20,       0.07),
    "Toco":    (0.16,    0.26,       0.10),
    "Truck":   (0.24,    0.32,       0.14),
    "Carreta": (0.40,    0.45,       0.22),
}
KM_URBANO_SEM_PEDAGIO = 40        # os primeiros km de cada sentido são urbanos
VALOR_DIARIA = 90.00              # alimentação/pernoite do motorista por dia fora
IDADE_MANUTENCAO_CARA = 7         # veículos com mais de 7 anos custam mais para manter
ACRESCIMO_VEICULO_VELHO = 0.30

# Custos fixos (premissas simuladas).
TAXA_SEGURO_ANUAL = 0.035         # 3,5% do valor do veículo por ano
TAXA_IPVA_ANUAL = 0.015           # 1,5% do valor, pago em janeiro
RASTREAMENTO_MENSAL = 150.00


def ler_csv(nome: str) -> pd.DataFrame:
    return pd.read_csv(PASTA_RAW / nome, sep=";", encoding="utf-8-sig")


def salvar_csv(df: pd.DataFrame, nome_arquivo: str) -> None:
    df.to_csv(PASTA_RAW / nome_arquivo, index=False, sep=";", encoding="utf-8-sig")
    print(f"{nome_arquivo}: {len(df):,} linhas salvas".replace(",", "."))


# --- 3. Carregar dados -----------------------------------------------------------
df_veiculos = ler_csv("veiculos.csv")
df_viagens = ler_csv("viagens.csv")

df_veiculos["data_aquisicao"] = pd.to_datetime(df_veiculos["data_aquisicao"])
for coluna in ["data_viagem", "saida_realizada", "retorno_realizado"]:
    df_viagens[coluna] = pd.to_datetime(df_viagens[coluna])

v = df_viagens.merge(
    df_veiculos[["id_veiculo", "tipo_veiculo", "consumo_km_l", "data_aquisicao"]], on="id_veiculo")

# --- 4. CUSTOS VARIÁVEIS POR VIAGEM ------------------------------------------------
# Meses desde o início, para aplicar o reajuste do diesel.
inicio = v["data_viagem"].min()
meses = (v["data_viagem"].dt.year - inicio.year) * 12 + (v["data_viagem"].dt.month - inicio.month)
preco_diesel = DIESEL_INICIAL * (1 + REAJUSTE_DIESEL_MES) ** meses * rng.uniform(0.98, 1.02, len(v))

taxas = v["tipo_veiculo"].map(TAXAS_POR_KM)
taxa_pedagio = taxas.str[0]
taxa_manutencao = taxas.str[1]
taxa_pneus = taxas.str[2]

idade_anos = (v["data_viagem"] - v["data_aquisicao"]).dt.days / 365
fator_idade = np.where(idade_anos > IDADE_MANUTENCAO_CARA, 1 + ACRESCIMO_VEICULO_VELHO, 1.0)

km_rodovia = (v["km_realizado"] - 2 * KM_URBANO_SEM_PEDAGIO).clip(lower=0)
dias_fora = (v["retorno_realizado"].dt.normalize() - v["saida_realizada"].dt.normalize()).dt.days

# Cada coluna abaixo é calculada para TODAS as viagens de uma vez (vetorização).
custos = pd.DataFrame({
    "id_viagem": v["id_viagem"],
    "Combustível": v["km_realizado"] / v["consumo_km_l"] * preco_diesel,
    "Pedágio": km_rodovia * taxa_pedagio * rng.uniform(0.85, 1.15, len(v)),
    "Manutenção": v["km_realizado"] * taxa_manutencao * fator_idade * rng.uniform(0.8, 1.2, len(v)),
    "Pneus": v["km_realizado"] * taxa_pneus,
    "Diária": dias_fora * VALOR_DIARIA,
})

# "Derrete" a tabela: de uma coluna por tipo de custo para uma LINHA por lançamento.
df_custos_viagem = (custos
                    .melt(id_vars="id_viagem", var_name="tipo_custo", value_name="valor")
                    .query("valor > 0")
                    .sort_values(["id_viagem", "tipo_custo"])
                    .reset_index(drop=True))
df_custos_viagem["valor"] = df_custos_viagem["valor"].round(2)
df_custos_viagem.insert(0, "id_custo", range(1, len(df_custos_viagem) + 1))

# --- 5. CUSTOS FIXOS MENSAIS POR VEÍCULO -------------------------------------------
meses_periodo = pd.period_range(df_viagens["data_viagem"].min(), df_viagens["data_viagem"].max(), freq="M")

fixos = []
for _, veiculo in df_veiculos.iterrows():
    for mes in meses_periodo:
        if mes.to_timestamp() < veiculo["data_aquisicao"].to_period("M").to_timestamp():
            continue   # veículo ainda não existia
        primeiro_dia = mes.to_timestamp().date()
        fixos.append((veiculo["id_veiculo"], primeiro_dia, "Seguro",
                      veiculo["valor_aquisicao"] * TAXA_SEGURO_ANUAL / 12))
        fixos.append((veiculo["id_veiculo"], primeiro_dia, "Rastreamento", RASTREAMENTO_MENSAL))
        if mes.month == 1:
            fixos.append((veiculo["id_veiculo"], primeiro_dia, "IPVA/licenciamento",
                          veiculo["valor_aquisicao"] * TAXA_IPVA_ANUAL))

df_custos_fixos = pd.DataFrame(fixos, columns=["id_veiculo", "mes_referencia", "tipo_custo", "valor"])
df_custos_fixos["valor"] = df_custos_fixos["valor"].round(2)
df_custos_fixos.insert(0, "id_custo_fixo", range(1, len(df_custos_fixos) + 1))

# --- 6. Validações ------------------------------------------------------------------
assert df_custos_viagem["id_viagem"].isin(df_viagens["id_viagem"]).all(), "Custo sem viagem!"
assert df_custos_fixos["id_veiculo"].isin(df_veiculos["id_veiculo"]).all(), "Custo fixo sem veículo!"
assert (df_custos_viagem["valor"] > 0).all(), "Custo zerado ou negativo!"
print("Validações: OK\n")

# --- 7. Salvar e resumir --------------------------------------------------------------
salvar_csv(df_custos_viagem, "custos_viagem.csv")
salvar_csv(df_custos_fixos, "custos_fixos_veiculo.csv")

total_variavel = df_custos_viagem["valor"].sum()
total_fixo = df_custos_fixos["valor"].sum()
km_total = df_viagens["km_realizado"].sum()
print("\nPrévia dos custos (cálculo oficial nas Etapas 4 e 6):")
print(f"  Custos variáveis: R$ {total_variavel:,.0f}".replace(",", "."))
print(f"  Custos fixos (sem depreciação): R$ {total_fixo:,.0f}".replace(",", "."))
print(f"  Custo variável por km: R$ {total_variavel / km_total:.2f}".replace(".", ","))
print("\nCustos variáveis por tipo:")
print((df_custos_viagem.groupby("tipo_custo")["valor"].sum() / total_variavel)
      .sort_values(ascending=False).map("{:.0%}".format).to_string())
