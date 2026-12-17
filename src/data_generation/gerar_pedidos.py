"""
Gera CALENDÁRIO, PRODUTOS, PEDIDOS e ITENS DOS PEDIDOS da
Rotaluz Distribuição (EMPRESA FICTÍCIA — DADOS SIMULADOS).

Período simulado: 01/12/2024 a 30/11/2026 (24 meses completos).
Depende de: clientes.csv (gerado por gerar_clientes_frota.py).
Saída: arquivos CSV na pasta data/raw.
"""

# --- 1. Importação das bibliotecas ---------------------------------------
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from faker import Faker

# --- 2. Configurações gerais ----------------------------------------------
SEMENTE = 42
rng = np.random.default_rng(SEMENTE)
fake = Faker("pt_BR")
Faker.seed(SEMENTE)

RAIZ_PROJETO = Path(__file__).resolve().parents[2]
PASTA_RAW = RAIZ_PROJETO / "data" / "raw"

DATA_INICIO = date(2024, 12, 1)
DATA_FIM = date(2026, 11, 30)

PEDIDOS_POR_DIA_UTIL = 66      # média de pedidos num dia útil "normal"
CRESCIMENTO_ANUAL = 0.10       # a operação cresce 10% ao ano
QTD_PRODUTOS = 150


def salvar_csv(df: pd.DataFrame, nome_arquivo: str) -> None:
    """Salva a tabela em CSV no padrão do Excel brasileiro."""
    df.to_csv(PASTA_RAW / nome_arquivo, index=False, sep=";", encoding="utf-8-sig")
    print(f"{nome_arquivo}: {len(df):,} linhas salvas".replace(",", "."))


# --- 3. CALENDÁRIO ------------------------------------------------------------
# Feriados nacionais do período. Carnaval e Corpus Christi são "ponto
# facultativo", mas tratamos como dia sem operação para simplificar.
FERIADOS = {
    date(2024, 12, 25): "Natal",
    date(2025, 1, 1): "Confraternização Universal",
    date(2025, 3, 3): "Carnaval", date(2025, 3, 4): "Carnaval",
    date(2025, 4, 18): "Sexta-feira Santa",
    date(2025, 4, 21): "Tiradentes",
    date(2025, 5, 1): "Dia do Trabalho",
    date(2025, 6, 19): "Corpus Christi",
    date(2025, 9, 7): "Independência",
    date(2025, 10, 12): "Nossa Senhora Aparecida",
    date(2025, 11, 2): "Finados",
    date(2025, 11, 15): "Proclamação da República",
    date(2025, 11, 20): "Consciência Negra",
    date(2025, 12, 25): "Natal",
    date(2026, 1, 1): "Confraternização Universal",
    date(2026, 2, 16): "Carnaval", date(2026, 2, 17): "Carnaval",
    date(2026, 4, 3): "Sexta-feira Santa",
    date(2026, 4, 21): "Tiradentes",
    date(2026, 5, 1): "Dia do Trabalho",
    date(2026, 6, 4): "Corpus Christi",
    date(2026, 9, 7): "Independência",
    date(2026, 10, 12): "Nossa Senhora Aparecida",
    date(2026, 11, 2): "Finados",
    date(2026, 11, 15): "Proclamação da República",
    date(2026, 11, 20): "Consciência Negra",
}

NOMES_MES = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho",
             "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"]
NOMES_DIA = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"]

# pd.date_range cria uma lista com todos os dias do período.
datas = pd.date_range(DATA_INICIO, DATA_FIM, freq="D").date
df_calendario = pd.DataFrame({
    "data": datas,
    "ano": [d.year for d in datas],
    "mes": [d.month for d in datas],
    "nome_mes": [NOMES_MES[d.month - 1] for d in datas],
    "dia_semana": [NOMES_DIA[d.weekday()] for d in datas],   # weekday(): 0 = segunda
    "fim_de_semana": [d.weekday() >= 5 for d in datas],
    "feriado": [d in FERIADOS for d in datas],
})


def eh_dia_util(d: date) -> bool:
    """Dia útil = segunda a sexta, sem feriado."""
    return d.weekday() < 5 and d not in FERIADOS


def somar_dias_uteis(inicio: date, dias: int) -> date:
    """Avança 'dias' dias úteis a partir de 'inicio' (usado no prazo prometido)."""
    atual = inicio
    while dias > 0:
        atual += timedelta(days=1)
        if eh_dia_util(atual):
            dias -= 1
    return atual


# --- 4. PRODUTOS -------------------------------------------------------------
# Cada unidade é uma CAIXA (volume fechado), como numa operação B2B.
# Faixas SIMULADAS: (peso_kg mín, máx), (volume_m3 mín, máx), (valor_R$ mín, máx)
CATEGORIAS = {
    "Alimentos":               ((1.0, 25.0), (0.005, 0.050), (20, 300)),
    "Bebidas":                 ((6.0, 18.0), (0.010, 0.030), (15, 150)),
    "Higiene e limpeza":       ((1.0, 15.0), (0.005, 0.040), (20, 200)),
    "Medicamentos":            ((0.2, 5.0),  (0.002, 0.020), (50, 1500)),
    "Materiais de construção": ((5.0, 50.0), (0.010, 0.080), (20, 600)),
    "Eletrônicos":             ((1.0, 30.0), (0.010, 0.300), (200, 5000)),
    "Utilidades domésticas":   ((1.0, 15.0), (0.010, 0.150), (30, 800)),
}
nomes_categorias = list(CATEGORIAS.keys())

produtos = []
for id_produto in range(1, QTD_PRODUTOS + 1):
    categoria = nomes_categorias[(id_produto - 1) % len(nomes_categorias)]  # reveza as categorias
    (p_min, p_max), (v_min, v_max), (r_min, r_max) = CATEGORIAS[categoria]
    produtos.append({
        "id_produto": id_produto,
        "descricao": f"{categoria} — item {id_produto:03d}",
        "categoria": categoria,
        "peso_unit_kg": round(rng.uniform(p_min, p_max), 2),
        "volume_unit_m3": round(rng.uniform(v_min, v_max), 4),
        "valor_unit": round(rng.uniform(r_min, r_max), 2),
    })
df_produtos = pd.DataFrame(produtos)

# Que categorias cada segmento de cliente costuma comprar (afinidade).
CATEGORIAS_POR_SEGMENTO = {
    "Varejo alimentar":        ["Alimentos", "Bebidas", "Higiene e limpeza", "Utilidades domésticas"],
    "Farmácia":                ["Medicamentos", "Higiene e limpeza"],
    "Materiais de construção": ["Materiais de construção", "Utilidades domésticas"],
    "E-commerce":              ["Eletrônicos", "Utilidades domésticas", "Higiene e limpeza"],
}
# Para cada segmento, guardamos a lista de ids de produtos que ele pode comprar.
produtos_por_segmento = {
    seg: df_produtos.loc[df_produtos["categoria"].isin(cats), "id_produto"].to_numpy()
    for seg, cats in CATEGORIAS_POR_SEGMENTO.items()
}

# --- 5. PEDIDOS --------------------------------------------------------------
df_clientes = pd.read_csv(PASTA_RAW / "clientes.csv", sep=";", encoding="utf-8-sig")

# Qual CD atende cada região (a chave é o id_regiao, o valor é o id_cd).
CD_POR_REGIAO = {1: 1, 2: 1, 3: 2, 4: 1, 5: 3, 6: 3, 7: 2}

# Prazo prometido ao cliente, em dias úteis, por região (SLA simulado).
PRAZO_POR_REGIAO = {1: 1, 2: 2, 3: 2, 4: 2, 5: 1, 6: 2, 7: 4}

# SAZONALIDADE: multiplicador de volume por mês (1,00 = mês normal).
# Jan/fev mais fracos; novembro (Black Friday) e dezembro mais fortes.
SAZONALIDADE = {1: 0.85, 2: 0.88, 3: 0.97, 4: 0.98, 5: 1.00, 6: 0.98,
                7: 1.00, 8: 1.02, 9: 1.00, 10: 1.05, 11: 1.20, 12: 1.15}

# CURVA ABC DE CLIENTES: poucos clientes concentram muitos pedidos.
# A distribuição lognormal cria esse efeito "poucos grandes, muitos pequenos".
peso_clientes = rng.lognormal(mean=0, sigma=1.0, size=len(df_clientes))
peso_clientes = peso_clientes / peso_clientes.sum()   # transforma em probabilidades

pedidos = []
itens = []
id_pedido = 0
id_item = 0

for d in datas:
    if d.weekday() == 6 or d in FERIADOS:   # domingo e feriado: sem pedidos
        continue

    # Média esperada de pedidos no dia = base × tendência × sazonalidade × sábado
    anos_passados = (d - DATA_INICIO).days / 365
    media_dia = (PEDIDOS_POR_DIA_UTIL
                 * (1 + CRESCIMENTO_ANUAL) ** anos_passados
                 * SAZONALIDADE[d.month]
                 * (0.30 if d.weekday() == 5 else 1.0))   # sábado: 30% do volume

    # POISSON: distribuição clássica para "quantos eventos acontecem num período".
    qtd_pedidos_dia = rng.poisson(media_dia)

    clientes_do_dia = rng.choice(df_clientes.index, size=qtd_pedidos_dia, p=peso_clientes)

    for idx_cliente in clientes_do_dia:
        cliente = df_clientes.loc[idx_cliente]
        id_pedido += 1

        hora = datetime(d.year, d.month, d.day,
                        int(rng.integers(7, 19)), int(rng.integers(0, 60)))

        # Pedido feito depois das 14h entra no processo do dia seguinte (corte).
        prazo = PRAZO_POR_REGIAO[cliente["id_regiao"]] + (1 if hora.hour >= 14 else 0)

        pedidos.append({
            "id_pedido": id_pedido,
            "id_cliente": int(cliente["id_cliente"]),                  # FK → clientes
            "id_cd": CD_POR_REGIAO[cliente["id_regiao"]],              # FK → CDs
            "data_pedido": hora,
            "data_prometida": somar_dias_uteis(d, prazo),
        })

        # ITENS: cada pedido tem de 1 a 6 produtos diferentes, do perfil do cliente.
        opcoes = produtos_por_segmento[cliente["segmento"]]
        qtd_itens = int(rng.integers(1, 7))
        for id_prod in rng.choice(opcoes, size=qtd_itens, replace=False):
            id_item += 1
            itens.append({
                "id_item": id_item,
                "id_pedido": id_pedido,                                 # FK → pedidos
                "id_produto": int(id_prod),                             # FK → produtos
                "quantidade": int(rng.integers(1, 41)),                 # 1 a 40 caixas
            })

df_pedidos = pd.DataFrame(pedidos)
df_itens = pd.DataFrame(itens)

# --- 6. Validações -------------------------------------------------------------
assert df_pedidos["id_pedido"].is_unique, "id_pedido repetido!"
assert df_itens["id_pedido"].isin(df_pedidos["id_pedido"]).all(), "Item sem pedido!"
assert df_itens["id_produto"].isin(df_produtos["id_produto"]).all(), "Item com produto inexistente!"
assert (pd.to_datetime(df_pedidos["data_prometida"]) >= pd.to_datetime(df_pedidos["data_pedido"]).dt.normalize()).all(), \
    "Prazo prometido antes do pedido!"
print("Validações: OK\n")

# --- 7. Salvar e resumir ---------------------------------------------------------
salvar_csv(df_calendario, "calendario.csv")
salvar_csv(df_produtos, "produtos.csv")
salvar_csv(df_pedidos, "pedidos.csv")
salvar_csv(df_itens, "itens_pedido.csv")

print("\nPedidos por mês (repare na sazonalidade e no crescimento):")
por_mes = df_pedidos.groupby(pd.to_datetime(df_pedidos["data_pedido"]).dt.to_period("M")).size()
print(por_mes.to_string())

# Quanto dos pedidos vem dos 20% maiores clientes? (princípio de Pareto)
pedidos_por_cliente = df_pedidos["id_cliente"].value_counts()
top20 = pedidos_por_cliente.head(int(len(df_clientes) * 0.20)).sum()
print(f"\nOs 20% maiores clientes fazem {top20 / len(df_pedidos):.0%} dos pedidos.")
