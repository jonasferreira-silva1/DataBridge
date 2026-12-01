"""Motor de validação, detecção de duplicidades e indicadores de qualidade.

Recebe o DataFrame já tratado por `transformer.py` e classifica cada linha
em exatamente um estado final (`VALIDO`, `ERRO` ou `DUPLICADO`), registrando
todas as inconsistências encontradas por campo e calculando os KPIs do lote.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd

from databridge.config import ALLOWED_STATUSES, REQUIRED_CSV_COLUMNS


@dataclass(frozen=True)
class ValidationIssue:
    """Representa uma falha específica identificada em um campo de uma linha."""

    row_number: int
    attendance_id: str
    field: str
    rule_code: str
    message: str
    raw_value: str


@dataclass(frozen=True)
class QualityMetrics:
    """Indicadores consolidados de qualidade de uma execução do pipeline."""

    total_processed: int
    valid_count: int
    error_count: int
    duplicate_count: int
    total_issues: int
    validity_rate: float


@dataclass(frozen=True)
class ValidationReport:
    """Resultado completo da validação com DataFrames segmentados e lista de erros."""

    valid_dataframe: pd.DataFrame
    error_dataframe: pd.DataFrame
    duplicate_dataframe: pd.DataFrame
    issues: list[ValidationIssue]
    metrics: QualityMetrics


def _as_clean_str(value: Any) -> str:
    """Converte valores possivelmente nulos/NaN do Pandas em string limpa."""
    if value is None or pd.isna(value):
        return ""
    return str(value).strip()


def _build_dedup_key(row: pd.Series) -> tuple[str, ...]:
    """Gera a chave de deduplicação da linha.

    Quando `id_atendimento` está preenchido, ele identifica unicamente o evento.
    Se estiver vazio, usamos o conteúdo da linha inteira para evitar marcar
    registros diferentes com ID ausente como duplicados entre si.
    """
    attendance_id = _as_clean_str(row.get("id_atendimento"))
    if attendance_id:
        return ("id", attendance_id)

    return tuple(_as_clean_str(row.get(col)) for col in REQUIRED_CSV_COLUMNS)


def _check_required_fields(
    row: pd.Series,
    row_number: int,
    attendance_id: str,
    required_columns: tuple[str, ...],
) -> list[ValidationIssue]:
    """Verifica se todos os campos obrigatórios possuem valor preenchido."""
    issues: list[ValidationIssue] = []
    for field in required_columns:
        value = _as_clean_str(row.get(field))
        if not value:
            issues.append(
                ValidationIssue(
                    row_number=row_number,
                    attendance_id=attendance_id,
                    field=field,
                    rule_code="CAMPO_OBRIGATORIO_VAZIO",
                    message=f"O campo obrigatório '{field}' está vazio.",
                    raw_value="",
                )
            )
    return issues


def _check_date_field(
    row: pd.Series,
    row_number: int,
    attendance_id: str,
) -> list[ValidationIssue]:
    """Valida se a data de atendimento foi convertida com sucesso para ISO."""
    raw_date = _as_clean_str(row.get("data_atendimento_raw", row.get("data_atendimento")))
    if not raw_date:
        # Campo vazio já é reportado pela regra de obrigatoriedade.
        return []

    iso_date = _as_clean_str(row.get("data_atendimento_iso"))
    if not iso_date:
        return [
            ValidationIssue(
                row_number=row_number,
                attendance_id=attendance_id,
                field="data_atendimento",
                rule_code="DATA_INVALIDA",
                message=f"Data de atendimento inválida ou em formato não reconhecido: '{raw_date}'.",
                raw_value=raw_date,
            )
        ]
    return []


def _check_value_field(
    row: pd.Series,
    row_number: int,
    attendance_id: str,
) -> list[ValidationIssue]:
    """Valida se o valor do procedimento é numérico e estritamente positivo."""
    raw_value = _as_clean_str(
        row.get("valor_procedimento_raw", row.get("valor_procedimento"))
    )
    if not raw_value:
        return []

    numeric_value = row.get("valor_procedimento_num")
    if numeric_value is None or pd.isna(numeric_value):
        return [
            ValidationIssue(
                row_number=row_number,
                attendance_id=attendance_id,
                field="valor_procedimento",
                rule_code="VALOR_NAO_NUMERICO",
                message=f"Valor do procedimento não é numérico: '{raw_value}'.",
                raw_value=raw_value,
            )
        ]

    if float(numeric_value) <= 0:
        return [
            ValidationIssue(
                row_number=row_number,
                attendance_id=attendance_id,
                field="valor_procedimento",
                rule_code="VALOR_NAO_POSITIVO",
                message=f"Valor do procedimento deve ser maior que zero (recebido: {numeric_value}).",
                raw_value=raw_value,
            )
        ]

    return []


def _check_status_field(
    row: pd.Series,
    row_number: int,
    attendance_id: str,
    allowed_statuses: frozenset[str],
) -> list[ValidationIssue]:
    """Valida se o status pertence ao domínio permitido pelo sistema de gestão."""
    status = _as_clean_str(row.get("status_atendimento"))
    if not status:
        return []

    if status not in allowed_statuses:
        return [
            ValidationIssue(
                row_number=row_number,
                attendance_id=attendance_id,
                field="status_atendimento",
                rule_code="STATUS_INVALIDO",
                message=(
                    f"Status '{status}' não permitido. "
                    f"Valores aceitos: {', '.join(sorted(allowed_statuses))}."
                ),
                raw_value=status,
            )
        ]
    return []


def _check_ibge_field(
    row: pd.Series,
    row_number: int,
    attendance_id: str,
) -> list[ValidationIssue]:
    """Valida formato do código IBGE e resultado do enriquecimento quando presente."""
    ibge_code = _as_clean_str(row.get("codigo_municipio_ibge"))
    if not ibge_code:
        return []

    if not ibge_code.isdigit() or len(ibge_code) != 7:
        return [
            ValidationIssue(
                row_number=row_number,
                attendance_id=attendance_id,
                field="codigo_municipio_ibge",
                rule_code="IBGE_FORMATO_INVALIDO",
                message=f"Código IBGE deve conter exatamente 7 dígitos numéricos (recebido: '{ibge_code}').",
                raw_value=ibge_code,
            )
        ]

    enrichment_source = _as_clean_str(row.get("fonte_enriquecimento_ibge"))
    if enrichment_source == "not_found":
        return [
            ValidationIssue(
                row_number=row_number,
                attendance_id=attendance_id,
                field="codigo_municipio_ibge",
                rule_code="MUNICIPIO_NAO_ENCONTRADO",
                message=f"Código de município IBGE '{ibge_code}' não encontrado na base oficial.",
                raw_value=ibge_code,
            )
        ]

    return []


def _validate_single_row(
    row: pd.Series,
    row_number: int,
    required_columns: tuple[str, ...],
    allowed_statuses: frozenset[str],
) -> list[ValidationIssue]:
    """Executa todas as regras de qualidade em uma única linha."""
    attendance_id = _as_clean_str(row.get("id_atendimento")) or f"LINHA-{row_number}"
    issues: list[ValidationIssue] = []

    issues.extend(
        _check_required_fields(row, row_number, attendance_id, required_columns)
    )
    issues.extend(_check_date_field(row, row_number, attendance_id))
    issues.extend(_check_value_field(row, row_number, attendance_id))
    issues.extend(_check_status_field(row, row_number, attendance_id, allowed_statuses))
    issues.extend(_check_ibge_field(row, row_number, attendance_id))

    return issues


def validate_dataframe(
    dataframe: pd.DataFrame,
    required_columns: tuple[str, ...] = REQUIRED_CSV_COLUMNS,
    allowed_statuses: frozenset[str] = ALLOWED_STATUSES,
) -> ValidationReport:
    """Valida um DataFrame tratado, separando válidos, erros e duplicidades."""
    seen_keys: dict[tuple[str, ...], int] = {}
    valid_rows: list[dict[str, Any]] = []
    error_rows: list[dict[str, Any]] = []
    duplicate_rows: list[dict[str, Any]] = []
    all_issues: list[ValidationIssue] = []

    for idx, row in dataframe.iterrows():
        # Usa `numero_linha` se gerado pelo transformer; caso contrário, calcula pela posição.
        raw_row_number = row.get("numero_linha")
        row_number = (
            int(raw_row_number)
            if raw_row_number is not None and not pd.isna(raw_row_number)
            else int(idx) + 1
        )

        dedup_key = _build_dedup_key(row)
        if dedup_key in seen_keys:
            row_dict = row.to_dict()
            row_dict["linha_original_duplicada"] = seen_keys[dedup_key]
            duplicate_rows.append(row_dict)
            continue

        seen_keys[dedup_key] = row_number

        row_issues = _validate_single_row(
            row=row,
            row_number=row_number,
            required_columns=required_columns,
            allowed_statuses=allowed_statuses,
        )

        if row_issues:
            row_dict = row.to_dict()
            row_dict["erros_detectados"] = " | ".join(
                f"[{issue.rule_code}] {issue.message}" for issue in row_issues
            )
            error_rows.append(row_dict)
            all_issues.extend(row_issues)
        else:
            valid_rows.append(row.to_dict())

    total_processed = len(dataframe)
    valid_count = len(valid_rows)
    error_count = len(error_rows)
    duplicate_count = len(duplicate_rows)
    validity_rate = (
        round((valid_count / total_processed) * 100, 2)
        if total_processed > 0
        else 0.0
    )

    metrics = QualityMetrics(
        total_processed=total_processed,
        valid_count=valid_count,
        error_count=error_count,
        duplicate_count=duplicate_count,
        total_issues=len(all_issues),
        validity_rate=validity_rate,
    )

    columns = list(dataframe.columns)
    return ValidationReport(
        valid_dataframe=pd.DataFrame(valid_rows, columns=columns),
        error_dataframe=pd.DataFrame(
            error_rows, columns=columns + ["erros_detectados"]
        ),
        duplicate_dataframe=pd.DataFrame(
            duplicate_rows, columns=columns + ["linha_original_duplicada"]
        ),
        issues=all_issues,
        metrics=metrics,
    )
