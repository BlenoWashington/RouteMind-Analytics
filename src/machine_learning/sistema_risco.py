"""
SISTEMA DE PREVISÃO DE RISCO DE ATRASO — Rotaluz Distribuição
(EMPRESA FICTÍCIA — DADOS SIMULADOS)

Recebe os dados de UMA entrega planejada e devolve:
    * probabilidade estimada de atraso;
    * classificação de risco: Baixo, Médio ou Alto;
    * principais variáveis associadas ao risco;
    * sugestão de ação preventiva.

Níveis de risco (critério definido na validação e conferido no teste — notebook 04):
    Baixo  : probabilidade < 30%  → na validação, ~3% dessas entregas atrasaram
    Médio  : 30% a 70%            → ~22% atrasaram (perto da média da operação)
    Alto   : ≥ 70%                → ~72% atrasaram (a maioria atrasa)

⚠️ O modelo identifica PADRÕES associados ao atraso, não CAUSAS. As ações
sugeridas são hipóteses para a central de controle avaliar.

Exemplo:
    from src.machine_learning.sistema_risco import prever_entrega
    prever_entrega({"distancia_cd_km": 850, "nome_regiao": "Centro-Oeste", ...})
"""

from pathlib import Path

import joblib
import pandas as pd

from src.machine_learning.preparar_dados import VARIAVEIS_CATEGORICAS, VARIAVEIS_NUMERICAS

RAIZ_PROJETO = Path(__file__).resolve().parents[2]
LIMIAR_MEDIO = 0.30
LIMIAR_ALTO = 0.70

NOMES_AMIGAVEIS = {
    "distancia_cd_km": "distância longa até o cliente",
    "sequencia_parada": "parada no fim da rota",
    "entregas_na_rota": "rota com muitas paradas",
    "peso_kg": "carga pesada", "volume_m3": "carga volumosa",
    "taxa_ocupacao_planejada": "ocupação do veículo",
    "tempo_estimado_min": "rota longa (tempo estimado alto)",
    "hora_saida_prevista": "horário de saída",
    "folga_dias_uteis": "pouca ou nenhuma folga até o prazo",
    "hora_fim_janela": "janela de recebimento que fecha cedo",
    "idade_veiculo_anos": "idade do veículo",
    "historico_atraso_regiao": "região com histórico recente de atrasos",
    "nome_regiao": "região de entrega", "nome_cd": "CD de origem",
    "tipo_veiculo": "tipo de veículo", "segmento": "segmento do cliente",
    "dia_semana": "dia da semana", "mes": "mês (sazonalidade)",
}

ACOES = {
    "folga_dias_uteis": "Prazo já vencido ou apertado: avisar o cliente hoje e priorizar a expedição.",
    "sequencia_parada": "Antecipar esta parada na sequência da rota.",
    "hora_fim_janela": "Colocar esta entrega no início da rota ou negociar ampliação da janela com o cliente.",
    "entregas_na_rota": "Dividir a rota ou transferir paradas para outro veículo.",
    "distancia_cd_km": "Antecipar a saída do veículo ou avaliar transportadora parceira para a região.",
    "tempo_estimado_min": "Antecipar a saída do veículo ou rever a sequência das paradas.",
    "historico_atraso_regiao": "Acompanhar em tempo real e alertar o supervisor da região.",
    "nome_regiao": "Acompanhar em tempo real e alertar o supervisor da região.",
    "nome_cd": "Verificar disponibilidade de veículos no CD e priorizar a expedição.",
}
ACAO_PADRAO = "Monitorar a entrega pela central de controle."


def carregar_modelo(caminho: Path = RAIZ_PROJETO / "models" / "modelo_atraso.joblib") -> dict:
    return joblib.load(caminho)


def classificar_risco(probabilidade: float) -> str:
    if probabilidade >= LIMIAR_ALTO:
        return "Alto"
    if probabilidade >= LIMIAR_MEDIO:
        return "Médio"
    return "Baixo"


def explicar(modelo, entrada: pd.DataFrame, referencia: dict, top: int = 3) -> list[tuple[str, float]]:
    """Explicação local: troca UMA variável de cada vez pelo valor de uma entrega
    típica e mede quanto a probabilidade cai. Quanto maior a queda, mais aquela
    variável está "empurrando" o risco para cima nesta entrega."""
    prob_original = modelo.predict_proba(entrada)[0, 1]
    impactos = []
    for variavel in VARIAVEIS_NUMERICAS + VARIAVEIS_CATEGORICAS:
        alterada = entrada.copy()
        alterada[variavel] = referencia[variavel]
        impactos.append((variavel, prob_original - modelo.predict_proba(alterada)[0, 1]))
    impactos = [i for i in impactos if i[1] > 0.01]          # só o que aumenta o risco
    return sorted(impactos, key=lambda i: i[1], reverse=True)[:top]


def prever_entrega(dados: dict, artefato: dict | None = None) -> dict:
    """Recebe as variáveis de planejamento de uma entrega e devolve a previsão completa."""
    artefato = artefato or carregar_modelo()
    modelo, referencia = artefato["modelo"], artefato["referencia"]

    entrada = pd.DataFrame([{**referencia, **dados}])[VARIAVEIS_NUMERICAS + VARIAVEIS_CATEGORICAS]
    probabilidade = float(modelo.predict_proba(entrada)[0, 1])
    risco = classificar_risco(probabilidade)
    fatores = explicar(modelo, entrada, referencia)

    if risco == "Baixo" or not fatores:
        acao = ACAO_PADRAO
    else:
        acao = next((ACOES[v] for v, _ in fatores if v in ACOES), ACAO_PADRAO)

    return {
        "probabilidade_atraso": round(probabilidade, 4),
        "classificacao_risco": risco,
        "principais_fatores": [f"{NOMES_AMIGAVEIS[v]} (+{impacto:.0%})" for v, impacto in fatores],
        "acao_preventiva": acao,
        "modelo": artefato["nome"],
    }


if __name__ == "__main__":
    # Duas entregas planejadas de exemplo, para demonstrar o sistema.
    exemplos = {
        "Entrega em Osasco, 1ª parada, saindo de Cajamar": {
            "distancia_cd_km": 30, "sequencia_parada": 1, "entregas_na_rota": 5,
            "nome_regiao": "Grande São Paulo", "nome_cd": "CD Cajamar", "tipo_veiculo": "VUC",
            "folga_dias_uteis": 0, "hora_fim_janela": 17, "historico_atraso_regiao": 0.07,
        },
        "Entrega em Anápolis, 5ª parada, saindo de Contagem": {
            "distancia_cd_km": 850, "sequencia_parada": 5, "entregas_na_rota": 6,
            "nome_regiao": "Centro-Oeste", "nome_cd": "CD Contagem", "tipo_veiculo": "Truck",
            "folga_dias_uteis": 1, "hora_fim_janela": 12, "historico_atraso_regiao": 0.45,
            "tempo_estimado_min": 2400, "mes": "11",
        },
    }
    artefato = carregar_modelo()
    for titulo, dados in exemplos.items():
        resultado = prever_entrega(dados, artefato)
        print(f"\n📦 {titulo}")
        print(f"   Probabilidade de atraso: {resultado['probabilidade_atraso']:.0%}")
        print(f"   Risco: {resultado['classificacao_risco']}")
        print(f"   Principais fatores: {', '.join(resultado['principais_fatores']) or '—'}")
        print(f"   Ação sugerida: {resultado['acao_preventiva']}")
