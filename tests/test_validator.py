"""Testes unitários do motor de validação, duplicidades e métricas de qualidade."""

from __future__ import annotations

import pandas as pd

from databridge.etl.transformer import transform_dataframe
from databridge.etl.validator import validate_dataframe


def _make_valid_row(**overrides: str) -> dict[str, str]:
    """Cria um registro base válido para compor cenários de teste isolados."""
    row = {
        "id_atendimento": "ATD-0001",
        "codigo_clinica": "CLN-001",
        "nome_clinica": "Clínica Vida Plena Sul",
        "codigo_procedimento": "PROC-101",
        "nome_procedimento": "Consulta Clínica Geral",
        "data_atendimento": "2026-03-10",
        "codigo_municipio_ibge": "2611606",
        "valor_procedimento": "180.00",
        "status_atendimento": "CONCLUIDO",
        "fonte_enriquecimento_ibge": "api",
    }
    row.update(overrides)
    return row


def test_validate_dataframe_separates_valid_error_and_duplicate_rows() -> None:
    """Garante classificação exata entre válidos, erros e duplicidades."""
    rows = [
        _make_valid_row(id_atendimento="ATD-0001"),
        _make_valid_row(id_atendimento="ATD-0001"),  # Duplicidade exata do primeiro ID
        _make_valid_row(id_atendimento="ATD-0002", codigo_clinica=""),  # Campo obrigatório vazio
        _make_valid_row(
            id_atendimento="ATD-0003",
            data_atendimento="2026-99-45",
            valor_procedimento="-10.00",
        ),  # Dois erros na mesma linha
        _make_valid_row(
            id_atendimento="ATD-0004",
            codigo_municipio_ibge="9999999",
            fonte_enriquecimento_ibge="not_found",
        ),  # Município inexistente
    ]

    transformed = transform_dataframe(pd.DataFrame(rows))
    report = validate_dataframe(transformed)

    assert report.metrics.total_processed == 5
    assert report.metrics.valid_count == 1
    assert report.metrics.duplicate_count == 1
    assert report.metrics.error_count == 3
    assert report.metrics.total_issues == 4
    assert report.metrics.validity_rate == 20.0

    # Verifica rastreabilidade da linha original na duplicidade.
    assert list(report.duplicate_dataframe["linha_original_duplicada"]) == [1]

    rule_codes = {issue.rule_code for issue in report.issues}
    assert rule_codes == {
        "CAMPO_OBRIGATORIO_VAZIO",
        "DATA_INVALIDA",
        "VALOR_NAO_POSITIVO",
        "MUNICIPIO_NAO_ENCONTRADO",
    }


def test_validate_dataframe_detects_invalid_status_and_ibge_format() -> None:
    """Valida rejeição de status fora do domínio e código IBGE malformado."""
    rows = [
        _make_valid_row(
            id_atendimento="ATD-0010",
            status_atendimento="DESCONHECIDO",
            codigo_municipio_ibge="123",
            valor_procedimento="abc",
        )
    ]

    transformed = transform_dataframe(pd.DataFrame(rows))
    report = validate_dataframe(transformed)

    assert report.metrics.valid_count == 0
    assert report.metrics.error_count == 1
    rule_codes = {issue.rule_code for issue in report.issues}
    assert rule_codes == {
        "STATUS_INVALIDO",
        "IBGE_FORMATO_INVALIDO",
        "VALOR_NAO_NUMERICO",
    }
