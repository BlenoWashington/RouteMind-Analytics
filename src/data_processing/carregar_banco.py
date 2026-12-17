"""
Carrega os dados LIMPOS (data/processed) da Rotaluz Distribuição
(EMPRESA FICTÍCIA — DADOS SIMULADOS) no banco PostgreSQL "routemind",
esquema "logistica".

Pré-requisitos:
  1. Tabelas criadas com sql/01_ddl/01_criar_tabelas.sql
  2. Arquivo .env na raiz do projeto com os dados de conexão (veja .env.example)
  3. Dados limpos gerados com src/data_processing/limpar_dados.py

O script pode ser rodado várias vezes: ele esvazia as tabelas antes de carregar.
"""

# --- 1. Importação das bibliotecas -----------------------------------------
import os
import time
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv          # lê o arquivo .env
from sqlalchemy import URL, create_engine, text

RAIZ_PROJETO = Path(__file__).resolve().parents[2]
PASTA_PROCESSED = RAIZ_PROJETO / "data" / "processed"
ESQUEMA = "logistica"

# --- 2. Conexão com o banco ------------------------------------------------------
# A senha fica no arquivo .env, que NÃO vai para o GitHub (está no .gitignore).
load_dotenv(RAIZ_PROJETO / ".env")
# URL.create monta o endereço de conexão e trata senhas com caracteres especiais (@, #, %...).
url = URL.create(
    "postgresql+psycopg",
    username=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    host=os.getenv("DB_HOST", "localhost"),
    port=int(os.getenv("DB_PORT", "5432")),
    database=os.getenv("DB_NAME"),
)
if not os.getenv("DB_PASSWORD") or os.getenv("DB_PASSWORD") == "sua_senha_aqui":
    raise SystemExit("❌ Senha não configurada: abra o arquivo .env, preencha DB_PASSWORD e salve (Ctrl + S).")
engine = create_engine(url)   # o "engine" é a ponte entre o Python e o PostgreSQL

# --- 3. Ordem de carga ---------------------------------------------------------
# A ORDEM importa por causa das chaves estrangeiras: uma tabela só pode ser
# carregada depois das tabelas para as quais ela aponta (dimensões primeiro).
ORDEM = ["regioes", "centros_distribuicao", "clientes", "produtos", "veiculos", "motoristas",
         "calendario", "pedidos", "itens_pedido", "viagens", "entregas", "ocorrencias",
         "custos_viagem", "custos_fixos_veiculo"]

# Colunas que precisam virar data/hora ou hora antes de ir para o banco.
COLUNAS_DATA_HORA = {
    "clientes": ["data_cadastro"], "veiculos": ["data_aquisicao"], "motoristas": ["data_admissao"],
    "calendario": ["data"], "pedidos": ["data_pedido", "data_prometida"],
    "viagens": ["data_viagem", "saida_prevista", "saida_realizada", "retorno_realizado"],
    "entregas": ["data_hora_prevista", "data_hora_chegada"], "ocorrencias": ["data_hora"],
    "custos_fixos_veiculo": ["mes_referencia"],
}
COLUNAS_HORA = {"clientes": ["janela_inicio", "janela_fim"]}


def preparar(nome: str) -> pd.DataFrame:
    df = pd.read_csv(PASTA_PROCESSED / f"{nome}.csv", sep=";", encoding="utf-8-sig")
    for coluna in COLUNAS_DATA_HORA.get(nome, []):
        df[coluna] = pd.to_datetime(df[coluna])
    for coluna in COLUNAS_HORA.get(nome, []):
        df[coluna] = pd.to_datetime(df[coluna], format="%H:%M").dt.time
    return df


# --- 4. Esvaziar as tabelas e carregar ----------------------------------------------
inicio = time.time()
with engine.begin() as conexao:   # begin(): tudo ou nada (se der erro, nada é gravado)
    tabelas = ", ".join(f"{ESQUEMA}.{t}" for t in ORDEM + ["previsoes_atraso"])
    conexao.execute(text(f"TRUNCATE {tabelas} CASCADE"))   # TRUNCATE = esvaziar a tabela

    for nome in ORDEM:
        df = preparar(nome)
        df.to_sql(nome, conexao, schema=ESQUEMA, if_exists="append",
                  index=False, method="multi", chunksize=2000)
        print(f"  {nome:<22} {len(df):>8,} linhas carregadas".replace(",", "."))

print(f"\n✅ Carga concluída em {time.time() - inicio:.0f} segundos.")

# --- 5. Conferência: o banco tem o mesmo número de linhas que os arquivos? --------
with engine.connect() as conexao:
    for nome in ORDEM:
        no_banco = conexao.execute(text(f"SELECT COUNT(*) FROM {ESQUEMA}.{nome}")).scalar()
        no_arquivo = len(pd.read_csv(PASTA_PROCESSED / f"{nome}.csv", sep=";", usecols=[0]))
        assert no_banco == no_arquivo, f"{nome}: banco {no_banco} x arquivo {no_arquivo}"
print("✅ Conferência: todas as tabelas do banco batem com os arquivos.")
