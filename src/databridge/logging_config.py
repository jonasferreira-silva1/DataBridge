"""Configuração de logs estruturados para rastreabilidade das execuções ETL.

Cada execução do pipeline recebe um identificador único (`run_id`), permitindo
auditar o que aconteceu em cada etapa (extração, enriquecimento, tratamento e
validação), alinhado às práticas de governança e observabilidade.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class StructuredJsonFormatter(logging.Formatter):
    """Formata registros de log como linhas JSON estruturadas para fácil auditoria."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        # Inclui contexto estruturado opcional enviado via parâmetro `extra={"context": ...}`.
        context = getattr(record, "context", None)
        if isinstance(context, dict):
            payload["context"] = context

        return json.dumps(payload, ensure_ascii=False)


def create_pipeline_logger(
    name: str = "databridge.etl",
    log_file: Path | None = None,
    level: int = logging.INFO,
) -> logging.Logger:
    """Cria ou reconfigura um logger estruturado sem duplicar handlers."""
    logger = logging.getLogger(name)
    logger.setLevel(level)
    logger.propagate = False

    # Evita adicionar handlers repetidos caso a função seja chamada múltiplas vezes.
    if logger.handlers:
        logger.handlers.clear()

    formatter = StructuredJsonFormatter()

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)

    if log_file is not None:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger


def log_stage_event(
    logger: logging.Logger,
    run_id: str,
    stage: str,
    message: str,
    level: int = logging.INFO,
    **details: Any,
) -> None:
    """Registra um evento padronizado de etapa do pipeline com `run_id` e metadados."""
    context = {"run_id": run_id, "stage": stage, **details}
    logger.log(level, message, extra={"context": context})
