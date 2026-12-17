"""
Gera os cadastros de CLIENTES, VEÍCULOS e MOTORISTAS da
Rotaluz Distribuição (EMPRESA FICTÍCIA — DADOS SIMULADOS).

Depende dos arquivos criados por gerar_cadastros.py (regiões e CDs).
Saída: arquivos CSV na pasta data/raw.
"""

# --- 1. Importação das bibliotecas ---------------------------------------
from datetime import date, timedelta   # trabalhar com datas
from pathlib import Path               # caminhos de pastas

import numpy as np                     # números aleatórios
import pandas as pd                    # tabelas
from faker import Faker                # dados fictícios (nomes, empresas, placas)

# --- 2. Configurações gerais ----------------------------------------------
# SEMENTE ALEATÓRIA: com o mesmo número, o "sorteio" dá sempre o mesmo
# resultado. Assim, qualquer pessoa que rodar o projeto gera os MESMOS dados.
SEMENTE = 42
rng = np.random.default_rng(SEMENTE)   # gerador de números aleatórios
fake = Faker("pt_BR")                  # Faker em português do Brasil
Faker.seed(SEMENTE)

RAIZ_PROJETO = Path(__file__).resolve().parents[2]
PASTA_RAW = RAIZ_PROJETO / "data" / "raw"

QTD_CLIENTES = 500
QTD_VEICULOS = 60
QTD_MOTORISTAS = 80


# --- 3. Funções auxiliares -------------------------------------------------
# Uma FUNÇÃO é um bloco de código com nome, que pode ser reutilizado.
def data_aleatoria(inicio: date, fim: date) -> date:
    """Sorteia uma data entre 'inicio' e 'fim'."""
    total_dias = (fim - inicio).days
    return inicio + timedelta(days=int(rng.integers(0, total_dias + 1)))


def salvar_csv(df: pd.DataFrame, nome_arquivo: str) -> None:
    """Salva a tabela em CSV no padrão do Excel brasileiro."""
    df.to_csv(PASTA_RAW / nome_arquivo, index=False, sep=";", encoding="utf-8-sig")
    print(f"{nome_arquivo}: {len(df)} linhas salvas")


# --- 4. Ler as tabelas que já existem --------------------------------------
df_regioes = pd.read_csv(PASTA_RAW / "regioes.csv", sep=";", encoding="utf-8-sig")
df_cds = pd.read_csv(PASTA_RAW / "centros_distribuicao.csv", sep=";", encoding="utf-8-sig")

# --- 5. CLIENTES -------------------------------------------------------------
# Cidades possíveis em cada região (a chave é o id_regiao).
CIDADES_POR_REGIAO = {
    1: [("São Paulo", "SP"), ("Guarulhos", "SP"), ("Osasco", "SP"),
        ("Santo André", "SP"), ("São Bernardo do Campo", "SP"), ("Barueri", "SP")],
    2: [("Campinas", "SP"), ("Ribeirão Preto", "SP"), ("Sorocaba", "SP"),
        ("São José dos Campos", "SP"), ("Bauru", "SP"), ("Piracicaba", "SP")],
    3: [("Belo Horizonte", "MG"), ("Uberlândia", "MG"), ("Juiz de Fora", "MG"),
        ("Montes Claros", "MG"), ("Betim", "MG")],
    4: [("Rio de Janeiro", "RJ"), ("Niterói", "RJ"), ("Duque de Caxias", "RJ"),
        ("Nova Iguaçu", "RJ"), ("São Gonçalo", "RJ")],
    5: [("Curitiba", "PR"), ("Londrina", "PR"), ("Maringá", "PR"),
        ("Ponta Grossa", "PR"), ("Cascavel", "PR")],
    6: [("Florianópolis", "SC"), ("Joinville", "SC"), ("Blumenau", "SC"),
        ("Chapecó", "SC"), ("Itajaí", "SC")],
    7: [("Goiânia", "GO"), ("Brasília", "DF"), ("Campo Grande", "MS"),
        ("Cuiabá", "MT"), ("Anápolis", "GO")],
}

# Participação de cada região no total de clientes (a soma precisa dar 1).
PESO_REGIOES = {1: 0.30, 2: 0.18, 3: 0.14, 4: 0.12, 5: 0.10, 6: 0.08, 7: 0.08}

SEGMENTOS = ["Varejo alimentar", "Farmácia", "Materiais de construção", "E-commerce"]
PESO_SEGMENTOS = [0.40, 0.20, 0.20, 0.20]

# Janelas de recebimento (horário em que o cliente aceita receber).
JANELAS = [("06:00", "12:00"), ("07:00", "14:00"), ("08:00", "17:00"), ("13:00", "18:00")]

clientes = []
for id_cliente in range(1, QTD_CLIENTES + 1):
    # Sorteia a região respeitando os pesos (regiões maiores aparecem mais).
    id_regiao = int(rng.choice(list(PESO_REGIOES.keys()), p=list(PESO_REGIOES.values())))

    # Sorteia uma cidade dentro da região escolhida.
    cidades = CIDADES_POR_REGIAO[id_regiao]
    cidade, uf = cidades[rng.integers(0, len(cidades))]

    janela_inicio, janela_fim = JANELAS[rng.integers(0, len(JANELAS))]

    clientes.append({
        "id_cliente": id_cliente,
        "nome_fantasia": fake.company(),                 # nome de empresa fictício
        "segmento": str(rng.choice(SEGMENTOS, p=PESO_SEGMENTOS)),
        "cidade": cidade,
        "uf": uf,
        "id_regiao": id_regiao,                          # FK → regioes
        "janela_inicio": janela_inicio,
        "janela_fim": janela_fim,
        "data_cadastro": data_aleatoria(date(2018, 1, 1), date(2024, 12, 31)),
    })

df_clientes = pd.DataFrame(clientes)

# --- 6. VEÍCULOS -------------------------------------------------------------
# Parâmetros SIMULADOS por tipo de veículo:
# (capacidade_kg, capacidade_m3, consumo_km_l, valor_medio_compra_R$)
TIPOS_VEICULO = {
    "VUC":     (3000,  20, 7.0, 260_000),
    "3/4":     (4000,  25, 6.0, 310_000),
    "Toco":    (6000,  40, 4.5, 420_000),
    "Truck":   (14000, 50, 3.5, 560_000),
    "Carreta": (27000, 90, 2.5, 850_000),
}
PESO_TIPOS = [0.25, 0.25, 0.20, 0.20, 0.10]

# Distribuição da frota entre os CDs: Cajamar, Contagem, São José dos Pinhais.
PESO_CD_BASE = [0.50, 0.25, 0.25]

VIDA_UTIL_ANOS = 10      # premissa simulada para a depreciação
PERC_RESIDUAL = 0.30     # veículo vale 30% do preço de compra ao fim da vida útil

veiculos = []
for id_veiculo in range(1, QTD_VEICULOS + 1):
    tipo = str(rng.choice(list(TIPOS_VEICULO.keys()), p=PESO_TIPOS))
    cap_kg, cap_m3, consumo_medio, valor_medio = TIPOS_VEICULO[tipo]

    # Variação de ±10% para os veículos não ficarem todos iguais.
    valor_aquisicao = round(valor_medio * rng.uniform(0.9, 1.1), 2)

    veiculos.append({
        "id_veiculo": id_veiculo,
        "placa": fake.unique.license_plate(),            # placa fictícia, sem repetir
        "tipo_veiculo": tipo,
        "capacidade_kg": cap_kg,
        "capacidade_m3": cap_m3,
        "consumo_km_l": round(consumo_medio * rng.uniform(0.9, 1.1), 2),
        "id_cd_base": int(rng.choice(df_cds["id_cd"], p=PESO_CD_BASE)),  # FK → CDs
        "data_aquisicao": data_aleatoria(date(2016, 1, 1), date(2024, 12, 31)),
        "valor_aquisicao": valor_aquisicao,
        "valor_residual": round(valor_aquisicao * PERC_RESIDUAL, 2),
        "vida_util_anos": VIDA_UTIL_ANOS,
        "ativo": True,
    })

df_veiculos = pd.DataFrame(veiculos)

# --- 7. MOTORISTAS -----------------------------------------------------------
motoristas = []
for id_motorista in range(1, QTD_MOTORISTAS + 1):
    motoristas.append({
        "id_motorista": id_motorista,
        "nome": fake.name(),                              # nome fictício
        "id_cd_base": int(rng.choice(df_cds["id_cd"], p=PESO_CD_BASE)),  # FK → CDs
        "data_admissao": data_aleatoria(date(2012, 1, 1), date(2024, 12, 31)),
        "categoria_cnh": str(rng.choice(["C", "D", "E"], p=[0.15, 0.50, 0.35])),
    })

df_motoristas = pd.DataFrame(motoristas)

# --- 8. Validação das chaves estrangeiras -----------------------------------
# 'assert' interrompe o programa com erro se a condição for falsa.
# Aqui garantimos que toda FK aponta para um registro que existe.
assert df_clientes["id_regiao"].isin(df_regioes["id_regiao"]).all(), "Cliente com região inexistente!"
assert df_veiculos["id_cd_base"].isin(df_cds["id_cd"]).all(), "Veículo com CD inexistente!"
assert df_motoristas["id_cd_base"].isin(df_cds["id_cd"]).all(), "Motorista com CD inexistente!"
print("Validação das chaves estrangeiras: OK\n")

# --- 9. Salvar e mostrar um resumo -------------------------------------------
salvar_csv(df_clientes, "clientes.csv")
salvar_csv(df_veiculos, "veiculos.csv")
salvar_csv(df_motoristas, "motoristas.csv")

print("\nClientes por região:")
print(df_clientes["id_regiao"].value_counts().sort_index())
print("\nVeículos por tipo:")
print(df_veiculos["tipo_veiculo"].value_counts())
print("\nAmostra de veículos:")
print(df_veiculos[["placa", "tipo_veiculo", "capacidade_kg", "valor_aquisicao", "id_cd_base"]].head())
