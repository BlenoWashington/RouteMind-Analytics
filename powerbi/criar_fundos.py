"""Gera o logotipo e os fundos de página (1280x720) do dashboard RouteMind."""
import math
from pathlib import Path

import cairocffi as cairo

RAIZ = Path(__file__).resolve().parents[1]
PASTA_FUNDOS = RAIZ / "powerbi" / "fundos"
PASTA_FUNDOS.mkdir(parents=True, exist_ok=True)

NAVY, TEAL, TEAL_CLARO, AMBAR = "#0B2545", "#00897B", "#5CC8BC", "#F2A541"
FUNDO, BRANCO, CINZA_CLARO = "#F4F6F8", "#FFFFFF", "#AFC1D6"


def rgb(hexa, alpha=1.0):
    hexa = hexa.lstrip("#")
    return tuple(int(hexa[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (alpha,)


def retangulo_arredondado(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def desenhar_simbolo(ctx, x, y, tamanho):
    """Símbolo: uma rota com paradas (pontos) que sobe em direção ao destino (âmbar)."""
    retangulo_arredondado(ctx, x, y, tamanho, tamanho, tamanho * 0.22)
    ctx.set_source_rgba(*rgb(TEAL))
    ctx.fill()
    s = tamanho
    pontos = [(0.22, 0.74), (0.42, 0.56), (0.58, 0.66), (0.78, 0.30)]
    ctx.set_line_width(s * 0.075)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.move_to(x + pontos[0][0] * s, y + pontos[0][1] * s)
    for px, py in pontos[1:]:
        ctx.line_to(x + px * s, y + py * s)
    ctx.set_source_rgba(*rgb(BRANCO))
    ctx.stroke()
    for i, (px, py) in enumerate(pontos):
        raio = s * (0.085 if i == len(pontos) - 1 else 0.06)
        ctx.arc(x + px * s, y + py * s, raio, 0, 2 * math.pi)
        ctx.set_source_rgba(*rgb(AMBAR if i == len(pontos) - 1 else BRANCO))
        ctx.fill()


def texto(ctx, x, y, conteudo, tamanho, cor, peso=cairo.FONT_WEIGHT_NORMAL, fonte="Inter"):
    ctx.select_font_face(fonte, cairo.FONT_SLANT_NORMAL, peso)
    ctx.set_font_size(tamanho)
    ctx.set_source_rgba(*rgb(cor))
    ctx.move_to(x, y)
    ctx.show_text(conteudo)
    return ctx.text_extents(conteudo)[4]   # avanço horizontal


def desenhar_marca(ctx, x, y, escala=1.0, cor_texto=BRANCO, cor_mind=TEAL_CLARO):
    desenhar_simbolo(ctx, x, y, 38 * escala)
    tx = x + 50 * escala
    largura = texto(ctx, tx, y + 26 * escala, "Route", 22 * escala, cor_texto, cairo.FONT_WEIGHT_BOLD)
    largura += texto(ctx, tx + largura, y + 26 * escala, "Mind", 22 * escala, cor_mind, cairo.FONT_WEIGHT_BOLD)
    texto(ctx, tx + largura + 7 * escala, y + 26 * escala, "Analytics", 22 * escala, cor_texto)


def criar_logo():
    superficie = cairo.ImageSurface(cairo.FORMAT_ARGB32, 760, 200)
    ctx = cairo.Context(superficie)
    ctx.scale(2, 2)                      # alta resolução
    desenhar_marca(ctx, 20, 20, escala=1.3, cor_texto=NAVY, cor_mind=TEAL)
    texto(ctx, 85, 82, "Logistics Intelligence & Predictive Analytics", 12, "#6B7280")
    superficie.write_to_png(str(RAIZ / "images" / "logo_routemind.png"))


def criar_fundo(nome_arquivo, numero, titulo):
    largura, altura = 1280, 720
    superficie = cairo.ImageSurface(cairo.FORMAT_ARGB32, largura, altura)
    ctx = cairo.Context(superficie)
    ctx.set_source_rgba(*rgb(FUNDO))
    ctx.paint()
    # Faixa superior
    ctx.rectangle(0, 0, largura, 64)
    ctx.set_source_rgba(*rgb(NAVY))
    ctx.fill()
    desenhar_marca(ctx, 20, 13)
    # Separador e título da página
    ctx.rectangle(318, 18, 1.5, 28)
    ctx.set_source_rgba(*rgb(BRANCO, 0.35))
    ctx.fill()
    texto(ctx, 336, 30, f"PÁGINA {numero}", 10, CINZA_CLARO, cairo.FONT_WEIGHT_BOLD)
    texto(ctx, 336, 49, titulo, 17, BRANCO, cairo.FONT_WEIGHT_BOLD)
    # Aviso de dados fictícios
    aviso = "Rotaluz Distribuição · empresa fictícia · dados simulados"
    ctx.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(11)
    texto(ctx, largura - 20 - ctx.text_extents(aviso)[4], 38, aviso, 11, CINZA_CLARO)
    # Linha de destaque
    ctx.rectangle(0, 64, largura, 3)
    ctx.set_source_rgba(*rgb(TEAL))
    ctx.fill()
    superficie.write_to_png(str(PASTA_FUNDOS / nome_arquivo))


if __name__ == "__main__":
    criar_logo()
    paginas = ["Visão Geral da Operação", "Análise de Custos",
               "Desempenho Operacional", "Inteligência Preditiva"]
    for i, titulo in enumerate(paginas, start=1):
        criar_fundo(f"fundo_pagina_{i}.png", i, titulo)
    print("ok")
