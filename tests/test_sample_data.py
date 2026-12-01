"""Testes unitários do gerador de dados 100% fictícios."""

from __future__ import annotations

import csv

import pytest

from databridge.config import REQUIRED_CSV_COLUMNS
from databridge.generators.sample_data import generate_sample_records, save_sample_csv


def test_generate_sample_records_is_deterministic() -> None:
    """Garante que a mesma semente produz exatamente os mesmos registros fictícios."""
    first_batch = generate_sample_records(total_records=20, seed=123)
    second_batch = generate_sample_records(total_records=20, seed=123)

    assert len(first_batch) == 20
    assert first_batch == second_batch


def test_generate_sample_records_includes_controlled_anomalies() -> None:
    """Verifica se o gerador inclui duplicidades e anomalias para testes de qualidade."""
    records = generate_sample_records(total_records=35, seed=42)

    # Verifica presença de duplicidade (índice 6 é cópia do índice 5 no ciclo % 7).
    assert records[6] == records[5]

    # Verifica presença de código IBGE inválido simulado e valor negativo simulado.
    assert any(row["codigo_municipio_ibge"] == "9999999" for row in records)
    assert any(row["valor_procedimento"] == "-50.00" for row in records)
    assert any(row["codigo_clinica"] == "" for row in records)


def test_generate_sample_records_rejects_non_positive_total() -> None:
    """Garante erro explícito quando a quantidade solicitada é inválida."""
    with pytest.raises(ValueError):
        generate_sample_records(total_records=0)


def test_save_sample_csv_creates_valid_file(tmp_path) -> None:
    """Valida a gravação do CSV fictício com todas as colunas esperadas."""
    output_file = tmp_path / "amostra.csv"
    saved_path = save_sample_csv(output_file, total_records=15, seed=7)

    assert saved_path.exists()

    with saved_path.open("r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        assert tuple(reader.fieldnames or ()) == REQUIRED_CSV_COLUMNS
        rows = list(reader)

    assert len(rows) == 15
