"""Gera os fundos das 4 páginas do dashboard (1280x720), no mesmo desenho do Figma.

Cada fundo tem o cabeçalho com o logo e "cartões" brancos com sombra suave
nas posições exatas dos visuais do Power BI. Os visuais ficam por cima,
com o plano de fundo transparente.

Rotaluz Distribuição — empresa fictícia, dados simulados.
Uso:  python powerbi/criar_fundos_dashboard.py
"""
import math
from pathlib import Path

import cairocffi as cairo

from criar_fundos import (AMBAR, BRANCO, CINZA_CLARO, FUNDO, NAVY, TEAL,
                          TEAL_CLARO, desenhar_simbolo, retangulo_arredondado,
                          rgb, texto)

PASTA = Path(__file__).resolve().parent / "fundos"
PASTA.mkdir(exist_ok=True)

BORDA = "#E5E7EB"
BORDA_FILTRO = "#D7DEE6"

TITULOS = ["Visão Geral da Operação", "Análise de Custos",
           "Desempenho Operacional", "Inteligência Preditiva"]

# Grade (x, y, largura, altura) — a mesma usada nos visuais do Power BI
FILTROS = {
    "padrao": [(16, 78, 300, 44), (326, 78, 240, 44), (576, 78, 240, 44)],
    2: [(16, 78, 300, 44), (326, 78, 240, 44)],   # custos: sem filtro de região
    4: [(16, 78, 300, 44), (326, 78, 300, 44), (636, 78, 300, 44), (946, 78, 318, 44)],
}
KPIS = [(16 + i * 208, 132, 198, 86) for i in range(6)]
GRAFICOS = {
    1: [(16, 230, 820, 230), (846, 230, 418, 230), (16, 470, 620, 238), (646, 470, 618, 238)],
    2: [(16, 230, 820, 238), (846, 230, 418, 238), (16, 478, 500, 230), (526, 478, 738, 230)],
    3: [(16, 230, 400, 238), (426, 230, 838, 238), (16, 478, 420, 230), (446, 478, 400, 230), (856, 478, 408, 230)],
    4: [(16, 230, 380, 238), (406, 230, 380, 238), (796, 230, 468, 238), (16, 478, 620, 230), (646, 478, 618, 230)],
}


def sombra(ctx, x, y, w, h, r):
    """Sombra suave: várias camadas transparentes, cada uma um pouco maior."""
    for i in range(6, 0, -1):
        retangulo_arredondado(ctx, x - i / 2, y + 2 - i / 2 + 1, w + i, h + i, r + i / 2)
        ctx.set_source_rgba(*rgb(NAVY, 0.012))
        ctx.fill()


def cartao(ctx, x, y, w, h, raio=10, borda=BORDA, destaque=False):
    sombra(ctx, x, y, w, h, raio)
    retangulo_arredondado(ctx, x, y, w, h, raio)
    ctx.set_source_rgba(*rgb(BRANCO))
    ctx.fill_preserve()
    ctx.set_source_rgba(*rgb(borda))
    ctx.set_line_width(1)
    ctx.stroke()
    if destaque:   # barrinha verde-azulada à esquerda dos cartões de KPI
        retangulo_arredondado(ctx, x, y + 20, 4, h - 40, 2)
        ctx.set_source_rgba(*rgb(TEAL))
        ctx.fill()


def cabecalho(ctx, numero, titulo):
    ctx.rectangle(0, 0, 1280, 67)
    ctx.set_source_rgba(*rgb(NAVY))
    ctx.fill()
    ctx.rectangle(0, 64, 1280, 3)
    ctx.set_source_rgba(*rgb(TEAL))
    ctx.fill()
    desenhar_simbolo(ctx, 20, 13, 38)
    x = 70
    x += texto(ctx, x, 40, "Route", 22, BRANCO, cairo.FONT_WEIGHT_BOLD)
    x += texto(ctx, x, 40, "Mind", 22, TEAL_CLARO, cairo.FONT_WEIGHT_BOLD)
    x += 6 + texto(ctx, x + 6, 40, "Analytics", 22, BRANCO)
    sep = x + 18
    ctx.rectangle(sep, 18, 1.5, 28)
    ctx.set_source_rgba(*rgb(BRANCO, 0.35))
    ctx.fill()
    texto(ctx, sep + 18, 27, f"PÁGINA {numero}", 10, CINZA_CLARO, cairo.FONT_WEIGHT_BOLD)
    texto(ctx, sep + 18, 48, titulo, 17, BRANCO, cairo.FONT_WEIGHT_BOLD)
    aviso = "Rotaluz Distribuição · empresa fictícia · dados simulados"
    ctx.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(11)
    largura = ctx.text_extents(aviso)[4]
    texto(ctx, 1260 - largura, 38, aviso, 11, CINZA_CLARO)


def criar_fundo(numero):
    sup = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1280, 720)
    ctx = cairo.Context(sup)
    ctx.rectangle(0, 0, 1280, 720)
    ctx.set_source_rgba(*rgb(FUNDO))
    ctx.fill()
    cabecalho(ctx, numero, TITULOS[numero - 1])
    for x, y, w, h in FILTROS.get(numero, FILTROS["padrao"]):
        cartao(ctx, x, y, w, h, raio=8, borda=BORDA_FILTRO)
    for x, y, w, h in KPIS:
        cartao(ctx, x, y, w, h, destaque=True)
    for x, y, w, h in GRAFICOS[numero]:
        cartao(ctx, x, y, w, h)
    caminho = PASTA / f"fundo_pagina_{numero}.png"
    sup.write_to_png(str(caminho))
    print("Criado:", caminho.name)


if __name__ == "__main__":
    for n in range(1, 5):
        criar_fundo(n)
