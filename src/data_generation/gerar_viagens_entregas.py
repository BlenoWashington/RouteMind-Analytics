"""
Gera VIAGENS, ENTREGAS e OCORRÊNCIAS da Rotaluz Distribuição
(EMPRESA FICTÍCIA — DADOS SIMULADOS).

O que este script simula, em linguagem de operação:
  1. Para cada pedido, define o DIA DE EXPEDIÇÃO (saída do CD) a partir do
     prazo prometido e do tempo de trânsito até a cidade do cliente.
  2. Em cada CD e em cada dia, agrupa os pedidos por destino e monta as
     VIAGENS (roteirização simplificada), respeitando capacidade do veículo,
     número máximo de paradas, CD de base e CNH do motorista.
  3. Simula o que aconteceu na rua: atraso na saída, trânsito, quebras,
     janelas de recebimento, avarias, recusas e clientes ausentes.

ATENÇÃO (transparência): os fatores que aumentam o risco de atraso foram
definidos DE PROPÓSITO nesta simulação (ver bloco 2). As análises das
próximas etapas devem "redescobrir" esses padrões a partir dos dados.

Depende de: clientes, veiculos, motoristas, produtos, pedidos, itens_pedido
e calendario (todos em data/raw).
"""

# --- 1. Importação das bibliotecas -----------------------------------------
from collections import defaultdict
from datetime import date, datetime, time, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

# --- 2. Configurações e premissas da simulação ------------------------------
SEMENTE = 42
rng = np.random.default_rng(SEMENTE)

RAIZ_PROJETO = Path(__file__).resolve().parents[2]
PASTA_RAW = RAIZ_PROJETO / "data" / "raw"

# Distância rodoviária APROXIMADA (km) do CD que atende cada cidade.
DISTANCIA_CD_CIDADE = {
    # Atendidas pelo CD Cajamar (SP)
    "São Paulo": 40, "Guarulhos": 55, "Osasco": 30, "Santo André": 65,
    "São Bernardo do Campo": 60, "Barueri": 25, "Campinas": 60,
    "Ribeirão Preto": 290, "Sorocaba": 90, "São José dos Campos": 120,
    "Bauru": 320, "Piracicaba": 140, "Rio de Janeiro": 440, "Niterói": 455,
    "Duque de Caxias": 430, "Nova Iguaçu": 415, "São Gonçalo": 465,
    # Atendidas pelo CD Contagem (MG)
    "Belo Horizonte": 20, "Betim": 15, "Juiz de Fora": 280,
    "Montes Claros": 430, "Uberlândia": 540, "Brasília": 730,
    "Anápolis": 850, "Goiânia": 900, "Campo Grande": 1250, "Cuiabá": 1550,
    # Atendidas pelo CD São José dos Pinhais (PR)
    "Curitiba": 20, "Ponta Grossa": 120, "Joinville": 120, "Itajaí": 200,
    "Blumenau": 210, "Florianópolis": 310, "Londrina": 390, "Maringá": 430,
    "Chapecó": 480, "Cascavel": 500,
}

LIMITE_ROTA_LOCAL_KM = 150     # até aqui, a rota é "local" (várias paradas)
MAX_PARADAS_LOCAL = 6
MAX_PARADAS_LONGA = 6
PROB_VEICULO_INADEQUADO = 0.25  # chance de o planejador usar um veículo maior que o necessário

# Fatores que AUMENTAM o tempo real de viagem (multiplicadores).
FATOR_REGIAO = {1: 1.10, 4: 1.15}          # trânsito: Grande SP e Rio de Janeiro
FATOR_SEXTA = 1.08
MESES_CHUVA = {12, 1, 2, 3}                # período chuvoso no Sudeste
FATOR_CHUVA = 1.07
MESES_PICO = {11, 12}                      # Black Friday e fim de ano
PROB_TRANSITO_PESADO = 0.03
IDADE_VEICULO_RISCO = 7                    # anos: veículos mais velhos quebram mais
PROB_QUEBRA = {"novo": 0.004, "velho": 0.020}

# Problemas na entrega (probabilidade por parada).
PROB_CLIENTE_AUSENTE = 0.012
PROB_AVARIA = 0.020
PROB_RECUSA = 0.008
PROB_ENDERECO_INCORRETO = 0.006


# --- 3. Funções auxiliares ---------------------------------------------------
def ler_csv(nome: str) -> pd.DataFrame:
    return pd.read_csv(PASTA_RAW / nome, sep=";", encoding="utf-8-sig")


def salvar_csv(df: pd.DataFrame, nome_arquivo: str) -> None:
    df.to_csv(PASTA_RAW / nome_arquivo, index=False, sep=";", encoding="utf-8-sig")
    print(f"{nome_arquivo}: {len(df):,} linhas salvas".replace(",", "."))


def minutos_de_viagem(km: float) -> float:
    """Tempo PLANEJADO de deslocamento: trecho urbano a 30 km/h e rodovia a 65 km/h."""
    urbano = min(km, 40)
    rodovia = max(km - 40, 0)
    return (urbano / 30 + rodovia / 65) * 60


def descanso_obrigatorio_min(km: float) -> float:
    """Viagens longas incluem descanso do motorista (simplificação da Lei do Motorista)."""
    return (km // 650) * 11 * 60


# --- 4. Carregar os dados gerados nas partes anteriores ----------------------
df_clientes = ler_csv("clientes.csv")
df_veiculos = ler_csv("veiculos.csv")
df_motoristas = ler_csv("motoristas.csv")
df_produtos = ler_csv("produtos.csv")
df_pedidos = ler_csv("pedidos.csv")
df_itens = ler_csv("itens_pedido.csv")
df_calendario = ler_csv("calendario.csv")

FERIADOS = set(pd.to_datetime(df_calendario.loc[df_calendario["feriado"], "data"]).dt.date)


def eh_dia_util(d: date) -> bool:
    return d.weekday() < 5 and d not in FERIADOS


def proximo_dia_util(d: date) -> date:
    d += timedelta(days=1)
    while not eh_dia_util(d):
        d += timedelta(days=1)
    return d


def recuar_dias_uteis(d: date, dias: int) -> date:
    while dias > 0:
        d -= timedelta(days=1)
        if eh_dia_util(d):
            dias -= 1
    return d


# --- 5. Preparar os pedidos: peso, volume, destino e dia de expedição ---------
# Peso e volume de cada item = quantidade × peso/volume unitário do produto.
itens = df_itens.merge(df_produtos[["id_produto", "peso_unit_kg", "volume_unit_m3"]], on="id_produto")
itens["peso_kg"] = itens["quantidade"] * itens["peso_unit_kg"]
itens["volume_m3"] = itens["quantidade"] * itens["volume_unit_m3"]
carga = itens.groupby("id_pedido").agg(
    peso_kg=("peso_kg", "sum"), volume_m3=("volume_m3", "sum"), qtd_total=("quantidade", "sum")
)

ped = (df_pedidos
       .merge(carga, left_on="id_pedido", right_index=True)
       .merge(df_clientes[["id_cliente", "cidade", "id_regiao", "janela_inicio", "janela_fim"]],
              on="id_cliente"))
ped["data_pedido"] = pd.to_datetime(ped["data_pedido"])
ped["data_prometida"] = pd.to_datetime(ped["data_prometida"]).dt.date

# Distância de cada cliente: distância da cidade com variação de ±10% (endereços diferentes).
ped["distancia_km"] = (ped["cidade"].map(DISTANCIA_CD_CIDADE)
                       * rng.uniform(0.9, 1.1, len(ped))).round(1)
assert ped["distancia_km"].notna().all(), "Existe cidade sem distância cadastrada!"

# Dias de trânsito: até 500 km chega no mesmo dia; até 1.000 km, 1 dia; acima, 2 dias.
ped["dias_transito"] = np.select([ped["distancia_km"] <= 500, ped["distancia_km"] <= 1000], [0, 1], 2)

# Dia de expedição = prazo prometido menos o trânsito, mas nunca antes do dia útil
# seguinte ao pedido (a separação no CD precisa acontecer).
def calcular_expedicao(linha) -> date:
    alvo = recuar_dias_uteis(linha["data_prometida"], int(linha["dias_transito"]))
    minimo = proximo_dia_util(linha["data_pedido"].date())
    return max(alvo, minimo)

ped["data_expedicao"] = ped.apply(calcular_expedicao, axis=1)
ped["rota_local"] = ped["distancia_km"] <= LIMITE_ROTA_LOCAL_KM

# Fila de expedição: para cada (CD, dia), a lista de pedidos a sair.
fila = defaultdict(list)
for idx, linha in ped.iterrows():
    fila[(linha["id_cd"], linha["data_expedicao"])].append(idx)

# --- 6. Estruturas de controle da frota e dos motoristas ---------------------
df_veiculos["data_aquisicao"] = pd.to_datetime(df_veiculos["data_aquisicao"]).dt.date
veiculo_livre_em = {v: date.min for v in df_veiculos["id_veiculo"]}
motorista_livre_em = {m: date.min for m in df_motoristas["id_motorista"]}
veiculos_por_cd = {cd: grupo for cd, grupo in df_veiculos.groupby("id_cd_base")}
motoristas_por_cd = {cd: grupo for cd, grupo in df_motoristas.groupby("id_cd_base")}


def escolher_veiculo(cd: int, dia: date, peso: float, volume: float):
    """Escolhe um veículo livre do CD que comporte a carga."""
    livres = veiculos_por_cd[cd]
    livres = livres[[veiculo_livre_em[v] <= dia for v in livres["id_veiculo"]]]
    cabem = livres[(livres["capacidade_kg"] >= peso) & (livres["capacidade_m3"] >= volume)]
    if cabem.empty:
        return None
    if rng.random() < PROB_VEICULO_INADEQUADO:
        return cabem.sample(1, random_state=int(rng.integers(1_000_000))).iloc[0]  # escolha "ruim"
    return cabem.sort_values("capacidade_kg").iloc[0]                              # o menor que cabe


def escolher_motorista(cd: int, dia: date, tipo_veiculo: str) -> int:
    """Motorista do mesmo CD, com CNH compatível (Carreta exige categoria E)."""
    grupo = motoristas_por_cd[cd]
    if tipo_veiculo == "Carreta":
        grupo = grupo[grupo["categoria_cnh"] == "E"]
    livres = [m for m in grupo["id_motorista"] if motorista_livre_em[m] <= dia]
    candidatos = livres if livres else list(grupo["id_motorista"])  # sem livre: hora extra
    return int(rng.choice(candidatos))


def maior_capacidade_livre(cd: int, dia: date):
    livres = veiculos_por_cd[cd]
    livres = livres[[veiculo_livre_em[v] <= dia for v in livres["id_veiculo"]]]
    if livres.empty:
        return None
    return livres["capacidade_kg"].max(), livres["capacidade_m3"].max()


# --- 7. Roteirização e simulação, dia a dia ------------------------------------
viagens, entregas, ocorrencias = [], [], []
id_viagem = id_entrega = id_ocorrencia = 0


def registrar_ocorrencia(id_ent: int, tipo: str, quando: datetime, descricao: str) -> None:
    global id_ocorrencia
    id_ocorrencia += 1
    ocorrencias.append({"id_ocorrencia": id_ocorrencia, "id_entrega": id_ent,
                        "tipo_ocorrencia": tipo, "data_hora": quando, "descricao": descricao})


dia = min(d for _, d in fila)
ultimo_dia = max(d for _, d in fila)
while dia <= ultimo_dia or any(fila.values()):
    if not eh_dia_util(dia):
        dia += timedelta(days=1)
        continue

    for cd in (1, 2, 3):
        pedidos_do_dia = fila.pop((cd, dia), [])
        if not pedidos_do_dia:
            continue

        # Agrupa por destino: na mesma região, rotas locais de um lado e longas do outro.
        grupos = defaultdict(list)
        for idx in pedidos_do_dia:
            p = ped.loc[idx]
            chave = (p["id_regiao"], "local" if p["rota_local"] else "longa")
            grupos[chave].append(idx)

        for chave, lista in grupos.items():
            if chave[1] == "local":
                # Rota local: prioriza quem fecha o recebimento mais cedo.
                lista.sort(key=lambda i: (ped.at[i, "janela_fim"], ped.at[i, "distancia_km"]))
                max_paradas = MAX_PARADAS_LOCAL
            else:
                # Rota longa: segue a estrada, do mais perto ao mais longe.
                lista.sort(key=lambda i: ped.at[i, "distancia_km"])
                max_paradas = MAX_PARADAS_LONGA

            while lista:
                capacidade = maior_capacidade_livre(cd, dia)
                if capacidade is None:
                    # FALTA DE VEÍCULO: o restante fica para o próximo dia útil.
                    fila[(cd, proximo_dia_util(dia))].extend(lista)
                    break
                cap_kg, cap_m3 = capacidade

                # Monta a carga da viagem até atingir capacidade ou limite de paradas.
                rota, peso, volume = [], 0.0, 0.0
                while lista and len(rota) < max_paradas:
                    p = ped.loc[lista[0]]
                    if rota and (peso + p["peso_kg"] > cap_kg or volume + p["volume_m3"] > cap_m3):
                        break
                    rota.append(lista.pop(0))
                    peso += p["peso_kg"]
                    volume += p["volume_m3"]

                veiculo = escolher_veiculo(cd, dia, peso, volume)
                if veiculo is None:   # pedido único maior que qualquer veículo livre
                    veiculo = veiculos_por_cd[cd].sort_values("capacidade_kg").iloc[-1]
                id_motorista = escolher_motorista(cd, dia, veiculo["tipo_veiculo"])
                id_viagem += 1

                # ---- Horários planejados ----
                longa = chave[1] != "local"
                if longa:
                    # Rota longa: sai de madrugada para chegar ao 1º cliente perto das 7h.
                    ida_min = minutos_de_viagem(ped.at[rota[0], "distancia_km"])
                    saida_prevista = max(datetime.combine(dia, time(7, 0)) - timedelta(minutes=ida_min),
                                         datetime.combine(dia, time(0, 30)))
                else:
                    saida_prevista = datetime.combine(dia, time(6, 0))
                saida_prevista += timedelta(minutes=int(rng.integers(0, 61)))

                # ---- Atraso na saída do CD (expedição) ----
                media_atraso_saida = 15
                if dia.weekday() == 0:
                    media_atraso_saida += 10           # segunda-feira: acúmulo do fim de semana
                if dia.month in MESES_PICO:
                    media_atraso_saida += 15           # pico de volume no CD
                if peso / veiculo["capacidade_kg"] > 0.9:
                    media_atraso_saida += 10           # carregamento mais demorado
                saida_realizada = saida_prevista + timedelta(minutes=float(rng.exponential(media_atraso_saida)))

                # ---- Multiplicador de tempo real na rua ----
                fator = float(rng.lognormal(0, 0.12))
                fator *= FATOR_REGIAO.get(chave[0], 1.0)
                if dia.weekday() == 4:
                    fator *= FATOR_SEXTA
                if dia.month in MESES_CHUVA:
                    fator *= FATOR_CHUVA
                if dia.month in MESES_PICO:
                    fator *= 1.05
                idade_veiculo = (dia - veiculo["data_aquisicao"]).days / 365
                prob_quebra = PROB_QUEBRA["velho" if idade_veiculo > IDADE_VEICULO_RISCO else "novo"]
                parada_quebra = int(rng.integers(0, len(rota))) if rng.random() < prob_quebra else -1

                relogio_plan = saida_prevista
                relogio_real = saida_realizada
                km_rota = 0.0
                posicao_anterior = 0.0

                for seq, idx in enumerate(rota, start=1):
                    p = ped.loc[idx]
                    id_entrega += 1

                    # Deslocamento até a parada (entre paradas próximas: 2 a 8 km).
                    trecho = p["distancia_km"] if seq == 1 else max(abs(p["distancia_km"] - posicao_anterior),
                                                                     float(rng.uniform(2, 8)))
                    km_rota += trecho
                    posicao_anterior = p["distancia_km"]
                    plan_min = minutos_de_viagem(trecho) + descanso_obrigatorio_min(trecho)
                    real_min = plan_min * fator

                    eventos = []
                    if rng.random() < PROB_TRANSITO_PESADO:
                        extra = float(rng.uniform(60, 180))
                        real_min += extra
                        eventos.append(("Trânsito", f"Congestionamento atípico (+{extra:.0f} min)"))
                    if seq - 1 == parada_quebra:
                        extra = float(rng.uniform(120, 300))
                        real_min += extra
                        eventos.append(("Quebra do veículo", f"Pane mecânica na rota (+{extra:.0f} min)"))
                    if rng.random() < PROB_ENDERECO_INCORRETO:
                        extra = float(rng.uniform(30, 90))
                        real_min += extra
                        eventos.append(("Endereço incorreto", f"Endereço divergente no cadastro (+{extra:.0f} min)"))

                    chegada_plan = relogio_plan + timedelta(minutes=plan_min)
                    chegada_real = relogio_real + timedelta(minutes=real_min)

                    # Janela de recebimento do cliente.
                    j_ini = time.fromisoformat(p["janela_inicio"])
                    j_fim = time.fromisoformat(p["janela_fim"])
                    if chegada_plan.time() < j_ini:
                        chegada_plan = datetime.combine(chegada_plan.date(), j_ini)
                    if chegada_real.time() < j_ini:
                        chegada_real = datetime.combine(chegada_real.date(), j_ini)   # espera abrir
                    elif chegada_real.time() > j_fim:
                        eventos.append(("Fora da janela de recebimento",
                                        "Chegou após o horário do cliente; reentrega no próximo dia útil"))
                        chegada_real = datetime.combine(proximo_dia_util(chegada_real.date()), j_ini) \
                            + timedelta(minutes=int(rng.integers(30, 120)))

                    # Tempo de descarga: 15 min + 0,15 min por caixa (máx. 60 min).
                    descarga = min(15 + 0.15 * p["qtd_total"], 60)

                    # Resultado da entrega.
                    status, qtd_entregue = "Entregue", int(p["qtd_total"])
                    sorteio = rng.random()
                    if sorteio < PROB_CLIENTE_AUSENTE:
                        status, qtd_entregue = "Não entregue", 0
                        eventos.append(("Cliente ausente", "Estabelecimento fechado no momento da entrega"))
                    elif sorteio < PROB_CLIENTE_AUSENTE + PROB_RECUSA:
                        status, qtd_entregue = "Devolvida", 0
                        eventos.append(("Recusa", "Cliente recusou o recebimento"))
                    elif sorteio < PROB_CLIENTE_AUSENTE + PROB_RECUSA + PROB_AVARIA:
                        if p["qtd_total"] > 1:
                            status = "Parcial"
                            qtd_entregue = int(p["qtd_total"] - rng.integers(1, min(5, p["qtd_total"] - 1) + 1))
                        else:
                            status, qtd_entregue = "Devolvida", 0
                        eventos.append(("Avaria", "Mercadoria danificada no transporte"))

                    entregas.append({
                        "id_entrega": id_entrega,
                        "id_pedido": int(p["id_pedido"]),                     # FK → pedidos
                        "id_viagem": id_viagem,                               # FK → viagens
                        "sequencia_parada": seq,
                        "distancia_cd_km": p["distancia_km"],
                        "data_hora_prevista": chegada_plan.replace(second=0, microsecond=0),
                        "data_hora_chegada": (None if status == "Não entregue"
                                              else chegada_real.replace(second=0, microsecond=0)),
                        "quantidade_entregue": qtd_entregue,
                        "status_entrega": status,
                    })
                    for tipo, descricao in eventos:
                        registrar_ocorrencia(id_entrega, tipo, chegada_real.replace(second=0, microsecond=0),
                                             descricao)

                    relogio_plan = chegada_plan + timedelta(minutes=descarga)
                    relogio_real = max(relogio_real + timedelta(minutes=real_min), chegada_real) \
                        + timedelta(minutes=descarga)

                # Retorno ao CD.
                retorno_plan_min = minutos_de_viagem(posicao_anterior) + descanso_obrigatorio_min(posicao_anterior)
                km_rota += posicao_anterior
                retorno_real = relogio_real + timedelta(minutes=retorno_plan_min * fator)
                tempo_estimado = (relogio_plan + timedelta(minutes=retorno_plan_min) - saida_prevista)

                viagens.append({
                    "id_viagem": id_viagem,
                    "id_veiculo": int(veiculo["id_veiculo"]),                 # FK → veiculos
                    "id_motorista": id_motorista,                             # FK → motoristas
                    "id_cd": cd,                                              # FK → CDs
                    "data_viagem": dia,
                    "saida_prevista": saida_prevista.replace(second=0, microsecond=0),
                    "saida_realizada": saida_realizada.replace(second=0, microsecond=0),
                    "retorno_realizado": retorno_real.replace(second=0, microsecond=0),
                    "km_previsto": round(km_rota, 1),
                    "km_realizado": round(km_rota * float(rng.uniform(1.0, 1.08)), 1),
                    "tempo_estimado_min": int(tempo_estimado.total_seconds() // 60),
                })

                # Veículo e motorista ficam ocupados até o dia do retorno.
                livre = max(retorno_real.date() + timedelta(days=1), dia + timedelta(days=1))
                veiculo_livre_em[int(veiculo["id_veiculo"])] = livre
                motorista_livre_em[id_motorista] = livre

    dia += timedelta(days=1)

df_viagens = pd.DataFrame(viagens)
df_entregas = pd.DataFrame(entregas)
df_ocorrencias = pd.DataFrame(ocorrencias)

# --- 8. Validações -----------------------------------------------------------
assert df_entregas["id_pedido"].is_unique, "Pedido entregue mais de uma vez!"
assert len(df_entregas) == len(df_pedidos), "Existem pedidos sem entrega!"
assert df_entregas["id_viagem"].isin(df_viagens["id_viagem"]).all(), "Entrega sem viagem!"
assert df_ocorrencias["id_entrega"].isin(df_entregas["id_entrega"]).all(), "Ocorrência sem entrega!"
v = df_viagens.merge(df_veiculos[["id_veiculo", "tipo_veiculo"]], on="id_veiculo") \
              .merge(df_motoristas[["id_motorista", "categoria_cnh", "id_cd_base"]], on="id_motorista")
assert not ((v["tipo_veiculo"] == "Carreta") & (v["categoria_cnh"] != "E")).any(), "Carreta sem CNH E!"
assert (v["id_cd"] == v["id_cd_base"]).all(), "Motorista fora do seu CD!"
print("Validações: OK\n")

# --- 9. Salvar e resumir -------------------------------------------------------
salvar_csv(df_viagens, "viagens.csv")
salvar_csv(df_entregas, "entregas.csv")
salvar_csv(df_ocorrencias, "ocorrencias.csv")

# Prévia dos indicadores (o cálculo oficial será feito em SQL na Etapa 6).
resumo = df_entregas.merge(df_pedidos[["id_pedido", "data_prometida"]], on="id_pedido")
resumo = resumo.merge(carga[["qtd_total"]], left_on="id_pedido", right_index=True)
chegada = pd.to_datetime(resumo["data_hora_chegada"]).dt.date
no_prazo = chegada.notna() & (chegada <= pd.to_datetime(resumo["data_prometida"]).dt.date)
completo = resumo["quantidade_entregue"] == resumo["qtd_total"]
print(f"\nPrévia — OTD (no prazo): {no_prazo.mean():.1%}")
print(f"Prévia — OTIF (no prazo e completo): {(no_prazo & completo).mean():.1%}")
print(f"Entregas por viagem (média): {len(df_entregas) / len(df_viagens):.1f}")
print("\nOcorrências por tipo:")
print(df_ocorrencias["tipo_ocorrencia"].value_counts().to_string())
