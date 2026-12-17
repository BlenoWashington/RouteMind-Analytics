"""
Insere PROBLEMAS DE QUALIDADE propositais nos dados brutos (data/raw)
da Rotaluz Distribuição (EMPRESA FICTÍCIA — DADOS SIMULADOS).

Por quê? Dados reais de empresas sempre chegam com erros: cadastros
duplicados, textos digitados de formas diferentes, campos vazios e valores
absurdos por erro de digitação. Na Etapa 5 você vai DETECTAR e TRATAR esses
problemas, como faria num trabalho de verdade.

⚠️ Este script deve ser o ÚLTIMO a rodar, porque ele altera os arquivos
gerados pelos scripts anteriores. Use executar_tudo.py para rodar na ordem.

Dica: tente encontrar os problemas na Etapa 5 ANTES de ler este código.
Ele funciona como o "gabarito".
"""

from pathlib import Path

import numpy as np
import pandas as pd

SEMENTE = 42
rng = np.random.default_rng(SEMENTE)

RAIZ_PROJETO = Path(__file__).resolve().parents[2]
PASTA_RAW = RAIZ_PROJETO / "data" / "raw"


def ler_csv(nome: str) -> pd.DataFrame:
    return pd.read_csv(PASTA_RAW / nome, sep=";", encoding="utf-8-sig", dtype=str)


def salvar_csv(df: pd.DataFrame, nome: str) -> None:
    df.to_csv(PASTA_RAW / nome, index=False, sep=";", encoding="utf-8-sig")


def sortear_linhas(df: pd.DataFrame, proporcao: float) -> pd.Index:
    """Sorteia uma proporção das linhas da tabela."""
    qtd = max(1, int(len(df) * proporcao))
    return pd.Index(rng.choice(df.index, size=qtd, replace=False))


resumo = []

# --- 1. CLIENTES: texto sem padrão, campo vazio e cadastro duplicado ------------
clientes = ler_csv("clientes.csv")

idx = sortear_linhas(clientes, 0.04)                       # cidade sem padrão
variacoes = [str.upper, str.lower, lambda t: f"  {t} ", lambda t: t.replace("ã", "a").replace("é", "e")]
clientes.loc[idx, "cidade"] = [variacoes[i % 4](c) for i, c in enumerate(clientes.loc[idx, "cidade"])]
resumo.append(("clientes", "cidade escrita de formas diferentes", len(idx)))

idx = sortear_linhas(clientes, 0.01)                       # segmento vazio
clientes.loc[idx, "segmento"] = np.nan
resumo.append(("clientes", "segmento vazio", len(idx)))

duplicados = clientes.loc[sortear_linhas(clientes, 0.01)]  # cadastro duplicado
clientes = pd.concat([clientes, duplicados]).sort_values("id_cliente", key=lambda s: s.astype(int))
resumo.append(("clientes", "linhas duplicadas", len(duplicados)))
salvar_csv(clientes, "clientes.csv")

# --- 2. VIAGENS: km vazio e km com erro de digitação ------------------------------
viagens = ler_csv("viagens.csv")

idx = sortear_linhas(viagens, 0.01)
viagens.loc[idx, "km_realizado"] = np.nan
resumo.append(("viagens", "km_realizado vazio", len(idx)))

idx = sortear_linhas(viagens, 0.003)                       # digitou um zero a mais
viagens.loc[idx, "km_realizado"] = (viagens.loc[idx, "km_realizado"].astype(float) * 10).round(1).astype(str)
resumo.append(("viagens", "km_realizado 10x maior (digitação)", len(idx)))
salvar_csv(viagens, "viagens.csv")

# --- 3. ENTREGAS: registro enviado duas vezes pelo sistema ------------------------
entregas = ler_csv("entregas.csv")
duplicados = entregas.loc[sortear_linhas(entregas, 0.005)]
entregas = pd.concat([entregas, duplicados]).sort_values("id_entrega", key=lambda s: s.astype(int))
resumo.append(("entregas", "linhas duplicadas", len(duplicados)))
salvar_csv(entregas, "entregas.csv")

# --- 4. CUSTOS DA VIAGEM: valor vazio, "R$" no texto e erro de digitação ----------
custos = ler_csv("custos_viagem.csv")

idx = sortear_linhas(custos, 0.005)
custos.loc[idx, "valor"] = np.nan
resumo.append(("custos_viagem", "valor vazio", len(idx)))

idx = sortear_linhas(custos.dropna(subset=["valor"]), 0.01)  # formato brasileiro com R$
custos.loc[idx, "valor"] = ["R$ " + v.replace(".", ",") for v in custos.loc[idx, "valor"]]
resumo.append(("custos_viagem", "valor como texto 'R$ 1234,56'", len(idx)))

numericos = custos[~custos["valor"].fillna("R$").str.startswith("R$")]
idx = sortear_linhas(numericos, 0.002)                        # valor 100x maior
custos.loc[idx, "valor"] = (custos.loc[idx, "valor"].astype(float) * 100).round(2).astype(str)
resumo.append(("custos_viagem", "valor 100x maior (vírgula esquecida)", len(idx)))
salvar_csv(custos, "custos_viagem.csv")

# --- Resumo -------------------------------------------------------------------------
# Mostra só QUANTAS linhas foram afetadas por tabela, sem dizer quais problemas:
# descobrir isso é o desafio da Etapa 5.
print("Problemas de qualidade inseridos (o desafio da Etapa 5 é encontrá-los):")
por_tabela = pd.DataFrame(resumo, columns=["tabela", "problema", "linhas"]).groupby("tabela")["linhas"].sum()
for tabela, qtd in por_tabela.items():
    print(f"  {tabela:<15} {qtd:>4} linhas afetadas")
