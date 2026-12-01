"""Orquestrador do pipeline ETL completo (Extração, Enriquecimento, Tratamento e Validação).

Centraliza a execução sequencial das etapas das Sprints 1 e 2, gerando um
identificador único (`run_id`), medindo o tempo de processamento e emitindo
logs estruturados de cada fase para rastreabilidade em arquivo e banco de dados.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path
from time import perf_counter
from typing import Any
from uuid import uuid4

from databridge.etl.extractor import ExtractionResult, extract_csv
from databridge.etl.transformer import transform_dataframe
from databridge.etl.validator import ValidationReport, validate_dataframe
from databridge.integrations.ibge_client import IBGEConsultationClient
from databridge.logging_config import create_pipeline_logger, log_stage_event


@dataclass(frozen=True)
class PipelineExecutionResult:
    """Consolida resultados, métricas, logs de etapa e metadados de uma execução ETL."""

    run_id: str
    duration_ms: float
    extraction: ExtractionResult
    validation_report: ValidationReport
    stage_logs: tuple[dict[str, Any], ...] = field(default_factory=tuple)


def _record_stage(
    logger: logging.Logger,
    captured_logs: list[dict[str, Any]],
    run_id: str,
    stage: str,
    message: str,
    **details: Any,
) -> None:
    """Emite o log estruturado e guarda uma cópia em memória para persistência no banco."""
    log_stage_event(
        logger,
        run_id=run_id,
        stage=stage,
        message=message,
        **details,
    )
    captured_logs.append(
        {
            "etapa": stage,
            "nivel": "INFO",
            "mensagem": message,
            "detalhes": details,
        }
    )


def run_etl_pipeline(
    csv_path: str | Path,
    ibge_client: IBGEConsultationClient | None = None,
    logger: logging.Logger | None = None,
) -> PipelineExecutionResult:
    """Executa o fluxo completo de ETL para um arquivo CSV de atendimentos.

    Etapas executadas:
    1. Extração do CSV com detecção de encoding e separador.
    2. Enriquecimento dos códigos de município via API do IBGE (com cache/fallback).
    3. Tratamento e padronização de textos, datas e valores.
    4. Validação de regras, separação de duplicidades e cálculo de métricas.
    """
    run_id = uuid4().hex[:12]
    active_logger = logger or create_pipeline_logger()
    active_ibge_client = ibge_client or IBGEConsultationClient()
    captured_logs: list[dict[str, Any]] = []
    start_time = perf_counter()

    _record_stage(
        active_logger,
        captured_logs,
        run_id=run_id,
        stage="pipeline_start",
        message="Iniciando execução do pipeline ETL DataBridge.",
        csv_path=str(csv_path),
    )

    # Etapa 1: Extração do CSV.
    extraction = extract_csv(csv_path)
    _record_stage(
        active_logger,
        captured_logs,
        run_id=run_id,
        stage="extract",
        message="Extração de CSV concluída.",
        total_rows=extraction.total_rows,
        encoding=extraction.encoding_used,
        separator=extraction.separator_used,
    )

    # Etapa 2: Enriquecimento com API externa do IBGE.
    enriched_df = active_ibge_client.enrich_dataframe(extraction.dataframe)
    enriched_count = int((enriched_df["municipio_nome_oficial"] != "").sum())
    _record_stage(
        active_logger,
        captured_logs,
        run_id=run_id,
        stage="enrich_ibge",
        message="Enriquecimento geográfico concluído.",
        municipios_enriquecidos=enriched_count,
    )

    # Etapa 3: Padronização e limpeza de dados.
    transformed_df = transform_dataframe(enriched_df)
    _record_stage(
        active_logger,
        captured_logs,
        run_id=run_id,
        stage="transform",
        message="Padronização de campos concluída.",
        total_rows=len(transformed_df),
    )

    # Etapa 4: Validação de qualidade e deduplicação.
    validation_report = validate_dataframe(transformed_df)
    duration_ms = round((perf_counter() - start_time) * 1000, 2)

    metrics = validation_report.metrics
    _record_stage(
        active_logger,
        captured_logs,
        run_id=run_id,
        stage="validate",
        message="Validação e cálculo de indicadores concluídos.",
        duration_ms=duration_ms,
        total_processed=metrics.total_processed,
        valid_count=metrics.valid_count,
        error_count=metrics.error_count,
        duplicate_count=metrics.duplicate_count,
        validity_rate=metrics.validity_rate,
    )

    return PipelineExecutionResult(
        run_id=run_id,
        duration_ms=duration_ms,
        extraction=extraction,
        validation_report=validation_report,
        stage_logs=tuple(captured_logs),
    )
