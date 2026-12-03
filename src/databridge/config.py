"""Configurações centrais da aplicação DataBridge.

Este módulo concentra constantes, caminhos padrão e parâmetros de integração
para evitar valores hardcoded espalhados pelos demais componentes.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

# Diretório raiz do projeto calculado a partir da localização deste arquivo.
BASE_DIR = Path(__file__).resolve().parents[2]
SAMPLE_DATA_PATH = BASE_DIR / "data" / "samples" / "atendimentos_ficticios.csv"

# Colunas mínimas esperadas nos arquivos CSV de atendimentos fictícios.
REQUIRED_CSV_COLUMNS: tuple[str, ...] = (
    "id_atendimento",
    "codigo_clinica",
    "nome_clinica",
    "codigo_procedimento",
    "nome_procedimento",
    "data_atendimento",
    "codigo_municipio_ibge",
    "valor_procedimento",
    "status_atendimento",
)

# Codificações e separadores testados automaticamente na leitura de CSVs.
SUPPORTED_ENCODINGS: tuple[str, ...] = ("utf-8-sig", "utf-8", "latin-1")
SUPPORTED_SEPARATORS: tuple[str, ...] = (",", ";")

# Formatos de data aceitos na entrada e domínio de status válidos para atendimentos.
ACCEPTED_DATE_FORMATS: tuple[str, ...] = ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y")
ALLOWED_STATUSES: frozenset[str] = frozenset(
    {"CONCLUIDO", "FATURADO", "PENDENTE", "CANCELADO"}
)

# Caminho padrão para arquivos de log locais e fallback SQLite de desenvolvimento.
DEFAULT_LOG_PATH = BASE_DIR / "logs" / "databridge.log"
DEFAULT_SQLITE_URL = f"sqlite:///{(BASE_DIR / 'data' / 'databridge.db').as_posix()}"

# Catálogo mínimo de fallback para garantir resiliência caso a API do IBGE fique indisponível.
DEFAULT_MUNICIPALITY_FALLBACK: dict[str, tuple[str, str]] = {
    "2611606": ("Recife", "PE"),
    "3550308": ("São Paulo", "SP"),
    "3304557": ("Rio de Janeiro", "RJ"),
    "3106200": ("Belo Horizonte", "MG"),
    "2927408": ("Salvador", "BA"),
    "4106902": ("Curitiba", "PR"),
}


@dataclass(frozen=True)
class Settings:
    """Agrupa configurações carregadas de variáveis de ambiente."""

    ibge_api_base_url: str
    http_timeout_seconds: float
    database_url: str
    ai_api_key: str
    ai_api_base_url: str
    ai_model: str
    cors_origins: tuple[str, ...]


def load_settings() -> Settings:
    """Carrega configurações a partir de variáveis de ambiente com valores padrão seguros."""
    base_url = os.getenv(
        "IBGE_API_BASE_URL",
        "https://servicodados.ibge.gov.br/api/v1/localidades",
    ).rstrip("/")
    timeout_raw = os.getenv("HTTP_TIMEOUT_SECONDS", "10.0")
    database_url = (
        os.getenv("DATABASE_URL", DEFAULT_SQLITE_URL).strip() or DEFAULT_SQLITE_URL
    )
    ai_api_key = os.getenv("AI_API_KEY", "").strip()
    ai_api_base_url = os.getenv(
        "AI_API_BASE_URL", "https://api.openai.com/v1"
    ).rstrip("/")
    ai_model = os.getenv("AI_MODEL", "gpt-4o-mini").strip() or "gpt-4o-mini"
    cors_raw = os.getenv(
        "CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
    )
    cors_origins = tuple(
        origin.strip() for origin in cors_raw.split(",") if origin.strip()
    )

    try:
        timeout = float(timeout_raw)
    except ValueError:
        timeout = 10.0

    return Settings(
        ibge_api_base_url=base_url,
        http_timeout_seconds=timeout,
        database_url=database_url,
        ai_api_key=ai_api_key,
        ai_api_base_url=ai_api_base_url,
        ai_model=ai_model,
        cors_origins=cors_origins,
    )
