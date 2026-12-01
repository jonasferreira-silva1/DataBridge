"""Testes unitários do módulo de tratamento e padronização (Transform)."""

from __future__ import annotations

import pandas as pd

from databridge.etl.transformer import (
    clean_text,
    format_title_pt,
    normalize_date_iso,
    normalize_decimal_value,
    transform_dataframe,
)


def test_clean_text_and_title_pt() -> None:
    """Valida remoção de espaços extras e capitalização preservando conectivos."""
    assert clean_text("  clínica   vida   plena  ") == "clínica vida plena"
    assert format_title_pt("  instituto DE saúde   integrada ") == "Instituto de Saúde Integrada"


def test_normalize_date_iso_supports_multiple_formats() -> None:
    """Garante conversão correta de datas ISO e padrão brasileiro DD/MM/AAAA."""
    assert normalize_date_iso("2026-04-05") == "2026-04-05"
    assert normalize_date_iso("05/04/2026") == "2026-04-05"
    assert normalize_date_iso("05-04-2026") == "2026-04-05"
    assert normalize_date_iso("2026-99-45") is None
    assert normalize_date_iso("") is None


def test_normalize_decimal_value_handles_br_and_us_formats() -> None:
    """Valida conversão monetária com ponto, vírgula e prefixo R$."""
    assert normalize_decimal_value("180.00") == 180.00
    assert normalize_decimal_value("180,50") == 180.50
    assert normalize_decimal_value("R$ 1.250,75") == 1250.75
    assert normalize_decimal_value("-50.00") == -50.00
    assert normalize_decimal_value("invalido") is None


def test_transform_dataframe_normalizes_without_mutating_input() -> None:
    """Garante padronização das colunas preservando o DataFrame de entrada."""
    raw_df = pd.DataFrame(
        [
            {
                "id_atendimento": " atd-0001 ",
                "codigo_clinica": " cln-001 ",
                "nome_clinica": "  centro médico   horizonte ",
                "codigo_procedimento": " proc-101 ",
                "nome_procedimento": "consulta de rotina",
                "data_atendimento": "15/03/2026",
                "codigo_municipio_ibge": " 3550308 ",
                "valor_procedimento": "R$ 180,50",
                "status_atendimento": " faturado ",
            }
        ]
    )

    transformed = transform_dataframe(raw_df)

    # Entrada original deve permanecer intacta.
    assert raw_df.loc[0, "nome_clinica"] == "  centro médico   horizonte "

    assert transformed.loc[0, "numero_linha"] == 1
    assert transformed.loc[0, "id_atendimento"] == "ATD-0001"
    assert transformed.loc[0, "codigo_clinica"] == "CLN-001"
    assert transformed.loc[0, "nome_clinica"] == "Centro Médico Horizonte"
    assert transformed.loc[0, "nome_procedimento"] == "Consulta de Rotina"
    assert transformed.loc[0, "data_atendimento_iso"] == "2026-03-15"
    assert transformed.loc[0, "valor_procedimento_num"] == 180.50
    assert transformed.loc[0, "status_atendimento"] == "FATURADO"
