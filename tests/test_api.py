"""Testes de integração da API REST FastAPI (Sprint 3)."""

from __future__ import annotations

import httpx
from fastapi.testclient import TestClient

from databridge.api.app import create_app
from databridge.generators.sample_data import save_sample_csv
from databridge.integrations.ibge_client import IBGEConsultationClient


def _build_test_client(tmp_path) -> TestClient:
    """Cria TestClient com banco SQLite isolado e cliente IBGE simulado."""

    def handler(request: httpx.Request) -> httpx.Response:
        code = request.url.path.rsplit("/", 1)[-1]
        if code == "9999999":
            return httpx.Response(status_code=404, json={})
        return httpx.Response(
            status_code=200,
            json={
                "nome": f"Cidade {code}",
                "microrregiao": {"mesorregiao": {"UF": {"sigla": "SP"}}},
            },
        )

    mock_http = httpx.Client(transport=httpx.MockTransport(handler))
    mock_ibge = IBGEConsultationClient(http_client=mock_http, fallback_catalog={})
    db_url = f"sqlite:///{(tmp_path / 'api_test.db').as_posix()}"
    app = create_app(database_url=db_url, ibge_client=mock_ibge)
    return TestClient(app)


def test_healthcheck_returns_ok(tmp_path) -> None:
    """Garante que o endpoint /health responde com banco conectado."""
    client = _build_test_client(tmp_path)
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database_connected": True}


def test_upload_and_query_endpoints_end_to_end(tmp_path) -> None:
    """Testa upload de CSV, histórico, atendimentos filtrados, erros, logs e KPIs."""
    client = _build_test_client(tmp_path)
    csv_path = save_sample_csv(tmp_path / "upload_ficticio.csv", total_records=30, seed=42)

    with csv_path.open("rb") as file_handle:
        upload_resp = client.post(
            "/api/v1/importacoes/upload",
            files={"file": ("upload_ficticio.csv", file_handle, "text/csv")},
        )

    assert upload_resp.status_code == 201
    created = upload_resp.json()
    importacao_id = created["id"]
    assert created["arquivo_nome"] == "upload_ficticio.csv"
    assert created["total_processados"] == 30
    assert created["total_validos"] == 22
    assert created["total_erros"] == 4
    assert created["total_duplicados"] == 4

    # Histórico e detalhe da importação.
    history_resp = client.get("/api/v1/importacoes")
    assert history_resp.status_code == 200
    assert len(history_resp.json()) == 1

    detail_resp = client.get(f"/api/v1/importacoes/{importacao_id}")
    assert detail_resp.status_code == 200
    assert detail_resp.json()["run_id"] == created["run_id"]

    # Atendimentos tratados com filtro por status.
    atendimentos_resp = client.get(
        f"/api/v1/importacoes/{importacao_id}/atendimentos?status_atendimento=FATURADO"
    )
    assert atendimentos_resp.status_code == 200
    faturados = atendimentos_resp.json()
    assert len(faturados) > 0
    assert all(item["status_atendimento"] == "FATURADO" for item in faturados)

    # Erros de validação e logs.
    erros_resp = client.get(f"/api/v1/importacoes/{importacao_id}/erros")
    assert erros_resp.status_code == 200
    assert len(erros_resp.json()) == 4

    logs_resp = client.get(f"/api/v1/importacoes/{importacao_id}/logs")
    assert logs_resp.status_code == 200
    assert len(logs_resp.json()) == 5

    # Indicadores SQL consolidados.
    indicadores_resp = client.get("/api/v1/indicadores")
    assert indicadores_resp.status_code == 200
    indicadores = indicadores_resp.json()
    assert indicadores["kpis_globais"]["total_importacoes"] == 1
    assert indicadores["kpis_globais"]["total_validos"] == 22
    assert len(indicadores["principais_erros"]) == 4
    assert len(indicadores["resumo_clinicas"]) > 0

    # Relatório inteligente do Assistente de IA (modo fallback local sem chave).
    ai_resp = client.post(f"/api/v1/importacoes/{importacao_id}/analise-ia")
    assert ai_resp.status_code == 200
    ai_report = ai_resp.json()
    assert ai_report["importacao_id"] == importacao_id
    assert ai_report["source"] == "heuristic_fallback"
    assert len(ai_report["error_patterns"]) == 4
    assert len(ai_report["recommended_actions"]) >= 4
    assert "Relatório de Qualidade de Dados" in ai_report["markdown_report"]


def test_upload_rejects_non_csv_and_not_found_import(tmp_path) -> None:
    """Garante respostas HTTP 400 e 404 apropriadas para entradas inválidas."""
    client = _build_test_client(tmp_path)

    bad_ext = client.post(
        "/api/v1/importacoes/upload",
        files={"file": ("dados.txt", b"conteudo", "text/plain")},
    )
    assert bad_ext.status_code == 400

    missing_import = client.get("/api/v1/importacoes/9999")
    assert missing_import.status_code == 404

    missing_ai = client.post("/api/v1/importacoes/9999/analise-ia")
    assert missing_ai.status_code == 404


def test_simulate_import_and_cors_headers(tmp_path) -> None:
    """Valida simulação de lote fictício em 1 clique e cabeçalho CORS para o frontend."""
    client = _build_test_client(tmp_path)

    sim_resp = client.post(
        "/api/v1/importacoes/simular?total_records=30&seed=42",
        headers={"Origin": "http://localhost:3000"},
    )
    assert sim_resp.status_code == 201
    assert sim_resp.headers.get("access-control-allow-origin") == "http://localhost:3000"
    payload = sim_resp.json()
    assert payload["total_processados"] == 30
    assert payload["total_validos"] == 22
