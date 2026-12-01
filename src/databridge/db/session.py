"""Gerenciamento de engine e sessões SQLAlchemy para PostgreSQL e SQLite local."""

from __future__ import annotations

from pathlib import Path

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from databridge.db.models import Base


def create_db_engine(database_url: str) -> Engine:
    """Cria uma engine SQLAlchemy adaptada ao dialeto informado.

    Para SQLite, garante a criação do diretório pai (quando em arquivo) e ativa
    `check_same_thread=False` para compatibilidade com requisições da FastAPI.
    Para PostgreSQL, ativa `pool_pre_ping=True` para recuperar conexões ociosas.
    """
    if database_url.startswith("sqlite"):
        if database_url.startswith("sqlite:///") and ":memory:" not in database_url:
            db_path = Path(database_url.removeprefix("sqlite:///"))
            db_path.parent.mkdir(parents=True, exist_ok=True)
        return create_engine(
            database_url,
            connect_args={"check_same_thread": False},
            future=True,
        )

    return create_engine(database_url, pool_pre_ping=True, future=True)


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Cria fábrica de sessões configurada sem expiração após commit."""
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def init_db(engine: Engine) -> None:
    """Cria as tabelas relacionais caso ainda não existam no banco conectado."""
    Base.metadata.create_all(bind=engine)
