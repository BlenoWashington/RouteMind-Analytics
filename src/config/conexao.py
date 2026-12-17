"""
Conexão com o banco PostgreSQL do projeto RouteMind Analytics.

Centraliza a conexão num só lugar: qualquer script ou notebook faz
    from src.config.conexao import criar_engine
e recebe a conexão pronta, lendo usuário e senha do arquivo .env.
"""

import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL, create_engine
from sqlalchemy.engine import Engine

RAIZ_PROJETO = Path(__file__).resolve().parents[2]


def criar_engine() -> Engine:
    """Cria a conexão (engine) com o banco usando as variáveis do arquivo .env."""
    load_dotenv(RAIZ_PROJETO / ".env")
    senha = os.getenv("DB_PASSWORD")
    if not senha or senha == "sua_senha_aqui":
        raise SystemExit("❌ Senha não configurada: preencha DB_PASSWORD no arquivo .env e salve.")
    url = URL.create(
        "postgresql+psycopg",
        username=os.getenv("DB_USER", "postgres"),
        password=senha,
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "5432")),
        database=os.getenv("DB_NAME", "routemind"),
    )
    return create_engine(url)
