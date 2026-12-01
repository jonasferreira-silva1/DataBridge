"""Testes de integração do pipeline ETL completo (Sprints 1 + 2) e logs estruturados."""

from __future__ import annotations

import json

import httpx

from databridge.etl.pipeline import run_etl_pipeline
from databridge.generators.sample_data import save_sample_csv
from databridge.integrations.ibge_client import IBGEConsultationClient
from databridge.logging_config import create_pipeline_logger


def _build_ibge_mock_client() -> IBGEConsultationClient:
    """Cria cliente IBGE simulado retornando municípios conhecidos e 404 para '9999999'."""

    def handler(request: httpx.Request) -> httpx.Response:
        code = request.url.path.rsplit("/", 1)[-1]
        if code == "9999999":
            return httpx.Response(status_code=404, json={})
        return httpx.Response(
            status_code=200,
            json={
                "nome": f"Município {code}",
                "microrregiao": {"mesorregiao": {"UF": {"sigla": "PE"}}},
            },
        )

    mock_http = httpx.Client(transport=httpx.MockTransport(handler))
    return IBGEConsultationClient(http_client=mock_http, fallback_catalog={})


def test_run_etl_pipeline_end_to_end_and_writes_structured_logs(tmp_path) -> None:
    """Valida a execução ponta a ponta e a gravação dos eventos em log JSON."""
    csv_path = save_sample_csv(tmp_path / "lote_ficticio.csv", total_records=30, seed=42)
    log_path = tmp_path / "logs" / "etl.log"
    logger = create_pipeline_logger(name="databridge.test.pipeline", log_file=log_path)

    result = run_etl_pipeline(
        csv_path=csv_path,
        ibge_client=_build_ibge_mock_client(),
        logger=logger,
    )

    metrics = result.validation_report.metrics
    assert metrics.total_processed == 30
    assert (
        metrics.valid_count + metrics.error_count + metrics.duplicate_count
        == metrics.total_processed
    )
    assert metrics.duplicate_count > 0
    assert metrics.error_count > 0
    assert metrics.valid_count > 0

    # Verifica se os logs estruturados foram gravados em JSON válido com o mesmo run_id.
    assert log_path.exists()
    log_lines = [
        json.loads(line)
        for line in log_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert len(log_lines) == 5
    assert all(entry["context"]["run_id"] == result.run_id for entry in log_lines)
    stages = [entry["context"]["stage"] for entry in log_lines]
    assert stages == ["pipeline_start", "extract", "enrich_ibge", "transform", "validate"]
