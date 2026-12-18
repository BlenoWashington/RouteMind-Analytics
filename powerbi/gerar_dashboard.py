"""Gera o dashboard RouteMind (Power BI, formato PBIR) e os fundos das páginas.

"Dashboard como código": este script escreve as páginas, os visuais, o tema
escuro e as imagens de fundo do relatório. Rode e abra o .pbip no Power BI.

Rotaluz Distribuição — empresa fictícia, dados simulados.
Uso:  python powerbi/gerar_dashboard.py
"""
import json
import math
import shutil
from pathlib import Path

import cairocffi as cairo

PASTA = Path(__file__).resolve().parent
RELATORIO = PASTA / "RouteMind_Analytics.Report"
FUNDOS = PASTA / "fundos"

# ---------------------------------------------------------------- identidade visual (tema escuro)
# Grafite + uma cor só (o verde-azulado do logo). Cinzas para o resto;
# vermelho e âmbar ficam reservados para "ruim" e "atenção".
BG, PAINEL, BORDA = "#15181D", "#1F242B", "#303640"
TEXTO, SUAVE = "#E9ECEF", "#9AA3AE"
ACC, ACC2 = "#00A888", "#3FD3B3"                       # cor da marca e tom claro para rótulos
CINZA, CINZA2, CINZA3 = "#8A93A0", "#5B6470", "#3A414C"
SERIES = [ACC, CINZA, CINZA2, ACC2, "#F5A524"]
BOM, ATENCAO, CRITICO = ACC, "#F5A524", "#E5484D"
AMBAR = "#F2A541"

# ---------------------------------------------------------------- grade da página (1280 x 720)
X0, LARG = 80, 1184                 # área de conteúdo (à direita do menu lateral)
KPI_Y, KPI_H = 68, 100
L1_Y, L1_H = 180, 258               # primeira linha de gráficos
L2_Y, L2_H = 448, 256               # segunda linha de gráficos


def colunas(larguras, y, h):
    """Divide a largura útil em colunas com 10 px de espaço."""
    x, saida = X0, []
    for w in larguras:
        saida.append((x, y, w, h))
        x += w + 10
    return saida


KPIS = [(X0 + i * 199, KPI_Y, 189, KPI_H) for i in range(6)]

# ---------------------------------------------------------------- helpers PBIR
VC = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.6.0/schema.json"
PG = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.0.0/schema.json"
PGS = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json"
E, V, C, P, O = ("logistica vw_entregas", "logistica vw_viagens", "logistica vw_custos_mensais_veiculo",
                 "logistica previsoes_atraso", "logistica ocorrencias")
CAL, CD, REG, M = "logistica calendario", "logistica centros_distribuicao", "logistica regioes", "_Medidas"


def lit(v): return {"expr": {"Literal": {"Value": v}}}
def s(t): return lit("'" + str(t).replace("'", "''") + "'")
def b(x): return lit("true" if x else "false")
def n(x): return lit(f"{x}D")
def cor(h): return {"solid": {"color": s(h)}}
def col(t, c): return {"Column": {"Expression": {"SourceRef": {"Entity": t}}, "Property": c}}
def mea(nome): return {"Measure": {"Expression": {"SourceRef": {"Entity": M}}, "Property": nome}}
def cor_medida(nome): return {"solid": {"color": {"expr": mea(nome)}}}


def proj(campo, rotulo=None):
    k = "Column" if "Column" in campo else "Measure"
    ent, prop = campo[k]["Expression"]["SourceRef"]["Entity"], campo[k]["Property"]
    p = {"field": campo, "queryRef": f"{ent}.{prop}", "nativeQueryRef": prop}
    if rotulo:
        p["displayName"] = rotulo
    return p


MES = col(CAL, "Mês/Ano")
MES_DATA = col(CAL, "Início do Mês")   # 1º dia do mês, para eixo contínuo
ASC = lambda f: [{"field": f, "direction": "Ascending"}]
DESC = lambda f: [{"field": f, "direction": "Descending"}]


def moldura(titulo=None, sub=None, padding=8, tooltip=None, link=None):
    o = {"background": [{"properties": {"show": b(False)}}],
         "border": [{"properties": {"show": b(False)}}],
         "dropShadow": [{"properties": {"show": b(False)}}],
         "padding": [{"properties": {"top": n(padding), "bottom": n(padding), "left": n(12), "right": n(12)}}],
         "title": [{"properties": {"show": b(bool(titulo))}}]}
    if titulo:
        o["title"] = [{"properties": {"show": b(True), "text": s(titulo), "fontSize": n(11), "bold": b(True),
                                       "fontColor": cor(TEXTO)}}]
    if sub:
        o["subTitle"] = [{"properties": {"show": b(True), "text": s(sub), "fontSize": n(9), "fontColor": cor(SUAVE)}}]
    if tooltip:
        o["visualTooltip"] = [{"properties": {"show": b(True), "type": s("Canvas"), "section": s(tooltip)}}]
    if link:
        o["visualLink"] = [{"properties": {"show": b(True), "type": s("PageNavigation"), "navigationSection": s(link)}}]
    return o


class Pagina:
    def __init__(self, nome, titulo, rotulo_menu, icone, largura=1280, altura=720, tooltip=False):
        self.nome, self.titulo, self.rotulo, self.icone = nome, titulo, rotulo_menu, icone
        self.largura, self.altura, self.tooltip = largura, altura, tooltip
        self.visuais, self.paineis, self.z = [], [], 1000

    # ---- base
    def add(self, nome, tipo, pos, query=None, objects=None, moldura_=None, sort=None, painel=True):
        x, y, w, h = pos
        vis = {"visualType": tipo, "visualContainerObjects": moldura_ or moldura(), "drillFilterOtherVisuals": True}
        if query is not None:
            vis["query"] = {"queryState": query}
            if sort:
                vis["query"]["sortDefinition"] = {"sort": sort, "isDefaultSort": False}
        if objects:
            vis["objects"] = objects
        self.z += 10
        self.visuais.append({"$schema": VC, "name": nome,
                             "position": {"x": x, "y": y, "z": self.z, "height": h, "width": w, "tabOrder": self.z},
                             "visual": vis})
        if painel:
            self.paineis.append(pos)

    # ---- filtros (canto superior direito)
    def filtros(self, itens):
        larguras = [w for *_, w in itens]
        x = 1264 - sum(larguras) - 10 * (len(itens) - 1)
        for nome, campo, modo, rotulo, w in itens:
            self.add(nome, "slicer", (x, 12, w, 46), {"Values": {"projections": [proj(campo, rotulo)]}},
                     objects={"data": [{"properties": {"mode": s(modo)}}],
                              "header": [{"properties": {"show": b(True), "fontColor": cor(SUAVE), "textSize": n(7)}}],
                              "items": [{"properties": {"textSize": n(9), "fontColor": cor(TEXTO), "background": cor(PAINEL)}}],
                              "general": [{"properties": {"outlineColor": cor(PAINEL), "outlineWeight": n(0)}}]},
                     moldura_=moldura(padding=1))
            x += w + 10

    # ---- KPI com tendência (valor do último mês, minigráfico e comparação)
    def kpis(self, itens):
        for i, (medida, meta, rotulo, menor_melhor, milhoes) in enumerate(itens):
            q = {"Indicator": {"projections": [proj(mea(medida))]},
                 "TrendLine": {"projections": [dict(proj(MES), active=True)]}}
            if meta:
                q["Goal"] = {"projections": [proj(mea(meta))]}
            ind = {"fontSize": n(20), "fontColor": cor(TEXTO)}
            if milhoes:
                ind.update({"indicatorDisplayUnits": n(1000000), "indicatorPrecision": lit("1L")})
            self.add(f"kpi{i + 1}", "kpi", KPIS[i], q,
                     objects={"indicator": [{"properties": ind}],
                              "trendline": [{"properties": {"show": b(True), "transparency": n(35)}}],
                              "goals": [{"properties": {"showGoal": b(True), "showDistance": b(True),
                                                        "fontSize": n(8)}}],
                              "status": [{"properties": {"direction": s("Negative" if menor_melhor else "Positive"),
                                                         "goodColor": cor(BOM), "neutralColor": cor(ATENCAO),
                                                         "badColor": cor(CRITICO)}}]},
                     moldura_=moldura(rotulo, padding=4))

    # ---- cartão de texto (insights)
    def cartao(self, nome, pos, medida, rotulo, tamanho=13):
        self.add(nome, "card", pos, {"Values": {"projections": [proj(mea(medida), rotulo)]}},
                 objects={"labels": [{"properties": {"fontSize": n(tamanho), "color": cor(TEXTO)}}],
                          "categoryLabels": [{"properties": {"show": b(True), "fontSize": n(9), "color": cor(SUAVE)}}]})

    # ---- gráficos de barras, colunas e linhas
    def grafico(self, nome, tipo, pos, eixo, valores, titulo, sub=None, sort=None, rotulos=True, legenda=False,
                cores=None, cor_por=None, cores_categoria=None, tracejada=None, tooltip=None, y2=None, continuo=False):
        q = {"Category": {"projections": [proj(eixo)]}, "Y": {"projections": [proj(v) for v in valores]}}
        if y2:
            q["Y2"] = {"projections": [proj(v) for v in y2]}
        obj = {"labels": [{"properties": {"show": b(rotulos), "fontSize": n(8), "color": cor(TEXTO)}}],
               "legend": [{"properties": {"show": b(legenda), "position": s("Top"), "fontSize": n(8),
                                          "labelColor": cor(SUAVE)}}],
               "categoryAxis": [{"properties": {"fontSize": n(8), "showAxisTitle": b(False), "labelColor": cor(SUAVE),
                                                "gridlineShow": b(False)}}],
               "valueAxis": [{"properties": {"show": b(not rotulos), "fontSize": n(8), "showAxisTitle": b(False),
                                             "labelColor": cor(SUAVE), "gridlineShow": b(not rotulos),
                                             "gridlineColor": cor(BORDA)}}]}
        if continuo:  # eixo de datas contínuo: todos os meses cabem, sem barra de rolagem
            obj["categoryAxis"][0]["properties"]["axisType"] = s("Scalar")
        pontos = []
        for medida, c in (cores or {}).items():
            pontos.append({"properties": {"fill": cor(c)}, "selector": {"metadata": f"{M}.{medida}"}})
        for valor, c in (cores_categoria or {}).items():
            pontos.append({"properties": {"fill": cor(c)}, "selector": {"data": [{"scopeId": {"Comparison": {
                "ComparisonKind": 0, "Left": eixo, "Right": {"Literal": {"Value": "'" + valor + "'"}}}}}]}})
        if tipo == "lineClusteredColumnComboChart" and cores and not cor_por:
            # no gráfico combinado o Power BI pinta as colunas com a cor PADRÃO do visual
            # (sem seletor), não com a cor da série: repetimos aqui a cor da 1ª medida
            primeira = cores.get(valores[0]["Measure"]["Property"])
            if primeira:
                pontos.append({"properties": {"fill": cor(primeira)}})
        if cor_por:   # cor de cada barra vem de uma medida (semáforo)
            pontos.append({"properties": {"fill": cor_medida(cor_por)},
                           "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}})
        if pontos:
            obj["dataPoint"] = pontos
        if tipo in ("lineChart", "areaChart", "lineClusteredColumnComboChart"):
            obj["lineStyles"] = [{"properties": {"lineChartType": s("smooth"), "strokeWidth": n(3)}}]
        if tipo == "areaChart":
            obj["lineStyles"][0]["properties"]["areaTransparency"] = n(70)
        if tracejada:
            obj.setdefault("lineStyles", []).append({"properties": {"lineStyle": s("dashed"), "strokeWidth": n(2)},
                                                     "selector": {"metadata": f"{M}.{tracejada}"}})
        self.add(nome, tipo, pos, q, obj, moldura(titulo, sub, tooltip=tooltip), sort)

    def tabela(self, nome, pos, campos, titulo, sub=None, sort=None, cor_fundo=None):
        obj = {"columnHeaders": [{"properties": {"fontSize": n(9), "fontColor": cor(SUAVE), "backColor": cor(PAINEL),
                                                 "bold": b(True)}}],
               "values": [{"properties": {"fontSize": n(9), "fontColorPrimary": cor(TEXTO), "fontColorSecondary": cor(TEXTO),
                                          "backColorPrimary": cor(PAINEL), "backColorSecondary": cor("#262C34")}}],
               "total": [{"properties": {"fontColor": cor(TEXTO), "backColor": cor(PAINEL)}}],
               "grid": [{"properties": {"gridHorizontal": b(False), "gridVertical": b(False),
                                        "outlineColor": cor(BORDA)}}]}
        if cor_fundo:   # coluna com semáforo (cor de fundo vinda de medida)
            med, alvo = cor_fundo
            obj["values"].append({"properties": {"backColor": cor_medida(med)},
                                  "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}],
                                               "metadata": f"{M}.{alvo}"}})
        self.add(nome, "tableEx", pos, {"Values": {"projections": [proj(f, r) for f, r in campos]}}, obj,
                 moldura(titulo, sub), sort)

    def salvar(self, pasta_paginas, fundo):
        base = pasta_paginas / self.nome
        (base / "visuals").mkdir(parents=True, exist_ok=True)
        img = {"image": {"name": s(fundo), "url": {"expr": {"ResourcePackageItem": {
            "PackageName": "RegisteredResources", "PackageType": 1, "ItemName": fundo}}}, "scaling": s("Fit")}}
        pagina = {"$schema": PG, "name": self.nome, "displayName": self.titulo, "displayOption": "FitToPage",
                  "height": self.altura, "width": self.largura,
                  "objects": {"background": [{"properties": {"image": img, "transparency": n(0)}}],
                              "outspace": [{"properties": {"color": cor(BG)}}]}}
        if self.tooltip:
            pagina.update({"type": "Tooltip", "visibility": "HiddenInViewMode",
                           "pageBinding": {"name": f"vinculo_{self.nome}", "type": "Tooltip"}})
        (base / "page.json").write_text(json.dumps(pagina, ensure_ascii=False, indent=2), encoding="utf-8")
        for v in self.visuais:
            (base / "visuals" / v["name"]).mkdir(exist_ok=True)
            (base / "visuals" / v["name"] / "visual.json").write_text(
                json.dumps(v, ensure_ascii=False, indent=2), encoding="utf-8")


# ================================================================ PÁGINAS
TT = "ttDetalhe"
TT_META = "ttMeta"
CLI, CORTE = "logistica clientes", "Corte Classe A"
SEMAFORO_RISCO = {"Baixo": BOM, "Médio": ATENCAO, "Alto": CRITICO}

p1 = Pagina("f9bfb15f6dd4a146159c", "Visão Geral da Operação", "Visão\ngeral", "grade")
p2 = Pagina("p2Custos", "Análise de Custos", "Custos", "dinheiro")
p3 = Pagina("p3Desempenho", "Desempenho Operacional", "Operação", "caminhao")
p4 = Pagina("p4Preditiva", "Inteligência Preditiva", "Preditiva", "grafico")
p5 = Pagina("p5Causas", "Causas dos Atrasos (IA)", "Causas\n(IA)", "lupa")
p6 = Pagina("p6CurvaABC", "Curva ABC de Clientes", "Curva\nABC", "abc")
NAV = [p1, p2, p3, p4, p5, p6]

F_PERIODO = ("filtroPeriodo", col(CAL, "data"), "Between", "Período", 232)
F_CD = ("filtroCD", col(CD, "nome_cd"), "Dropdown", "Centro de distribuição", 190)
F_REG = ("filtroRegiao", col(REG, "nome_regiao"), "Dropdown", "Região", 170)

# ---- Página 1 · Visão geral
p1.filtros([F_PERIODO, F_CD, F_REG])
p1.kpis([("Total Entregas", "Total Entregas · Mês Anterior", "Entregas · último mês", False, False),
         ("OTD %", "Meta OTD", "OTD vs meta de 90%", False, False),
         ("OTIF %", "Meta OTIF", "OTIF vs meta de 90%", False, False),
         ("Taxa de Atraso %", "Taxa de Atraso % · Mês Anterior", "Taxa de atraso", True, False),
         ("Lead Time Médio (h)", "Lead Time Médio (h) · Mês Anterior", "Lead time médio (h)", True, False),
         ("Custo Logístico Total", "Custo Logístico Total · Mês Anterior", "Custo logístico", True, True)])
a, bb = colunas([760, 414], L1_Y, L1_H)
p1.grafico("evolucaoServico", "lineChart", a, MES, [mea("OTD %"), mea("OTIF %"), mea("Meta OTD")],
           "Nível de serviço mês a mês", "OTD e OTIF ficam abaixo da meta de 90% (linha tracejada)",
           sort=ASC(MES), rotulos=False, legenda=True,
           cores={"OTD %": ACC, "OTIF %": CINZA2, "Meta OTD": SUAVE}, tracejada="Meta OTD", tooltip=TT_META)
p1.grafico("volumeMensal", "areaChart", bb, MES_DATA, [mea("Total Entregas")], "Volume de entregas",
           "Entregas por mês no período filtrado", sort=ASC(MES_DATA), rotulos=False, cores={"Total Entregas": ACC},
           continuo=True)
a, bb, c = colunas([388, 388, 388], L2_Y, L2_H)
p1.grafico("otdPorRegiao", "clusteredBarChart", a, col(REG, "nome_regiao"), [mea("OTD %")],
           "OTD por região", "Minas Gerais é o ponto crítico", sort=ASC(mea("OTD %")), cor_por="Cor OTD", tooltip=TT)
p1.grafico("otdPorCD", "clusteredColumnChart", bb, col(CD, "nome_cd"), [mea("OTD %")],
           "OTD por centro de distribuição", "Contagem puxa o resultado para baixo",
           sort=DESC(mea("OTD %")), cor_por="Cor OTD", tooltip=TT)
p1.grafico("volumeServico", "lineClusteredColumnComboChart", c, MES_DATA, [mea("Total Entregas")],
           "Volume × nível de serviço", "Colunas = entregas · linha = OTD", sort=ASC(MES_DATA), rotulos=False,
           legenda=True, y2=[mea("OTD %")], cores={"Total Entregas": CINZA2, "OTD %": ACC}, continuo=True)

# ---- Página 2 · Custos
p2.filtros([F_PERIODO, F_CD])
p2.kpis([("Custo Logístico Total", "Custo Logístico Total · Mês Anterior", "Custo total · último mês", True, True),
         ("Custo por Entrega", "Custo por Entrega · Mês Anterior", "Custo por entrega", True, False),
         ("Custo por Km", "Custo por Km · Mês Anterior", "Custo por km", True, False),
         ("Custo Variável", "Custo Variável · Mês Anterior", "Custo variável", True, True),
         ("Custo Fixo", "Custo Fixo · Mês Anterior", "Custo fixo", True, False),
         ("Depreciação", "Depreciação · Mês Anterior", "Depreciação", True, False)])
a, bb = colunas([760, 414], L1_Y, L1_H)
p2.grafico("custosMensais", "columnChart", a, MES, [mea("Custo Variável"), mea("Custo Fixo"), mea("Depreciação")],
           "Composição mensal dos custos", "Picos de janeiro vêm do IPVA, não da operação",
           sort=ASC(MES), rotulos=False, legenda=True,
           cores={"Custo Variável": ACC, "Custo Fixo": CINZA2, "Depreciação": CINZA})
p2.add("composicaoCustos", "donutChart", bb, {"Y": {"projections": [proj(mea("Custo Variável")), proj(mea("Custo Fixo")),
                                                                     proj(mea("Depreciação"))]}},
       objects={"labels": [{"properties": {"show": b(True), "color": cor(TEXTO), "fontSize": n(9),
                                           "labelStyle": s("Category, percent of total")}}],
                "legend": [{"properties": {"show": b(False)}}],
                "dataPoint": [{"properties": {"fill": cor(SERIES[0])}, "selector": {"metadata": f"{M}.Custo Variável"}},
                              {"properties": {"fill": cor(CINZA2)}, "selector": {"metadata": f"{M}.Custo Fixo"}},
                              {"properties": {"fill": cor(CINZA)}, "selector": {"metadata": f"{M}.Depreciação"}}]},
       moldura_=moldura("Para onde vai o dinheiro", "Participação de cada tipo de custo"))
a, bb, c = colunas([388, 388, 388], L2_Y, L2_H)
p2.grafico("custoKmTipo", "clusteredBarChart", a, col(V, "tipo_veiculo"), [mea("Custo Variável por Km (viagens)")],
           "Custo variável por km", "Por tipo de veículo", sort=DESC(mea("Custo Variável por Km (viagens)")),
           cores={"Custo Variável por Km (viagens)": ACC})
p2.grafico("custoEntregaCD", "clusteredBarChart", bb, col(CD, "nome_cd"), [mea("Custo por Entrega")],
           "Custo por entrega", "Contagem custa 2,5× Cajamar por entrega", sort=DESC(mea("Custo por Entrega")),
           cores={"Custo por Entrega": ACC}, tooltip=TT)
p2.tabela("custosVeiculo", c, [(col(C, "placa"), "Placa"), (col(C, "tipo_veiculo"), "Tipo"),
                               (mea("Km Rodados"), "Km"), (mea("Custo por Km"), "R$/km")],
          "Veículos mais caros por km", sort=DESC(mea("Custo por Km")))

# ---- Página 3 · Operação
p3.filtros([F_PERIODO, F_CD, F_REG])
p3.kpis([("Total Viagens", "Total Viagens · Mês Anterior", "Viagens · último mês", False, False),
         ("Entregas por Viagem", "Entregas por Viagem · Mês Anterior", "Entregas por viagem", False, False),
         ("Taxa de Ocupação %", "Taxa de Ocupação % · Mês Anterior", "Ocupação da frota", False, False),
         ("Taxa de Ocorrências %", "Taxa de Ocorrências % · Mês Anterior", "Taxa de ocorrências", True, False),
         ("Tempo Médio de Transporte (h)", "Tempo Médio de Transporte (h) · Mês Anterior", "Tempo de transporte (h)", True, False),
         ("Índice de Sucesso %", "Índice de Sucesso % · Mês Anterior", "Sucesso na 1ª tentativa", False, False)])
a, bb, c = colunas([388, 388, 388], L1_Y, L1_H)
p3.grafico("ocorrencias", "clusteredBarChart", a, col(O, "tipo_ocorrencia"), [mea("Total Ocorrências")],
           "Ocorrências logísticas", "Janela de recebimento lidera de longe", sort=DESC(mea("Total Ocorrências")),
           cores={"Total Ocorrências": ACC})
p3.grafico("ocupacaoTipo", "clusteredColumnChart", bb, col(V, "tipo_veiculo"), [mea("Taxa de Ocupação %")],
           "Ocupação por tipo de veículo", "Carretas rodam com 22% da capacidade",
           sort=DESC(mea("Taxa de Ocupação %")), cor_por="Cor Ocupação")
p3.grafico("produtividadeTipo", "clusteredColumnChart", c, col(V, "tipo_veiculo"), [mea("Entregas por Veículo")],
           "Entregas por veículo", "Produtividade por tipo de veículo", sort=DESC(mea("Entregas por Veículo")),
           cores={"Entregas por Veículo": CINZA2})
a, bb = colunas([760, 414], L2_Y, L2_H)
p3.tabela("desempenhoCDs", a,
          [(col(CD, "nome_cd"), "Centro de distribuição"), (mea("Total Entregas"), "Entregas"), (mea("OTD %"), "OTD"),
           (mea("OTIF %"), "OTIF"), (mea("Taxa de Ocorrências %"), "Ocorrências"), (mea("Lead Time Médio (h)"), "Lead time (h)"),
           (mea("Custo por Entrega"), "R$/entrega")],
          "Comparativo dos CDs", "OTD com semáforo: verde ≥ 85% · âmbar 70–85% · vermelho < 70%",
          sort=ASC(mea("OTD %")), cor_fundo=("Cor OTD", "OTD %"))
p3.grafico("entregasRegiao", "clusteredBarChart", bb, col(REG, "nome_regiao"), [mea("Total Entregas")],
           "Entregas por região", "Grande SP concentra o volume", sort=DESC(mea("Total Entregas")),
           cores={"Total Entregas": CINZA2}, tooltip=TT)

# ---- Página 4 · Preditiva
p4.filtros([F_PERIODO, ("filtroCD", col(CD, "nome_cd"), "Dropdown", "Centro de distribuição", 170),
            ("filtroRegiao", col(REG, "nome_regiao"), "Dropdown", "Região", 150),
            ("filtroRisco", col(P, "classe_risco"), "Dropdown", "Nível de risco", 130)])
p4.kpis([("Entregas Analisadas", "Entregas Analisadas · Mês Anterior", "Entregas analisadas", False, False),
         ("Entregas Alto Risco", "Entregas Alto Risco · Mês Anterior", "Alertas de risco alto", True, False),
         ("% Alto Risco", "% Alto Risco · Mês Anterior", "% em risco alto", True, False),
         ("Probabilidade Média de Atraso", "Probabilidade Média de Atraso · Mês Anterior", "Probabilidade média", True, False),
         ("Recall do Modelo", "Recall do Modelo · Mês Anterior", "Recall (atrasos avisados)", False, False),
         ("Precisão do Modelo", "Precisão do Modelo · Mês Anterior", "Precisão dos alertas", False, False)])
a, bb, c = colunas([388, 388, 388], L1_Y, L1_H)
p4.grafico("distribuicaoRisco", "clusteredColumnChart", a, col(P, "classe_risco"), [mea("Entregas Analisadas")],
           "Entregas por nível de risco", "Classificação do modelo", sort=DESC(mea("Entregas Analisadas")),
           cores_categoria=SEMAFORO_RISCO)
p4.grafico("previstoRealizado", "clusteredColumnChart", bb, col(P, "classe_risco"), [mea("Taxa Real de Atraso")],
           "O modelo acerta?", "No risco alto, 72% atrasaram de verdade", sort=ASC(mea("Taxa Real de Atraso")),
           cores_categoria=SEMAFORO_RISCO)
p4.grafico("regioesCriticas", "clusteredBarChart", c, col(REG, "nome_regiao"), [mea("% Alto Risco")],
           "Regiões críticas", "Parte das entregas com risco alto", sort=DESC(mea("% Alto Risco")),
           cor_por="Cor Risco", tooltip=TT)
a, bb = colunas([580, 594], L2_Y, L2_H)
p4.grafico("atrasosMes", "lineChart", a, MES, [mea("Atrasos Previstos"), mea("Atrasos Reais")],
           "Previsto × real, mês a mês", "O modelo antecipa a tendência dos atrasos", sort=ASC(MES), rotulos=False,
           legenda=True, cores={"Atrasos Previstos": CINZA, "Atrasos Reais": ACC}, tracejada="Atrasos Previstos")
p4.tabela("prioridades", bb, [(col(P, "id_entrega"), "Entrega"), (col(E, "nome_regiao"), "Região"),
                              (col(E, "nome_cd"), "CD"), (col(P, "probabilidade_atraso"), "Prob. atraso"),
                              (col(P, "classe_risco"), "Risco"), (col(P, "status_real"), "Resultado")],
          "Fila de prioridades", "Entregas com maior probabilidade de atraso", sort=DESC(col(P, "probabilidade_atraso")))

# ---- Página 5 · Causas (IA)
p5.filtros([F_PERIODO, F_CD, F_REG])
p5.kpis([("Entregas Atrasadas", "Entregas Atrasadas · Mês Anterior", "Entregas atrasadas", True, False),
         ("Taxa de Atraso %", "Taxa de Atraso % · Mês Anterior", "Taxa de atraso", True, False)])
for i, (medida, rot) in enumerate([("Custo dos Atrasos (estimado)", "Custo das entregas atrasadas (estimado)"),
                                   ("Pior CD (OTD)", "CD com pior OTD"),
                                   ("Pior Região (OTD)", "Região com pior OTD"),
                                   ("Principal Ocorrência", "Ocorrência mais frequente")]):
    p5.cartao(f"insight{i + 1}", KPIS[i + 2], medida, rot, 15 if i == 0 else 12)
a, bb = colunas([640, 534], L1_Y, L2_Y + L2_H - L1_Y)
explicar = [col(CD, "nome_cd"), col(REG, "nome_regiao"), col(E, "segmento"), col(E, "Faixa de Distância"),
            col(E, "Posição na Rota"), col(E, "Dia da Semana")]
p5.add("influenciadores", "keyDriversVisual", a,
       {"Target": {"projections": [proj(col(E, "Situação"))]},
        "ExplainBy": {"projections": [proj(f) for f in explicar]}},
       objects={"keyInfluencersVisual": [{"properties": {"canvasColor": cor(PAINEL), "primaryColor": cor(SERIES[0]),
                                                         "secondaryColor": cor(BORDA), "fontColor": cor(TEXTO),
                                                         "primaryFontColor": cor(TEXTO), "secondaryFontColor": cor(SUAVE)}}]},
       moldura_=moldura("O que aumenta a chance de atraso?", "IA do Power BI · escolha 'Atrasada' na caixa"))
p5.add("arvore", "decompositionTreeVisual", bb,
       {"Analyze": {"projections": [proj(mea("Entregas Atrasadas"))]},
        "ExplainBy": {"projections": [proj(f) for f in explicar]}},
       objects={"levelHeader": [{"properties": {"levelTitleFontColor": cor(TEXTO), "levelSubtitleFontColor": cor(SUAVE),
                                                "levelHeaderBackgroundColor": cor(PAINEL)}}],
                "dataLabels": [{"properties": {"dataLabelFontColor": cor(TEXTO)}}],
                "categoryLabels": [{"properties": {"categoryLabelFontColor": cor(TEXTO)}}],
                "dataBars": [{"properties": {"dataBarColor": cor(ACC), "dataBarBackgroundColor": cor(BORDA)}}]},
       moldura_=moldura("Árvore dos atrasos", "Clique no + para abrir por CD, região, distância…"))


# ---- Página 6 · Curva ABC (Pareto) de clientes
p6.add("filtroCorte", "slicer", (1064, 12, 200, 46),
       {"Values": {"projections": [proj(col(CORTE, "Corte A"), "Corte da classe A")]}},
       objects={"data": [{"properties": {"mode": s("Dropdown")}}],
                # corte padrão de 80% (regra clássica de Pareto) já selecionado ao abrir
                "general": [{"properties": {"filter": {"filter": {
                    "Version": 2, "From": [{"Name": "c", "Entity": "Corte Classe A", "Type": 0}],
                    "Where": [{"Condition": {"In": {
                        "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "c"}}, "Property": "Corte A"}}],
                        "Values": [[{"Literal": {"Value": "0.8D"}}]]}}}]}}}}],
                "selection": [{"properties": {"singleSelect": b(True), "strictSingleSelect": b(True)}}],
                "header": [{"properties": {"show": b(True), "fontColor": cor(SUAVE), "textSize": n(7)}}],
                "items": [{"properties": {"textSize": n(9), "fontColor": cor(TEXTO), "background": cor(PAINEL)}}]},
       moldura_=moldura(padding=1))
p6.cartao("resumoPareto", (X0, KPI_Y, 318, KPI_H), "Resumo Pareto", "Concentração da carteira (volume em caixas)", 13)
for k, (x, w, titulo) in zip("ABC", [(408, 280, "Classe A: clientes estratégicos"),
                                      (696, 280, "Classe B: intermediários"),
                                      (984, 280, "Classe C: cauda longa")]):
    p6.add(f"classe{k}", "multiRowCard", (x, KPI_Y, w, KPI_H),
           {"Values": {"projections": [proj(mea(f"Clientes Classe {k}"), "Clientes"),
                                       proj(mea(f"% Volume Classe {k}"), "do volume")]}},
           objects={"dataLabels": [{"properties": {"fontSize": n(16), "color": cor(ACC2 if k == "A" else TEXTO)}}],
                    "categoryLabels": [{"properties": {"fontSize": n(8), "color": cor(SUAVE)}}],
                    "card": [{"properties": {"outline": s("None"), "barShow": b(False),
                                             "cardBackground": cor(PAINEL)}}]},
           moldura_=moldura(titulo, padding=4))
a, bb = colunas([760, 414], L1_Y, L1_H)
FAIXA = col(CLI, "Faixa da Carteira")
p6.grafico("curvaABC", "lineClusteredColumnComboChart", a, FAIXA, [mea("Caixas da Faixa")],
           "Curva ABC da carteira", "Colunas: volume de cada 5% dos clientes. Linha: volume acumulado",
           sort=ASC(FAIXA), rotulos=False, legenda=True, y2=[mea("Curva ABC"), mea("Linha de Corte")],
           cor_por="Cor Faixa ABC", cores={"Curva ABC": TEXTO, "Linha de Corte": AMBAR}, tracejada="Linha de Corte")
p6.grafico("paretoOcorrencias", "lineClusteredColumnComboChart", bb, col(O, "tipo_ocorrencia"),
           [mea("Total Ocorrências")], "Pareto das ocorrências", "Poucos tipos explicam a maioria dos problemas",
           sort=DESC(mea("Total Ocorrências")), rotulos=False, y2=[mea("% Acumulado Ocorrências")],
           cores={"Total Ocorrências": ACC, "% Acumulado Ocorrências": TEXTO})
p6.tabela("tabelaClientes", (X0, L2_Y, LARG, L2_H),
          [(col(CLI, "nome_fantasia"), "Cliente"), (col(CLI, "segmento"), "Segmento"), (col(CLI, "cidade"), "Cidade"),
           (col(CLI, "uf"), "UF"), (col(CLI, "Caixas"), "Caixas"), (col(CLI, "% Acumulado"), "% acumulado"),
           (mea("Classe ABC"), "Classe"), (mea("OTD %"), "OTD")],
          "Clientes por volume", "Ordenados do maior para o menor; a classe muda conforme o corte escolhido",
          sort=DESC(col(CLI, "Caixas")), cor_fundo=("Cor Classe ABC", "Classe ABC"))

# ---- Página de dica (tooltip) — aparece ao passar o mouse em regiões e CDs
tt = Pagina(TT, "Dica · Detalhe", "", "", largura=320, altura=240, tooltip=True)
pos = [(8, 8, 148, 70), (164, 8, 148, 70), (8, 82, 148, 70), (164, 82, 148, 70)]
for i, (med, rot) in enumerate([("OTD %", "OTD"), ("Total Entregas", "Entregas"),
                                ("Lead Time Médio (h)", "Lead time (h)"), ("% Alto Risco", "% risco alto")]):
    tt.add(f"tt{i}", "card", pos[i], {"Values": {"projections": [proj(mea(med), rot)]}},
           objects={"labels": [{"properties": {"fontSize": n(16), "color": cor(TEXTO)}}],
                    "categoryLabels": [{"properties": {"show": b(True), "fontSize": n(8), "color": cor(SUAVE)}}]},
           moldura_=moldura(padding=2))
tt.grafico("ttTendencia", "lineChart", (8, 156, 304, 78), MES, [mea("OTD %")], None, sort=ASC(MES), rotulos=False,
           cores={"OTD %": SERIES[0]})


# ---- Dica com velocímetro de meta (no gráfico de nível de serviço)
ttm = Pagina(TT_META, "Dica · Meta", "", "", largura=320, altura=200, tooltip=True)
for i, (med, rot, tam, pos) in enumerate([("Mês Selecionado", "Mês", 14, (8, 8, 136, 56)),
                                         ("Total Entregas", "Entregas", 16, (8, 68, 136, 60)),
                                         ("OTD %", "OTD", 16, (8, 132, 136, 60))]):
    ttm.add(f"ttm{i}", "card", pos, {"Values": {"projections": [proj(mea(med), rot)]}},
            objects={"labels": [{"properties": {"fontSize": n(tam), "color": cor(TEXTO)}}],
                     "categoryLabels": [{"properties": {"show": b(True), "fontSize": n(8), "color": cor(SUAVE)}}]},
            moldura_=moldura(padding=2))
ttm.add("velocimetro", "gauge", (148, 8, 166, 184),
        {"Y": {"projections": [proj(mea("OTD %"))]}, "MaxValue": {"projections": [proj(mea("Máximo 100%"))]},
         "TargetValue": {"projections": [proj(mea("Meta OTD"))]}},
        objects={"dataPoint": [{"properties": {"fill": cor(ACC), "target": cor(AMBAR)}}],
                 "calloutValue": [{"properties": {"color": cor(TEXTO), "fontSize": n(16)}}],
                 "labels": [{"properties": {"color": cor(SUAVE), "fontSize": n(7)}}],
                 "target": [{"properties": {"color": cor(AMBAR)}}]},
        moldura_=moldura("OTD vs meta", padding=2))

# ---- Menu lateral (botões de navegação em todas as páginas)
NAV_Y = [80 + i * 70 for i in range(len(NAV))]
for pg in NAV:
    for i, destino in enumerate(NAV):
        if destino is pg:
            continue
        pg.add(f"nav{i + 1}", "actionButton", (4, NAV_Y[i], 56, 64), None,
               objects={"icon": [{"properties": {"show": b(False)}}],
                        "outline": [{"properties": {"show": b(False)}}],
                        "fill": [{"properties": {"show": b(True), "fillColor": cor("#FFFFFF"), "transparency": n(100)},
                                  "selector": {"id": "default"}},
                                 {"properties": {"show": b(True), "fillColor": cor("#FFFFFF"), "transparency": n(88)},
                                  "selector": {"id": "hover"}}]},
               moldura_=moldura(padding=0, link=destino.nome), painel=False)


# ================================================================ FUNDOS (cairo)
def rgb(h, a=1.0):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (a,)


def arred(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def texto(ctx, x, y, t, tam, c, negrito=False, centro=False):
    ctx.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if negrito else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(tam)
    if centro:
        x -= ctx.text_extents(t)[4] / 2
    ctx.move_to(x, y)
    ctx.set_source_rgba(*rgb(c))
    ctx.show_text(t)


def icone(ctx, tipo, cx, cy, c):
    ctx.new_path()
    ctx.set_source_rgba(*rgb(c))
    ctx.set_line_width(1.8)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    if tipo == "grade":
        for dx in (-7, 2):
            for dy in (-7, 2):
                arred(ctx, cx + dx, cy + dy, 6, 6, 1.5)
                ctx.fill()
    elif tipo == "dinheiro":
        texto(ctx, cx, cy + 5, "R$", 13, c, True, centro=True)
    elif tipo == "caminhao":
        arred(ctx, cx - 10, cy - 6, 12, 10, 1.5)
        ctx.stroke()
        ctx.move_to(cx + 2, cy - 2); ctx.line_to(cx + 7, cy - 2); ctx.line_to(cx + 10, cy + 1); ctx.line_to(cx + 10, cy + 4)
        ctx.line_to(cx + 2, cy + 4); ctx.stroke()
        for wx in (cx - 6, cx + 6):
            ctx.arc(wx, cy + 6, 2.3, 0, 2 * math.pi); ctx.fill()
    elif tipo == "grafico":
        pts = [(-9, 6), (-3, 0), (2, 3), (9, -6)]
        ctx.move_to(cx + pts[0][0], cy + pts[0][1])
        for px, py in pts[1:]:
            ctx.line_to(cx + px, cy + py)
        ctx.stroke()
        ctx.set_source_rgba(*rgb(AMBAR)); ctx.arc(cx + 9, cy - 6, 2.6, 0, 2 * math.pi); ctx.fill()
    elif tipo == "abc":
        for k, hh in enumerate((13, 8, 4)):
            arred(ctx, cx - 9 + k * 6.5, cy + 6 - hh, 5, hh, 1.2); ctx.fill()
        ctx.move_to(cx - 9, cy - 3); ctx.curve_to(cx - 3, cy - 9, cx + 3, cy - 9, cx + 9, cy - 9); ctx.stroke()
    elif tipo == "lupa":
        ctx.arc(cx - 2, cy - 2, 6, 0, 2 * math.pi); ctx.stroke()
        ctx.move_to(cx + 2.5, cy + 2.5); ctx.line_to(cx + 8, cy + 8); ctx.stroke()


def simbolo(ctx, x, y, t):
    """Marca RouteMind: uma rota em S ligando a origem (anel) ao destino (ponto âmbar)."""
    arred(ctx, x, y, t, t, t * 0.26)
    g = cairo.LinearGradient(x, y, x + t, y + t)
    g.add_color_stop_rgba(0, *rgb("#14C29E")); g.add_color_stop_rgba(1, *rgb("#00796A"))
    ctx.set_source(g); ctx.fill()
    ctx.new_path()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_width(t * 0.085)
    x0, y0, x1, y1 = x + 0.25 * t, y + 0.73 * t, x + 0.74 * t, y + 0.29 * t
    ctx.move_to(x0, y0)
    ctx.curve_to(x + 0.66 * t, y + 0.76 * t, x + 0.34 * t, y + 0.26 * t, x1, y1)
    ctx.set_source_rgba(*rgb("#FFFFFF")); ctx.stroke()
    ctx.arc(x0, y0, t * 0.085, 0, 2 * math.pi); ctx.set_source_rgba(*rgb("#00796A")); ctx.fill_preserve()
    ctx.set_line_width(t * 0.05); ctx.set_source_rgba(*rgb("#FFFFFF")); ctx.stroke()
    ctx.arc(x1, y1, t * 0.11, 0, 2 * math.pi); ctx.set_source_rgba(*rgb(AMBAR)); ctx.fill_preserve()
    ctx.set_line_width(t * 0.045); ctx.set_source_rgba(*rgb("#FFFFFF")); ctx.stroke()


def textura_rotas(ctx, w, h, semente=7):
    """Malha de estradas bem apagada no fundo, para lembrar um mapa logístico."""
    import random
    rnd = random.Random(semente)
    ctx.set_line_width(1)
    for _ in range(26):
        x, y = rnd.uniform(-100, w), rnd.uniform(-100, h)
        ctx.move_to(x, y)
        for _ in range(4):
            ctx.curve_to(x + rnd.uniform(40, 160), y + rnd.uniform(-90, 90), x + rnd.uniform(120, 260),
                         y + rnd.uniform(-90, 90), x + rnd.uniform(200, 340), y + rnd.uniform(-60, 60))
            x, y = ctx.get_current_point()
        ctx.set_source_rgba(1, 1, 1, 0.028); ctx.stroke()
    for _ in range(40):   # "cidades" da malha
        ctx.arc(rnd.uniform(0, w), rnd.uniform(0, h), 1.6, 0, 2 * math.pi)
        ctx.set_source_rgba(*rgb(ACC, 0.10)); ctx.fill()


def painel(ctx, x, y, w, h, r=12):
    """Cartão de vidro: grafite quase opaco, brilho fino no topo e borda clara sutil."""
    arred(ctx, x, y, w, h, r)
    ctx.set_source_rgba(*rgb(PAINEL, 0.94)); ctx.fill_preserve()
    brilho = cairo.LinearGradient(0, y, 0, y + 48)
    brilho.add_color_stop_rgba(0, 1, 1, 1, 0.045); brilho.add_color_stop_rgba(1, 1, 1, 1, 0)
    ctx.set_source(brilho); ctx.fill_preserve()
    ctx.set_source_rgba(1, 1, 1, 0.07); ctx.set_line_width(1); ctx.stroke()


def desenhar_fundo(pg, arquivo):
    sup = cairo.ImageSurface(cairo.FORMAT_ARGB32, pg.largura, pg.altura)
    ctx = cairo.Context(sup)
    W, H = pg.largura, pg.altura
    if pg.tooltip:
        arred(ctx, 0, 0, W, H, 10); ctx.set_source_rgba(*rgb(PAINEL)); ctx.fill()
        ctx.rectangle(0, 0, W, 3); ctx.set_source_rgba(*rgb(ACC)); ctx.fill()
        FUNDOS.mkdir(exist_ok=True); sup.write_to_png(str(FUNDOS / arquivo)); return FUNDOS / arquivo
    fundo = cairo.LinearGradient(0, 0, 0, H)
    fundo.add_color_stop_rgba(0, *rgb("#1A1E24")); fundo.add_color_stop_rgba(1, *rgb(BG))
    ctx.rectangle(0, 0, W, H); ctx.set_source(fundo); ctx.fill()
    brilho = cairo.RadialGradient(1150, -60, 0, 1150, -60, 560)
    brilho.add_color_stop_rgba(0, *rgb(ACC, 0.13)); brilho.add_color_stop_rgba(1, *rgb(ACC, 0))
    ctx.rectangle(0, 0, W, H); ctx.set_source(brilho); ctx.fill()
    textura_rotas(ctx, W, H)
    # menu lateral
    ctx.rectangle(0, 0, 64, H); ctx.set_source_rgba(*rgb("#111418", 0.96)); ctx.fill()
    ctx.rectangle(63, 0, 1, H); ctx.set_source_rgba(1, 1, 1, 0.06); ctx.fill()
    simbolo(ctx, 13, 16, 38)
    for i, item in enumerate(NAV):
        y = NAV_Y[i]
        ativo = item is pg
        if ativo:
            arred(ctx, 6, y, 52, 62, 10); ctx.set_source_rgba(*rgb(ACC, 0.14)); ctx.fill()
            arred(ctx, 0, y + 14, 3, 34, 1.5); ctx.set_source_rgba(*rgb(ACC)); ctx.fill()
        icone(ctx, item.icone, 32, y + 22, ACC2 if ativo else SUAVE)
        for j, linha in enumerate(item.rotulo.split("\n")):
            texto(ctx, 32, y + 45 + j * 10, linha, 8.5, TEXTO if ativo else SUAVE, ativo, centro=True)
    # cabeçalho
    texto(ctx, X0, 34, pg.titulo, 21, TEXTO, True)
    texto(ctx, X0, 53, "Rotaluz Distribuição, empresa fictícia com dados simulados", 9.5, SUAVE)
    for v in pg.visuais:
        if v["visual"]["visualType"] == "slicer":
            p = v["position"]
            painel(ctx, p["x"], p["y"], p["width"], p["height"], 8)
    for (x, y, w, h) in pg.paineis:
        if any(v["visual"]["visualType"] == "slicer" and v["position"]["x"] == x and v["position"]["y"] == y
               for v in pg.visuais):
            continue
        painel(ctx, x, y, w, h)
    FUNDOS.mkdir(exist_ok=True)
    sup.write_to_png(str(FUNDOS / arquivo))
    return FUNDOS / arquivo


def gerar_logo(pasta):
    """Exporta o logo: símbolo sozinho e a versão horizontal com o nome."""
    pasta.mkdir(parents=True, exist_ok=True)
    sup = cairo.ImageSurface(cairo.FORMAT_ARGB32, 512, 512)
    simbolo(cairo.Context(sup), 16, 16, 480)
    sup.write_to_png(str(pasta / "logo_routemind_simbolo.png"))
    sup = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1200, 300)
    ctx = cairo.Context(sup)
    arred(ctx, 0, 0, 1200, 300, 36); ctx.set_source_rgba(*rgb("#15181D")); ctx.fill()
    simbolo(ctx, 60, 60, 180)
    texto(ctx, 290, 168, "Route", 104, TEXTO, True)
    ctx.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(104)
    largura = ctx.text_extents("Route")[4]
    texto(ctx, 290 + largura + 4, 168, "Mind", 104, ACC2, False)
    texto(ctx, 294, 226, "Inteligência logística e análise preditiva", 30, SUAVE)
    sup.write_to_png(str(pasta / "logo_routemind.png"))


# ================================================================ TEMA
TEMA = {
    "name": "RouteMind Grafite",
    "dataColors": SERIES + [CINZA3, CRITICO],
    "background": PAINEL, "foreground": TEXTO, "tableAccent": SERIES[0],
    "good": BOM, "neutral": ATENCAO, "bad": CRITICO,
    "maximum": ACC, "center": CINZA2, "minimum": CINZA3,
    "textClasses": {
        "callout": {"fontSize": 22, "fontFace": "Segoe UI Semibold", "color": TEXTO},
        "title": {"fontSize": 11, "fontFace": "Segoe UI Semibold", "color": TEXTO},
        "header": {"fontSize": 10, "fontFace": "Segoe UI Semibold", "color": TEXTO},
        "label": {"fontSize": 9, "fontFace": "Segoe UI", "color": SUAVE}},
    "visualStyles": {
        "*": {"*": {
            "background": [{"show": False}], "border": [{"show": False}], "dropShadow": [{"show": False}],
            "title": [{"fontColor": {"solid": {"color": TEXTO}}}],
            "categoryAxis": [{"labelColor": {"solid": {"color": SUAVE}}}],
            "valueAxis": [{"labelColor": {"solid": {"color": SUAVE}}, "gridlineColor": {"solid": {"color": BORDA}}}],
            "legend": [{"labelColor": {"solid": {"color": SUAVE}}}],
            "visualTooltip": [{"background": {"solid": {"color": PAINEL}}, "titleFontColor": {"solid": {"color": SUAVE}},
                               "valueFontColor": {"solid": {"color": TEXTO}}}]}},
        "page": {"*": {"outspace": [{"color": {"solid": {"color": BG}}}]}},
        "slicer": {"*": {"items": [{"fontColor": {"solid": {"color": TEXTO}}, "background": {"solid": {"color": PAINEL}}}],
                         "header": [{"fontColor": {"solid": {"color": SUAVE}}}],
                         "date": [{"fontColor": {"solid": {"color": TEXTO}}, "background": {"solid": {"color": PAINEL}}}],
                         "numericInputStyle": [{"fontColor": {"solid": {"color": TEXTO}},
                                                "background": {"solid": {"color": PAINEL}}}]}},
        "tableEx": {"*": {"columnHeaders": [{"fontColor": {"solid": {"color": SUAVE}}, "backColor": {"solid": {"color": PAINEL}}}],
                          "values": [{"fontColorPrimary": {"solid": {"color": TEXTO}}, "backColorPrimary": {"solid": {"color": PAINEL}},
                                      "fontColorSecondary": {"solid": {"color": TEXTO}},
                                      "backColorSecondary": {"solid": {"color": "#262C34"}}}]}},
        "kpi": {"*": {"indicator": [{"fontColor": {"solid": {"color": TEXTO}}}]}},
    },
}


# ================================================================ GRAVAÇÃO
def gerar(destino=RELATORIO):
    paginas_dir = destino / "definition" / "pages"
    recursos = destino / "StaticResources" / "RegisteredResources"
    recursos.mkdir(parents=True, exist_ok=True)
    itens = [{"name": "tema_routemind_dark.json", "path": "tema_routemind_dark.json", "type": "CustomTheme"}]
    (recursos / "tema_routemind_dark.json").write_text(json.dumps(TEMA, ensure_ascii=False, indent=2), encoding="utf-8")
    todas = NAV + [tt, ttm]
    for i, pg in enumerate(todas, start=1):
        arquivo = f"fundo_pagina_{i}.png" if pg in NAV else f"fundo_{pg.nome}.png"
        shutil.copy(desenhar_fundo(pg, arquivo), recursos / arquivo)
        itens.append({"name": arquivo, "path": arquivo, "type": "Image"})
        pg.salvar(paginas_dir, arquivo)
    (paginas_dir / "pages.json").write_text(json.dumps(
        {"$schema": PGS, "pageOrder": [pg.nome for pg in todas], "activePageName": p1.nome},
        ensure_ascii=False, indent=2), encoding="utf-8")
    rel = json.loads((destino / "definition" / "report.json").read_text(encoding="utf-8"))
    rel["themeCollection"]["customTheme"] = {"name": "tema_routemind_dark.json",
                                             "reportVersionAtImport": rel["themeCollection"]["baseTheme"]["reportVersionAtImport"],
                                             "type": "RegisteredResources"}
    rel["resourcePackages"] = [r for r in rel["resourcePackages"] if r["name"] != "RegisteredResources"] + [
        {"name": "RegisteredResources", "type": "RegisteredResources", "items": itens}]
    (destino / "definition" / "report.json").write_text(json.dumps(rel, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Páginas: {len(todas)} · visuais: {sum(len(p.visuais) for p in todas)}")


if __name__ == "__main__":
    gerar()
