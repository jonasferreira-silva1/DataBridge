"""Camada de repositório para persistência e consulta das importações ETL."""

from __future__ import annotations

import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from databridge.db.models import (
    AtendimentoTratado,
    ErroValidacao,
    Importacao,
    LogExecucao,
)
from databridge.etl.pipeline import PipelineExecutionResult


def save_pipeline_execution(
    session: Session,
    filename: str,
    result: PipelineExecutionResult,
) -> Importacao:
    """Persiste atomicamente o lote de importação, válidos, erros e logs de execução."""
    metrics = result.validation_report.metrics

    importacao = Importacao(
        run_id=result.run_id,
        arquivo_nome=filename,
        encoding_utilizado=result.extraction.encoding_used,
        separador_utilizado=result.extraction.separator_used,
        total_processados=metrics.total_processed,
        total_validos=metrics.valid_count,
        total_erros=metrics.error_count,
        total_duplicados=metrics.duplicate_count,
        taxa_validade=metrics.validity_rate,
        duracao_ms=result.duration_ms,
    )
    session.add(importacao)
    # Flush gera `importacao.id` antes do commit para associar as tabelas filhas.
    session.flush()

    valid_df = result.validation_report.valid_dataframe
    for _, row in valid_df.iterrows():
        session.add(
            AtendimentoTratado(
                importacao_id=importacao.id,
                numero_linha=int(row["numero_linha"]),
                id_atendimento=str(row["id_atendimento"]),
                codigo_clinica=str(row["codigo_clinica"]),
                nome_clinica=str(row["nome_clinica"]),
                codigo_procedimento=str(row["codigo_procedimento"]),
                nome_procedimento=str(row["nome_procedimento"]),
                data_atendimento=str(row["data_atendimento_iso"]),
                codigo_municipio_ibge=str(row["codigo_municipio_ibge"]),
                municipio_oficial=str(row.get("municipio_nome_oficial", "")),
                uf_oficial=str(row.get("uf_oficial", "")),
                valor_procedimento=float(row["valor_procedimento_num"]),
                status_atendimento=str(row["status_atendimento"]),
            )
        )

    for issue in result.validation_report.issues:
        session.add(
            ErroValidacao(
                importacao_id=importacao.id,
                numero_linha=issue.row_number,
                id_atendimento=issue.attendance_id,
                campo=issue.field,
                codigo_regra=issue.rule_code,
                mensagem=issue.message,
                valor_bruto=issue.raw_value,
            )
        )

    for stage_log in result.stage_logs:
        session.add(
            LogExecucao(
                importacao_id=importacao.id,
                etapa=str(stage_log.get("etapa", "")),
                nivel=str(stage_log.get("nivel", "INFO")),
                mensagem=str(stage_log.get("mensagem", "")),
                detalhes_json=json.dumps(
                    stage_log.get("detalhes", {}), ensure_ascii=False
                ),
            )
        )

    session.commit()
    session.refresh(importacao)
    return importacao


def list_imports(
    session: Session,
    limit: int = 20,
    offset: int = 0,
) -> list[Importacao]:
    """Lista o histórico de importações da mais recente para a mais antiga."""
    stmt = (
        select(Importacao)
        .order_by(Importacao.id.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(session.scalars(stmt).all())


def get_import_by_id(session: Session, importacao_id: int) -> Importacao | None:
    """Busca uma importação pelo identificador primário."""
    return session.get(Importacao, importacao_id)


def list_valid_attendances(
    session: Session,
    importacao_id: int,
    codigo_clinica: str | None = None,
    status_atendimento: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> list[AtendimentoTratado]:
    """Consulta atendimentos válidos de uma importação com filtros opcionais."""
    stmt = select(AtendimentoTratado).where(
        AtendimentoTratado.importacao_id == importacao_id
    )

    if codigo_clinica:
        stmt = stmt.where(
            AtendimentoTratado.codigo_clinica == codigo_clinica.strip().upper()
        )
    if status_atendimento:
        stmt = stmt.where(
            AtendimentoTratado.status_atendimento
            == status_atendimento.strip().upper()
        )

    stmt = stmt.order_by(AtendimentoTratado.numero_linha.asc()).limit(limit).offset(offset)
    return list(session.scalars(stmt).all())


def list_validation_errors(
    session: Session,
    importacao_id: int,
) -> list[ErroValidacao]:
    """Retorna todos os erros de validação de uma importação ordenados por linha."""
    stmt = (
        select(ErroValidacao)
        .where(ErroValidacao.importacao_id == importacao_id)
        .order_by(ErroValidacao.numero_linha.asc(), ErroValidacao.id.asc())
    )
    return list(session.scalars(stmt).all())


def list_execution_logs(
    session: Session,
    importacao_id: int,
) -> list[LogExecucao]:
    """Retorna a trilha cronológica de logs de execução de uma importação."""
    stmt = (
        select(LogExecucao)
        .where(LogExecucao.importacao_id == importacao_id)
        .order_by(LogExecucao.id.asc())
    )
    return list(session.scalars(stmt).all())
