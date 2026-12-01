"""Testes de persistência relacional e consultas SQL analíticas (Sprint 3)."""

from __future__ import annotations

import httpx

from databridge.db import analytics, repository
from databridge.db.session import create_db_engine, create_session_factory, init_db
from databridge.etl.pipeline import run_etl_pipeline
from databridge.generators.sample_data import save_sample_csv
from databridge.integrations.ibge_client import IBGEConsultationClient


def _build_mock_ibge() -> IBGEConsultationClient:
    """Cria cliente IBGE simulado para testes sem dependência de rede."""

    def handler(request: httpx.Request) -> httpx.Response:
        code = request.url.path.rsplit("/", 1)[-1]
        if code == "9999999":
            return httpx.Response(status_code=404, json={})
        return httpx.Response(
            status_code=200,
            json={
                "nome": f"Cidade {code}",
                "microrregiao": {"mesorregiao": {"UF": {"sigla": "PE"}}},
            },
        )

    mock_http = httpx.Client(transport=httpx.MockTransport(handler))
    return IBGEConsultationClient(http_client=mock_http, fallback_catalog={})


def test_save_pipeline_execution_and_sql_analytics(tmp_path) -> None:
    """Valida gravação completa nas 4 tabelas e agregações SQL dos indicadores."""
    db_path = tmp_path / "databridge_test.db"
    engine = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    init_db(engine)
    session_factory = create_session_factory(engine)

    csv_path = save_sample_csv(tmp_path / "lote.csv", total_records=30, seed=42)
    etl_result = run_etl_pipeline(csv_path=csv_path, ibge_client=_build_mock_ibge())

    with session_factory() as session:
        saved = repository.save_pipeline_execution(
            session=session,
            filename="lote.csv",
            result=etl_result,
        )

        assert saved.id is not None
        assert saved.total_processados == 30
        assert saved.total_validos == 22
        assert saved.total_erros == 4
        assert saved.total_duplicados == 4

        attendances = repository.list_valid_attendances(session, saved.id)
        errors = repository.list_validation_errors(session, saved.id)
        logs = repository.list_execution_logs(session, saved.id)

        assert len(attendances) == 22
        assert len(errors) == 4
        assert len(logs) == 5

        kpis = analytics.fetch_overall_quality_kpis(session)
        assert kpis["total_importacoes"] == 1
        assert kpis["total_processados"] == 30
        assert kpis["total_validos"] == 22
        assert kpis["taxa_validade_media"] == 73.33

        top_errors = analytics.fetch_top_error_rules(session)
        assert len(top_errors) == 4
        assert all(item["total_ocorrencias"] >= 1 for item in top_errors)

        clinic_summary = analytics.fetch_clinic_summary(session)
        assert len(clinic_summary) > 0
        assert sum(item["total_atendimentos"] for item in clinic_summary) == 22
