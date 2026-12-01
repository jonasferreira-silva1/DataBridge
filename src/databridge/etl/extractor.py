"""Módulo de extração de arquivos CSV com Pandas.

Responsável por ler planilhas fictícias enviadas por clínicas/unidades,
lidar automaticamente com variações comuns de codificação e separador,
e validar a estrutura mínima esperada antes de seguir no pipeline.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from databridge.config import (
    REQUIRED_CSV_COLUMNS,
    SUPPORTED_ENCODINGS,
    SUPPORTED_SEPARATORS,
)


class ExtractionError(Exception):
    """Exceção lançada quando um arquivo CSV não pode ser extraído com segurança."""


@dataclass(frozen=True)
class ExtractionResult:
    """Resultado estruturado da etapa de extração de um arquivo CSV."""

    dataframe: pd.DataFrame
    source_path: Path
    total_rows: int
    encoding_used: str
    separator_used: str


def _validate_file_exists(file_path: Path) -> None:
    """Garante que o caminho informado existe e aponta para um arquivo válido."""
    if not file_path.exists():
        raise ExtractionError(f"Arquivo CSV não encontrado: {file_path}")
    if not file_path.is_file():
        raise ExtractionError(f"O caminho informado não é um arquivo: {file_path}")
    if file_path.stat().st_size == 0:
        raise ExtractionError(f"O arquivo CSV está vazio: {file_path}")


def _validate_required_columns(
    columns: list[str],
    required_columns: tuple[str, ...],
) -> None:
    """Verifica se todas as colunas obrigatórias estão presentes no cabeçalho."""
    missing = [col for col in required_columns if col not in columns]
    if missing:
        missing_str = ", ".join(missing)
        raise ExtractionError(
            f"Colunas obrigatórias ausentes no CSV: {missing_str}"
        )


def _read_csv_with_fallback(
    file_path: Path,
    encodings: tuple[str, ...] = SUPPORTED_ENCODINGS,
    separators: tuple[str, ...] = SUPPORTED_SEPARATORS,
) -> tuple[pd.DataFrame, str, str]:
    """Tenta ler o CSV testando combinações de encoding e separador.

    Importante:
    Lemos todas as colunas como texto (`dtype=str`) e desativamos a conversão
    automática de strings como 'NA' (`keep_default_na=False`), pois na etapa
    de tratamento/validação precisamos enxergar exatamente o valor bruto enviado.
    """
    last_error: Exception | None = None

    for encoding in encodings:
        for separator in separators:
            try:
                df = pd.read_csv(
                    file_path,
                    encoding=encoding,
                    sep=separator,
                    dtype=str,
                    keep_default_na=False,
                )
            except UnicodeDecodeError as exc:
                last_error = exc
                continue
            except pd.errors.EmptyDataError as exc:
                raise ExtractionError(
                    f"O arquivo CSV não possui conteúdo tabular válido: {file_path}"
                ) from exc
            except pd.errors.ParserError as exc:
                last_error = exc
                continue

            # Se o separador escolhido não dividiu o cabeçalho (apenas 1 coluna com outro delimitador),
            # continuamos testando o próximo separador suportado.
            if len(df.columns) == 1 and any(sep in df.columns[0] for sep in separators):
                continue

            # Normaliza espaços acidentais apenas nos nomes das colunas do cabeçalho.
            df.columns = [str(col).strip() for col in df.columns]
            return df, encoding, separator

    raise ExtractionError(
        f"Não foi possível interpretar o arquivo CSV '{file_path}' "
        f"com as codificações e separadores suportados."
    ) from last_error


def extract_csv(
    file_path: str | Path,
    required_columns: tuple[str, ...] = REQUIRED_CSV_COLUMNS,
) -> ExtractionResult:
    """Executa a extração completa de um arquivo CSV e valida seu contrato mínimo.

    Args:
        file_path: Caminho do arquivo CSV de entrada.
        required_columns: Tupla com os nomes das colunas mínimas esperadas.

    Returns:
        ExtractionResult contendo o DataFrame bruto e metadados da leitura.
    """
    path = Path(file_path)
    _validate_file_exists(path)

    dataframe, encoding_used, separator_used = _read_csv_with_fallback(path)

    if dataframe.empty:
        raise ExtractionError(
            f"O arquivo CSV possui cabeçalho, mas não contém registros: {path}"
        )

    _validate_required_columns(list(dataframe.columns), required_columns)

    return ExtractionResult(
        dataframe=dataframe,
        source_path=path,
        total_rows=len(dataframe),
        encoding_used=encoding_used,
        separator_used=separator_used,
    )
