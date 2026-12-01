"""Testes unitários do extrator de arquivos CSV."""

from __future__ import annotations

import pytest

from databridge.etl.extractor import ExtractionError, extract_csv
from databridge.generators.sample_data import save_sample_csv


def test_extract_csv_reads_utf8_comma_file(tmp_path) -> None:
    """Valida a leitura padrão de CSV em UTF-8 separado por vírgula."""
    csv_path = save_sample_csv(tmp_path / "atendimentos.csv", total_records=12)

    result = extract_csv(csv_path)

    assert result.total_rows == 12
    assert result.encoding_used == "utf-8-sig"
    assert result.separator_used == ","
    assert "id_atendimento" in result.dataframe.columns


def test_extract_csv_supports_latin1_and_semicolon(tmp_path) -> None:
    """Garante suporte a arquivos exportados no padrão Excel PT-BR (latin-1 e ';')."""
    csv_path = save_sample_csv(
        tmp_path / "atendimentos_br.csv",
        total_records=10,
        encoding="latin-1",
        delimiter=";",
    )

    result = extract_csv(csv_path)

    assert result.total_rows == 10
    assert result.encoding_used == "latin-1"
    assert result.separator_used == ";"


def test_extract_csv_raises_for_missing_file(tmp_path) -> None:
    """Verifica lançamento de ExtractionError quando o arquivo não existe."""
    with pytest.raises(ExtractionError, match="não encontrado"):
        extract_csv(tmp_path / "inexistente.csv")


def test_extract_csv_raises_for_empty_file(tmp_path) -> None:
    """Verifica erro explícito ao tentar ler um arquivo com 0 bytes."""
    empty_file = tmp_path / "vazio.csv"
    empty_file.write_text("", encoding="utf-8")

    with pytest.raises(ExtractionError, match="vazio"):
        extract_csv(empty_file)


def test_extract_csv_raises_for_missing_required_columns(tmp_path) -> None:
    """Garante que arquivos fora do layout esperado sejam bloqueados na extração."""
    invalid_csv = tmp_path / "layout_errado.csv"
    invalid_csv.write_text("coluna_a,coluna_b\n1,2\n", encoding="utf-8")

    with pytest.raises(ExtractionError, match="Colunas obrigatórias ausentes"):
        extract_csv(invalid_csv)
