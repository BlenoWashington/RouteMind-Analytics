"""
Gera a base de dados COMPLETA da Rotaluz Distribuição
(EMPRESA FICTÍCIA — DADOS SIMULADOS), rodando os scripts na ordem certa.

Como usar (no terminal, na pasta do projeto, com o ambiente virtual ativo):
    python src/data_generation/executar_tudo.py

Como todos os scripts usam a mesma semente aleatória (42), o resultado
é sempre idêntico: qualquer pessoa reproduz exatamente os mesmos dados.
"""

import subprocess
import sys
import time
from pathlib import Path

PASTA = Path(__file__).resolve().parent

# A ORDEM importa: cada script usa os arquivos criados pelos anteriores.
SCRIPTS = [
    "gerar_cadastros.py",               # regiões e CDs
    "gerar_clientes_frota.py",          # clientes, veículos e motoristas
    "gerar_pedidos.py",                 # calendário, produtos, pedidos e itens
    "gerar_viagens_entregas.py",        # viagens, entregas e ocorrências
    "gerar_custos.py",                  # custos variáveis e fixos
    "inserir_problemas_qualidade.py",   # "sujeira" proposital (sempre por último)
]

inicio_total = time.time()
for numero, script in enumerate(SCRIPTS, start=1):
    print(f"\n{'=' * 70}\n[{numero}/{len(SCRIPTS)}] Rodando {script}\n{'=' * 70}")
    inicio = time.time()
    # sys.executable = o mesmo Python do ambiente virtual que está rodando este arquivo
    resultado = subprocess.run([sys.executable, str(PASTA / script)])
    if resultado.returncode != 0:
        sys.exit(f"\n❌ Erro em {script}. Corrija antes de continuar.")
    print(f"(concluído em {time.time() - inicio:.1f} s)")

print(f"\n✅ Base completa gerada em {time.time() - inicio_total:.0f} segundos.")
