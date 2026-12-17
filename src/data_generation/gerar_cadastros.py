"""
Gera os cadastros básicos da Rotaluz Distribuição (EMPRESA FICTÍCIA):
regiões de entrega e centros de distribuição.
Saída: arquivos CSV na pasta data/raw.
"""

# --- 1. Importação das bibliotecas ---------------------------------------
from pathlib import Path   # trabalha com caminhos de pastas e arquivos
import pandas as pd        # trabalha com tabelas (DataFrames)

# --- 2. Onde salvar os arquivos -------------------------------------------
# __file__ é este arquivo. Subindo 2 níveis (data_generation → src → raiz),
# chegamos na pasta principal do projeto.
RAIZ_PROJETO = Path(__file__).resolve().parents[2]
PASTA_SAIDA = RAIZ_PROJETO / "data" / "raw"
PASTA_SAIDA.mkdir(parents=True, exist_ok=True)  # cria a pasta se não existir

# --- 3. Tabela de regiões --------------------------------------------------
# Cada { } é um DICIONÁRIO: uma linha da tabela, no formato "coluna": valor.
# A lista [ ] junta todas as linhas.
regioes = [
    {"id_regiao": 1, "nome_regiao": "Grande São Paulo", "uf": "SP", "tipo_area": "Metropolitana"},
    {"id_regiao": 2, "nome_regiao": "Interior de SP",   "uf": "SP", "tipo_area": "Interior"},
    {"id_regiao": 3, "nome_regiao": "Minas Gerais",     "uf": "MG", "tipo_area": "Interior"},
    {"id_regiao": 4, "nome_regiao": "Rio de Janeiro",   "uf": "RJ", "tipo_area": "Metropolitana"},
    {"id_regiao": 5, "nome_regiao": "Paraná",           "uf": "PR", "tipo_area": "Metropolitana"},
    {"id_regiao": 6, "nome_regiao": "Santa Catarina",   "uf": "SC", "tipo_area": "Interior"},
    {"id_regiao": 7, "nome_regiao": "Centro-Oeste",     "uf": "GO", "tipo_area": "Interior"},
]

# --- 4. Tabela de centros de distribuição ---------------------------------
# id_regiao aqui é uma CHAVE ESTRANGEIRA (FK): aponta para a tabela regioes.
centros_distribuicao = [
    {"id_cd": 1, "nome_cd": "CD Cajamar",              "cidade": "Cajamar",              "uf": "SP", "id_regiao": 1, "capacidade_pallets": 12000},
    {"id_cd": 2, "nome_cd": "CD Contagem",             "cidade": "Contagem",             "uf": "MG", "id_regiao": 3, "capacidade_pallets": 7000},
    {"id_cd": 3, "nome_cd": "CD São José dos Pinhais", "cidade": "São José dos Pinhais", "uf": "PR", "id_regiao": 5, "capacidade_pallets": 6000},
]

# --- 5. Transformar as listas em tabelas (DataFrames) ----------------------
df_regioes = pd.DataFrame(regioes)
df_cds = pd.DataFrame(centros_distribuicao)

# --- 6. Salvar em CSV ------------------------------------------------------
# sep=";" e encoding="utf-8-sig" fazem o Excel brasileiro abrir o arquivo
# com as colunas separadas e os acentos corretos.
df_regioes.to_csv(PASTA_SAIDA / "regioes.csv", index=False, sep=";", encoding="utf-8-sig")
df_cds.to_csv(PASTA_SAIDA / "centros_distribuicao.csv", index=False, sep=";", encoding="utf-8-sig")

# --- 7. Mostrar o resultado na tela ---------------------------------------
print("Regiões geradas:")
print(df_regioes)
print("\nCentros de distribuição gerados:")
print(df_cds)
print(f"\nArquivos salvos em: {PASTA_SAIDA}")