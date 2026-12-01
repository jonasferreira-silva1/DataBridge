"""Testes unitários do Assistente de IA e relatórios explicativos (Sprint 4)."""

from __future__ import annotations

import json

import httpx

from databridge.ai.error_analyst import AIErrorAnalystService
from databridge.db.models import ErroValidacao, Importacao


def _make_importacao(
    importacao_id: int = 1,
    total_processados: int = 30,
    total_validos: int = 22,
    total_erros: int = 4,
    total_duplicados: int = 4,
) -> Importacao:
    """Cria instância em memória de Importacao para testes sem banco."""
    return Importacao(
        id=importacao_id,
        run_id="run-test-01",
        arquivo_nome="lote_clinicas.csv",
        encoding_utilizado="utf-8-sig",
        separador_utilizado=",",
        total_processados=total_processados,
        total_validos=total_validos,
        total_erros=total_erros,
        total_duplicados=total_duplicados,
        taxa_validade=round((total_validos / total_processados) * 100, 2),
        duracao_ms=120.5,
    )


def _make_sample_errors() -> list[ErroValidacao]:
    """Cria lista fictícia de erros para validar agregação e diagnóstico."""
    return [
        ErroValidacao(
            id=1,
            importacao_id=1,
            numero_linha=15,
            id_atendimento="ATD-0015",
            campo="codigo_clinica",
            codigo_regra="CAMPO_OBRIGATORIO_VAZIO",
            mensagem="Campo obrigatório vazio.",
            valor_bruto="",
        ),
        ErroValidacao(
            id=2,
            importacao_id=1,
            numero_linha=25,
            id_atendimento="ATD-0025",
            campo="valor_procedimento",
            codigo_regra="VALOR_NAO_POSITIVO",
            mensagem="Valor deve ser positivo.",
            valor_bruto="-50.00",
        ),
        ErroValidacao(
            id=3,
            importacao_id=1,
            numero_linha=30,
            id_atendimento="ATD-0030",
            campo="data_atendimento",
            codigo_regra="DATA_INVALIDA",
            mensagem="Data inválida.",
            valor_bruto="2026-99-45",
        ),
    ]


def test_analyze_import_uses_heuristic_fallback_without_api_key() -> None:
    """Sem chave de API, o serviço deve gerar relatório determinístico local."""
    analyst = AIErrorAnalystService(api_key="")
    report = analyst.analyze_import(_make_importacao(), _make_sample_errors())

    assert report.source == "heuristic_fallback"
    assert report.model_used == "databridge-heuristic-v1"
    assert len(report.error_patterns) == 3
    assert len(report.root_causes) == 4  # 3 regras + 1 nota de duplicidade
    assert len(report.recommended_actions) >= 3
    assert "Relatório de Qualidade de Dados" in report.markdown_report


def test_analyze_import_calls_llm_api_when_key_is_configured() -> None:
    """Com chave configurada, o serviço deve consultar o endpoint LLM e interpretar o JSON."""
    captured_headers: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured_headers["authorization"] = request.headers.get("authorization", "")
        content = json.dumps(
            {
                "executive_summary": "Resumo gerado via LLM sobre os 30 registros.",
                "root_causes": ["Falha de exportação na origem para campos obrigatórios."],
                "recommended_actions": ["Ativar validação prévia no sistema da clínica."],
            },
            ensure_ascii=False,
        )
        return httpx.Response(
            status_code=200,
            json={"choices": [{"message": {"content": f"```json\n{content}\n```"}}]},
        )

    mock_http = httpx.Client(transport=httpx.MockTransport(handler))
    analyst = AIErrorAnalystService(
        api_key="fake-test-key",
        model="gpt-4o-mini",
        http_client=mock_http,
    )

    report = analyst.analyze_import(_make_importacao(), _make_sample_errors())

    assert captured_headers["authorization"] == "Bearer fake-test-key"
    assert report.source == "llm_api"
    assert report.model_used == "gpt-4o-mini"
    assert "LLM" in report.executive_summary
    assert report.root_causes == (
        "Falha de exportação na origem para campos obrigatórios.",
    )


def test_analyze_import_falls_back_gracefully_on_llm_error() -> None:
    """Se a API externa falhar, deve acionar automaticamente o fallback heurístico."""

    def failing_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code=503, json={"error": "unavailable"})

    mock_http = httpx.Client(transport=httpx.MockTransport(failing_handler))
    analyst = AIErrorAnalystService(api_key="fake-test-key", http_client=mock_http)

    report = analyst.analyze_import(_make_importacao(), _make_sample_errors())

    assert report.source == "heuristic_fallback"
    assert len(report.recommended_actions) > 0


def test_analyze_import_returns_no_errors_early_when_batch_is_clean() -> None:
    """Quando não há erros, retorna diagnóstico imediato sem chamar API externa."""
    calls = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["count"] += 1
        return httpx.Response(status_code=200, json={})

    mock_http = httpx.Client(transport=httpx.MockTransport(handler))
    analyst = AIErrorAnalystService(api_key="fake-test-key", http_client=mock_http)

    clean_import = _make_importacao(total_validos=30, total_erros=0, total_duplicados=0)
    report = analyst.analyze_import(clean_import, [])

    assert calls["count"] == 0
    assert report.source == "no_errors"
    assert report.error_patterns == ()
