"""
Limpa os dados brutos (data/raw) da Rotaluz Distribuição
(EMPRESA FICTÍCIA — DADOS SIMULADOS) e salva a versão tratada em data/processed.

Cada tratamento segue uma decisão de negócio registrada no diário de
investigação (notebooks/01_investigacao_qualidade.ipynb):

  1. clientes  — remover duplicados, padronizar cidades, segmento vazio → "Não informado"
  2. entregas  — remover duplicados (o vazio em data_hora_chegada é ESPERADO: não entregue)
  3. viagens   — corrigir km 10x maior; estimar km vazio e SINALIZAR (km_estimado)
  4. custos    — converter "R$ 1.234,56"; corrigir valor 100x maior; estimar vazio e SINALIZAR

Regra de ouro: nunca apagar uma informação que existiu de verdade na operação.
Quando um valor precisa ser estimado, ele fica MARCADO para quem for analisar.
"""

# --- 1. Importação das bibliotecas -----------------------------------------
import unicodedata
from pathlib import Path

import pandas as pd

RAIZ_PROJETO = Path(__file__).resolve().parents[2]
PASTA_RAW = RAIZ_PROJETO / "data" / "raw"
PASTA_PROCESSED = RAIZ_PROJETO / "data" / "processed"
PASTA_PROCESSED.mkdir(parents=True, exist_ok=True)

TABELAS = ["regioes", "centros_distribuicao", "clientes", "produtos", "veiculos", "motoristas",
           "calendario", "pedidos", "itens_pedido", "viagens", "entregas", "ocorrencias",
           "custos_viagem", "custos_fixos_veiculo"]

# Limites usados para reconhecer erros de digitação.
LIMITE_KM_VS_PREVISTO = 3        # km realizado acima de 3x o previsto = zero a mais
LIMITE_CUSTO_VS_MEDIANA = 20     # custo acima de 20x o típico = vírgula esquecida


def ler(nome: str) -> pd.DataFrame:
    return pd.read_csv(PASTA_RAW / f"{nome}.csv", sep=";", encoding="utf-8-sig")


def salvar(df: pd.DataFrame, nome: str) -> None:
    df.to_csv(PASTA_PROCESSED / f"{nome}.csv", index=False, sep=";", encoding="utf-8-sig")


def registrar(tabela: str, acao: str, qtd: int) -> None:
    """Guarda cada tratamento num relatório (rastreabilidade)."""
    relatorio.append({"tabela": tabela, "tratamento": acao, "linhas": int(qtd)})
    print(f"  {tabela:<15} {acao:<58} {qtd:>5}")


def chave_texto(texto: str) -> str:
    """Versão 'neutra' de um texto: sem acento, sem espaços nas pontas, minúsculo.
    Ex.: '  SÃO PAULO ' e 'Sao Paulo' viram a mesma chave 'sao paulo'."""
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return sem_acento.strip().lower()


relatorio = []
dados = {nome: ler(nome) for nome in TABELAS}
print("Tratamentos aplicados:")

# --- 2. CLIENTES ---------------------------------------------------------------
clientes = dados["clientes"]

antes = len(clientes)
clientes = clientes.drop_duplicates()
registrar("clientes", "linhas duplicadas removidas", antes - len(clientes))

# Padronização de cidades: para cada "chave neutra", vence a grafia MAIS FREQUENTE.
# Como a maioria dos cadastros está correta, a forma mais comum é a oficial.
chaves = clientes["cidade"].map(chave_texto)
grafia_oficial = (clientes.groupby(chaves)["cidade"]
                  .agg(lambda grafias: grafias.value_counts().idxmax()))
cidade_corrigida = chaves.map(grafia_oficial)
registrar("clientes", "cidades padronizadas", (cidade_corrigida != clientes["cidade"]).sum())
clientes["cidade"] = cidade_corrigida

vazios = clientes["segmento"].isna().sum()
clientes["segmento"] = clientes["segmento"].fillna("Não informado")
registrar("clientes", "segmento vazio → 'Não informado'", vazios)

assert clientes["id_cliente"].is_unique
dados["clientes"] = clientes

# --- 3. ENTREGAS ---------------------------------------------------------------
entregas = dados["entregas"]
antes = len(entregas)
entregas = entregas.drop_duplicates()
registrar("entregas", "linhas duplicadas removidas", antes - len(entregas))

# Conferência: chegada vazia deve acontecer SOMENTE em entregas "Não entregue".
chegada_vazia = entregas["data_hora_chegada"].isna()
assert (chegada_vazia == (entregas["status_entrega"] == "Não entregue")).all()
registrar("entregas", "chegada vazia mantida (status 'Não entregue')", chegada_vazia.sum())

assert entregas["id_entrega"].is_unique
dados["entregas"] = entregas

# --- 4. VIAGENS ----------------------------------------------------------------
viagens = dados["viagens"]

razao = viagens["km_realizado"] / viagens["km_previsto"]
erro_digitacao = razao > LIMITE_KM_VS_PREVISTO
viagens.loc[erro_digitacao, "km_realizado"] = (viagens.loc[erro_digitacao, "km_realizado"] / 10).round(1)
registrar("viagens", "km_realizado 10x maior corrigido (÷10)", erro_digitacao.sum())

# km vazio: estima com o km previsto × a razão típica (mediana) entre realizado e previsto.
razao_tipica = (viagens["km_realizado"] / viagens["km_previsto"]).median()
viagens["km_estimado"] = viagens["km_realizado"].isna()
viagens.loc[viagens["km_estimado"], "km_realizado"] = \
    (viagens.loc[viagens["km_estimado"], "km_previsto"] * razao_tipica).round(1)
registrar("viagens", f"km vazio estimado (previsto × {razao_tipica:.3f}) e sinalizado",
          viagens["km_estimado"].sum())
dados["viagens"] = viagens

# --- 5. CUSTOS DA VIAGEM -------------------------------------------------------
custos = dados["custos_viagem"]

# 5.1 Texto no formato brasileiro "R$ 1234,56" → número 1234.56
texto = custos["valor"].astype("string")
eh_reais = texto.str.startswith("R$", na=False)
convertido = (texto.str.replace("R$", "", regex=False)
                   .str.replace(".", "", regex=False)       # separador de milhar brasileiro
                   .str.replace(",", ".", regex=False)
                   .str.strip())
custos["valor"] = pd.to_numeric(custos["valor"].where(~eh_reais, convertido))
registrar("custos_viagem", "valor em texto 'R$' convertido para número", eh_reais.sum())

# 5.2 Valor 100x maior. Para custos que variam com a distância, comparamos o custo
#     POR KM com a mediana do mesmo tipo de custo e de veículo. A diária não depende
#     do km, então é comparada direto com a diária mediana.
custos = (custos
          .merge(viagens[["id_viagem", "km_realizado", "id_veiculo"]], on="id_viagem")
          .merge(dados["veiculos"][["id_veiculo", "tipo_veiculo"]], on="id_veiculo"))
grupo = [custos["tipo_custo"], custos["tipo_veiculo"]]
eh_diaria = custos["tipo_custo"] == "Diária"
custo_por_km = custos["valor"] / custos["km_realizado"]
mediana_km = custo_por_km.groupby(grupo).transform("median")
mediana_valor = custos["valor"].groupby(grupo).transform("median")
erro_virgula = (~eh_diaria & (custo_por_km > LIMITE_CUSTO_VS_MEDIANA * mediana_km)) | \
               (eh_diaria & (custos["valor"] > LIMITE_CUSTO_VS_MEDIANA * mediana_valor))
custos.loc[erro_virgula, "valor"] = (custos.loc[erro_virgula, "valor"] / 100).round(2)
registrar("custos_viagem", "valor 100x maior corrigido (÷100)", erro_virgula.sum())

# 5.3 Valor vazio: estimado pelo valor típico (mediana) do mesmo tipo de custo e de
#     veículo — por km para custos de distância, valor direto para a diária.
custos["valor_estimado"] = custos["valor"].isna()
custo_km_tipico = (custos["valor"] / custos["km_realizado"]).groupby(grupo).transform("median")
valor_tipico = custos["valor"].groupby(grupo).transform("median")
estimativa = (custos["km_realizado"] * custo_km_tipico).where(~eh_diaria, valor_tipico)
custos.loc[custos["valor_estimado"], "valor"] = estimativa[custos["valor_estimado"]].round(2)
registrar("custos_viagem", "valor vazio estimado (valor típico) e sinalizado",
          custos["valor_estimado"].sum())

dados["custos_viagem"] = (custos.drop(columns=["km_realizado", "id_veiculo", "tipo_veiculo"])
                          .sort_values("id_custo"))

# --- 6. Conferência final e gravação -------------------------------------------
for nome, df in dados.items():
    assert df[df.columns[0]].is_unique, f"Chave primária repetida em {nome}"
    salvar(df, nome)

pd.DataFrame(relatorio).to_csv(PASTA_PROCESSED / "relatorio_limpeza.csv",
                               index=False, sep=";", encoding="utf-8-sig")
print(f"\n✅ {len(dados)} tabelas limpas salvas em {PASTA_PROCESSED}")
print("   Relatório dos tratamentos: data/processed/relatorio_limpeza.csv")
