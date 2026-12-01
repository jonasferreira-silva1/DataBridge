"""Testes unitários do cliente de integração com a API do IBGE."""

from __future__ import annotations

import httpx
import pandas as pd
import pytest

from databridge.integrations.ibge_client import IBGEConsultationClient


def _build_mock_client(
    responses_by_path: dict[str, tuple[int, dict | list]],
    call_counter: dict[str, int] | None = None,
) -> httpx.Client:
    """Cria um httpx.Client com transporte simulado para evitar chamadas reais de rede."""

    def handler(request: httpx.Request) -> httpx.Response:
        if call_counter is not None:
            call_counter["calls"] = call_counter.get("calls", 0) + 1

        path = request.url.path
        if path in responses_by_path:
            status_code, payload = responses_by_path[path]
            return httpx.Response(status_code=status_code, json=payload)
        return httpx.Response(status_code=404, json={})

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_get_municipality_fetches_from_api_and_uses_cache() -> None:
    """Valida a consulta via API simulada e o reaproveitamento do cache em memória."""
    calls: dict[str, int] = {"calls": 0}
    mock_http = _build_mock_client(
        {
            "/api/v1/localidades/municipios/2611606": (
                200,
                {
                    "id": 2611606,
                    "nome": "Recife",
                    "microrregiao": {"mesorregiao": {"UF": {"sigla": "PE"}}},
                },
            )
        },
        call_counter=calls,
    )
    client = IBGEConsultationClient(http_client=mock_http, fallback_catalog={})

    first = client.get_municipality("2611606")
    second = client.get_municipality("2611606")

    assert first.found is True
    assert first.name == "Recife"
    assert first.state == "PE"
    assert first.source == "api"

    # Na segunda consulta, o resultado deve vir do cache sem nova chamada HTTP.
    assert second.source == "cache"
    assert calls["calls"] == 1


def test_get_municipality_rejects_invalid_code_without_network() -> None:
    """Códigos malformados devem falhar imediatamente sem acionar a rede."""
    calls: dict[str, int] = {"calls": 0}
    mock_http = _build_mock_client({}, call_counter=calls)
    client = IBGEConsultationClient(http_client=mock_http, fallback_catalog={})

    result = client.get_municipality("ABC-123")

    assert result.found is False
    assert result.source == "invalid_code"
    assert calls["calls"] == 0


def test_get_municipality_uses_fallback_on_timeout() -> None:
    """Quando a API sofre timeout, o cliente deve recorrer ao catálogo de contingência."""

    def timeout_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("Tempo limite excedido", request=request)

    mock_http = httpx.Client(transport=httpx.MockTransport(timeout_handler))
    client = IBGEConsultationClient(
        http_client=mock_http,
        fallback_catalog={"3550308": ("São Paulo", "SP")},
    )

    with_fallback = client.get_municipality("3550308")
    without_fallback = client.get_municipality("1234567")

    assert with_fallback.found is True
    assert with_fallback.name == "São Paulo"
    assert with_fallback.state == "SP"
    assert with_fallback.source == "fallback"

    assert without_fallback.found is False
    assert without_fallback.source == "unavailable"


def test_enrich_dataframe_adds_official_columns_without_mutating_input() -> None:
    """Garante enriquecimento correto de DataFrame preservando o objeto original."""
    mock_http = _build_mock_client(
        {
            "/api/v1/localidades/municipios/2611606": (
                200,
                {
                    "nome": "Recife",
                    "microrregiao": {"mesorregiao": {"UF": {"sigla": "PE"}}},
                },
            )
        }
    )
    client = IBGEConsultationClient(http_client=mock_http, fallback_catalog={})
    original_df = pd.DataFrame(
        {
            "id_atendimento": ["ATD-0001", "ATD-0002"],
            "codigo_municipio_ibge": ["2611606", "9999999"],
        }
    )

    enriched_df = client.enrich_dataframe(original_df)

    assert "municipio_nome_oficial" not in original_df.columns
    assert list(enriched_df["municipio_nome_oficial"]) == ["Recife", ""]
    assert list(enriched_df["uf_oficial"]) == ["PE", ""]
    assert list(enriched_df["fonte_enriquecimento_ibge"]) == ["api", "not_found"]


def test_enrich_dataframe_raises_when_column_missing() -> None:
    """Verifica erro claro se a coluna de código IBGE não existir no DataFrame."""
    client = IBGEConsultationClient(fallback_catalog={})
    df = pd.DataFrame({"outra_coluna": ["123"]})

    with pytest.raises(KeyError, match="codigo_municipio_ibge"):
        client.enrich_dataframe(df)
