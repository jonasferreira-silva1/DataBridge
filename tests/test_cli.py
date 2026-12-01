"""Testes de integração leve para o fluxo completo via CLI."""

from __future__ import annotations

import httpx

from databridge import cli
from databridge.integrations.ibge_client import IBGEConsultationClient


def test_run_cli_pipeline_generates_extracts_and_validates(tmp_path) -> None:
    """Valida o fluxo completo da CLI usando cliente IBGE simulado."""

    def handler(request: httpx.Request) -> httpx.Response:
        code = request.url.path.rsplit("/", 1)[-1]
        if code == "9999999":
            return httpx.Response(status_code=404, json={})
        return httpx.Response(
            status_code=200,
            json={
                "nome": "Município Teste",
                "microrregiao": {"mesorregiao": {"UF": {"sigla": "PE"}}},
            },
        )

    mock_http = httpx.Client(transport=httpx.MockTransport(handler))
    mock_ibge = IBGEConsultationClient(http_client=mock_http, fallback_catalog={})

    sample_csv = tmp_path / "atendimentos_teste.csv"
    log_file = tmp_path / "cli_test.log"

    result = cli.run_cli_pipeline(
        csv_path=sample_csv,
        generate_if_missing=True,
        total_records=20,
        log_file=log_file,
        ibge_client=mock_ibge,
    )

    metrics = result.validation_report.metrics
    assert sample_csv.exists()
    assert log_file.exists()
    assert metrics.total_processed == 20
    assert (
        metrics.valid_count + metrics.error_count + metrics.duplicate_count == 20
    )
