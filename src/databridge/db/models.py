"""Modelos relacionais ORM (SQLAlchemy 2.0) do DataBridge.

Estrutura pensada para rastreabilidade completa (governança e auditoria):
- `importacoes`: cabeçalho e KPIs consolidados de cada execução de arquivo.
- `atendimentos_tratados`: registros fictícios aprovados e padronizados.
- `erros_validacao`: falhas detectadas por linha, campo e regra de negócio.
- `logs_execucao`: trilha de eventos por etapa do pipeline ETL.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def _utc_now() -> datetime:
    """Retorna o instante atual em UTC com timezone explícito."""
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    """Classe base declarativa para todos os modelos ORM do projeto."""


class Importacao(Base):
    """Representa um lote de importação processado pelo pipeline ETL."""

    __tablename__ = "importacoes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    arquivo_nome: Mapped[str] = mapped_column(String(255), nullable=False)
    encoding_utilizado: Mapped[str] = mapped_column(String(32), nullable=False)
    separador_utilizado: Mapped[str] = mapped_column(String(8), nullable=False)
    total_processados: Mapped[int] = mapped_column(Integer, nullable=False)
    total_validos: Mapped[int] = mapped_column(Integer, nullable=False)
    total_erros: Mapped[int] = mapped_column(Integer, nullable=False)
    total_duplicados: Mapped[int] = mapped_column(Integer, nullable=False)
    taxa_validade: Mapped[float] = mapped_column(Float, nullable=False)
    duracao_ms: Mapped[float] = mapped_column(Float, nullable=False)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, nullable=False
    )

    atendimentos: Mapped[list[AtendimentoTratado]] = relationship(
        back_populates="importacao", cascade="all, delete-orphan"
    )
    erros: Mapped[list[ErroValidacao]] = relationship(
        back_populates="importacao", cascade="all, delete-orphan"
    )
    logs: Mapped[list[LogExecucao]] = relationship(
        back_populates="importacao", cascade="all, delete-orphan"
    )


class AtendimentoTratado(Base):
    """Armazena registros fictícios validados e padronizados após o ETL."""

    __tablename__ = "atendimentos_tratados"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    importacao_id: Mapped[int] = mapped_column(
        ForeignKey("importacoes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    numero_linha: Mapped[int] = mapped_column(Integer, nullable=False)
    id_atendimento: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    codigo_clinica: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    nome_clinica: Mapped[str] = mapped_column(String(255), nullable=False)
    codigo_procedimento: Mapped[str] = mapped_column(String(64), nullable=False)
    nome_procedimento: Mapped[str] = mapped_column(String(255), nullable=False)
    data_atendimento: Mapped[str] = mapped_column(String(10), nullable=False)
    codigo_municipio_ibge: Mapped[str] = mapped_column(String(7), nullable=False)
    municipio_oficial: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    uf_oficial: Mapped[str] = mapped_column(String(2), nullable=False, default="")
    valor_procedimento: Mapped[float] = mapped_column(Float, nullable=False)
    status_atendimento: Mapped[str] = mapped_column(String(32), nullable=False, index=True)

    importacao: Mapped[Importacao] = relationship(back_populates="atendimentos")


class ErroValidacao(Base):
    """Registra cada falha de regra de negócio identificada durante a validação."""

    __tablename__ = "erros_validacao"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    importacao_id: Mapped[int] = mapped_column(
        ForeignKey("importacoes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    numero_linha: Mapped[int] = mapped_column(Integer, nullable=False)
    id_atendimento: Mapped[str] = mapped_column(String(64), nullable=False)
    campo: Mapped[str] = mapped_column(String(64), nullable=False)
    codigo_regra: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    mensagem: Mapped[str] = mapped_column(Text, nullable=False)
    valor_bruto: Mapped[str] = mapped_column(String(255), nullable=False, default="")

    importacao: Mapped[Importacao] = relationship(back_populates="erros")


class LogExecucao(Base):
    """Registra eventos auditáveis de cada etapa da execução no banco."""

    __tablename__ = "logs_execucao"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    importacao_id: Mapped[int] = mapped_column(
        ForeignKey("importacoes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    etapa: Mapped[str] = mapped_column(String(64), nullable=False)
    nivel: Mapped[str] = mapped_column(String(16), nullable=False, default="INFO")
    mensagem: Mapped[str] = mapped_column(Text, nullable=False)
    detalhes_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    registrado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, nullable=False
    )

    importacao: Mapped[Importacao] = relationship(back_populates="logs")
