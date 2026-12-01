"""Testes de integração leve para o fluxo completo da Sprint 1 via CLI."""

from __future__ import annotations

import httpx

from databridge import cli
from databridge.integrations.ibge_client import IBGEConsultationClient


def test_run_sprint1_pipeline_generates_extracts_and_enriches(
    tmp_path,
    monkeypatch,
) -> None:
    """Valida o fluxo completo da Sprint 1 usando cliente IBGE simulado."""

    def handler(request: httpx.Request) -> httpx.Response:
        # Retorna resposta simulada para qualquer código IBGE válido na amostra.
        return httpx.Response(
            status_code=200,
            json={
                "nome": "Município Teste",
                "microrregiao": {"mesorregiao": {"UF": {"sigla": "PE"}}},
            },
        )

    mock_http = httpx.Client(transport=httpx.MockTransport(handler))
    monkeypatch.setattr(
        cli,
        "IBGEConsultationClient",
        lambda: IBGEConsultationClient(http_client=mock_http, fallback_catalog={}),
    )

    sample_csv = tmp_path / "atendimentos_teste.csv"
    summary = cli.run_sprint1_pipeline(
        csv_path=sample_csv,
        generate_if_missing=True,
        total_records=15,
    )

    assert sample_csv.exists()
    assert summary["linhas_extraidas"] == 15
    assert summary["encoding"] == "utf-8-sig"
    assert summary["separador"] == ","
    assert summary["municipios_enriquecidos"] > 0
