"""Gera os layouts das 4 páginas do dashboard em SVG (editáveis no Figma).
Cada página tem a faixa do topo e os "cartões" brancos onde os visuais do Power BI vão ficar."""
from pathlib import Path

PASTA = Path(__file__).resolve().parent / "figma"
NAVY, TEAL, AMBAR, FUNDO = "#0B2545", "#00897B", "#F2A541", "#F4F6F8"

LINHA_FILTROS = [(16, 78, 300, 44), (326, 78, 240, 44), (576, 78, 240, 44)]
CARTOES = [(16 + i * 208, 132, 198, 86) for i in range(6)]
GRAFICOS = {
    1: [(16, 230, 820, 230), (846, 230, 418, 230), (16, 470, 620, 238), (646, 470, 618, 238)],
    2: [(16, 230, 820, 238), (846, 230, 418, 238), (16, 478, 500, 230), (526, 478, 738, 230)],
    3: [(16, 230, 400, 238), (426, 230, 838, 238), (16, 478, 420, 230), (446, 478, 400, 230), (856, 478, 408, 230)],
    4: [(16, 230, 380, 238), (406, 230, 380, 238), (796, 230, 468, 238), (16, 478, 620, 230), (646, 478, 618, 230)],
}
TITULOS = {1: "Visão Geral da Operação", 2: "Análise de Custos",
           3: "Desempenho Operacional", 4: "Inteligência Preditiva"}
FILTROS_P4 = [(16, 78, 300, 44), (326, 78, 300, 44), (636, 78, 300, 44), (946, 78, 318, 44)]

SIMBOLO = f'''<g id="logo-simbolo" transform="translate(20,13)">
  <rect width="38" height="38" rx="8.4" fill="{TEAL}"/>
  <polyline points="8.4,28.1 16,21.3 22,25.1 29.6,11.4" fill="none" stroke="#FFFFFF" stroke-width="2.9" stroke-linecap="round" stroke-linejoin="round"/>
  <circle cx="8.4" cy="28.1" r="2.3" fill="#FFFFFF"/><circle cx="16" cy="21.3" r="2.3" fill="#FFFFFF"/>
  <circle cx="22" cy="25.1" r="2.3" fill="#FFFFFF"/><circle cx="29.6" cy="11.4" r="3.2" fill="{AMBAR}"/>
</g>'''


def caixa(id_, x, y, w, h, raio=8):
    return (f'<rect id="{id_}" x="{x}" y="{y}" width="{w}" height="{h}" rx="{raio}" '
            f'fill="#FFFFFF" stroke="#E5E7EB" stroke-width="1"/>')


def pagina(n):
    filtros = FILTROS_P4 if n == 4 else LINHA_FILTROS
    partes = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="720" viewBox="0 0 1280 720" '
        f'font-family="Segoe UI, Inter, Arial, sans-serif">',
        f'<rect id="fundo" width="1280" height="720" fill="{FUNDO}"/>',
        f'<g id="cabecalho"><rect width="1280" height="64" fill="{NAVY}"/>',
        f'<rect y="64" width="1280" height="3" fill="{TEAL}"/>', SIMBOLO,
        '<text x="70" y="39" font-size="22" font-weight="700" fill="#FFFFFF">Route<tspan fill="#5CC8BC">Mind</tspan>'
        '<tspan font-weight="400"> Analytics</tspan></text>',
        '<rect x="318" y="18" width="1.5" height="28" fill="#FFFFFF" fill-opacity="0.35"/>',
        f'<text x="336" y="30" font-size="10" font-weight="700" fill="#AFC1D6" letter-spacing="0.5">PÁGINA {n}</text>',
        f'<text x="336" y="49" font-size="17" font-weight="700" fill="#FFFFFF">{TITULOS[n]}</text>',
        '<text x="1260" y="38" font-size="11" fill="#AFC1D6" text-anchor="end">'
        'Rotaluz Distribuição · empresa fictícia · dados simulados</text></g>',
        '<g id="filtros">' + "".join(caixa(f"filtro-{i+1}", *f, raio=6) for i, f in enumerate(filtros)) + "</g>",
        '<g id="cartoes-kpi">' + "".join(
            caixa(f"cartao-{i+1}", *c) + f'<rect x="{c[0]}" y="{c[1]+12}" width="4" height="{c[3]-24}" rx="2" fill="{TEAL}"/>'
            for i, c in enumerate(CARTOES)) + "</g>",
        '<g id="graficos">' + "".join(caixa(f"grafico-{i+1}", *g) for i, g in enumerate(GRAFICOS[n])) + "</g>",
        "</svg>",
    ]
    (PASTA / f"layout_pagina_{n}.svg").write_text("\n".join(partes), encoding="utf-8")


if __name__ == "__main__":
    PASTA.mkdir(exist_ok=True)
    for n in range(1, 5):
        pagina(n)
    print("ok")
