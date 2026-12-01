"""Gerador de dados 100% fictícios para simulação de atendimentos em saúde.

Importante (LGPD e Governança):
Nenhum dado real de paciente, médico ou unidade de saúde é utilizado aqui.
Todos os identificadores, nomes de clínicas e valores são sintéticos e gerados
de forma determinística para permitir testes reproduzíveis de ETL e qualidade.
"""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

from databridge.config import REQUIRED_CSV_COLUMNS

# Catálogo fictício de clínicas parceiras usado na simulação.
_FICTIONAL_CLINICS: tuple[tuple[str, str, str], ...] = (
    ("CLN-001", "Clínica Vida Plena Sul", "2611606"),
    ("CLN-002", "Centro Médico Horizonte", "3550308"),
    ("CLN-003", "Instituto Saúde Integrada", "3304557"),
    ("CLN-004", "Policlínica Esperança Norte", "3106200"),
    ("CLN-005", "Núcleo Diagnóstico Atlântico", "2927408"),
)

# Tabela fictícia de procedimentos e valores base de referência.
_FICTIONAL_PROCEDURES: tuple[tuple[str, str, float], ...] = (
    ("PROC-101", "Consulta Clínica Geral", 180.00),
    ("PROC-204", "Exame Hemograma Completo", 65.50),
    ("PROC-309", "Eletrocardiograma", 140.00),
    ("PROC-412", "Ultrassonografia Abdominal", 260.00),
    ("PROC-518", "Retorno Ambulatorial", 95.00),
)

_VALID_STATUSES: tuple[str, ...] = ("CONCLUIDO", "FATURADO", "PENDENTE")


def _build_valid_record(index: int, rng: random.Random) -> dict[str, str]:
    """Cria um registro fictício consistente de atendimento ambulatorial."""
    clinic_code, clinic_name, ibge_code = rng.choice(_FICTIONAL_CLINICS)
    proc_code, proc_name, base_value = rng.choice(_FICTIONAL_PROCEDURES)
    attendance_date = date(2026, 1, 1) + timedelta(days=rng.randint(0, 120))
    status = rng.choice(_VALID_STATUSES)

    return {
        "id_atendimento": f"ATD-{index:04d}",
        "codigo_clinica": clinic_code,
        "nome_clinica": clinic_name,
        "codigo_procedimento": proc_code,
        "nome_procedimento": proc_name,
        "data_atendimento": attendance_date.strftime("%Y-%m-%d"),
        "codigo_municipio_ibge": ibge_code,
        "valor_procedimento": f"{base_value:.2f}",
        "status_atendimento": status,
    }


def _apply_controlled_anomaly(
    record: dict[str, str],
    anomaly_type: str,
) -> dict[str, str]:
    """Aplica uma anomalia controlada ao registro para simular falhas reais de origem.

    Manter as variações em um único ponto facilita a leitura e evita múltiplos
    blocos condicionais espalhados pela geração em lote.
    """
    mutated = record.copy()

    # Mapeamento uniforme das falhas simuladas que serão tratadas/validadas na Sprint 2.
    if anomaly_type == "whitespace_and_case":
        mutated["nome_clinica"] = f"  {mutated['nome_clinica'].lower()}  "
        mutated["status_atendimento"] = f" {mutated['status_atendimento'].lower()} "
    elif anomaly_type == "br_date_format":
        year, month, day = mutated["data_atendimento"].split("-")
        mutated["data_atendimento"] = f"{day}/{month}/{year}"
    elif anomaly_type == "missing_clinic_code":
        mutated["codigo_clinica"] = ""
    elif anomaly_type == "invalid_ibge_code":
        mutated["codigo_municipio_ibge"] = "9999999"
    elif anomaly_type == "negative_value":
        mutated["valor_procedimento"] = "-50.00"
    elif anomaly_type == "invalid_date":
        mutated["data_atendimento"] = "2026-99-45"

    return mutated


def generate_sample_records(
    total_records: int = 50,
    seed: int = 42,
) -> list[dict[str, str]]:
    """Gera uma lista determinística de registros fictícios com anomalias controladas.

    Args:
        total_records: Quantidade total de linhas desejadas no lote.
        seed: Semente para reprodutibilidade dos dados nos testes.

    Returns:
        Lista de dicionários representando linhas de um CSV de atendimentos.
    """
    if total_records <= 0:
        raise ValueError("total_records deve ser maior que zero.")

    rng = random.Random(seed)
    records: list[dict[str, str]] = []

    # Sequência cíclica de anomalias para garantir cobertura previsível em amostras pequenas.
    anomaly_cycle = (
        "whitespace_and_case",
        "br_date_format",
        "missing_clinic_code",
        "invalid_ibge_code",
        "negative_value",
        "invalid_date",
    )

    for idx in range(1, total_records + 1):
        # A cada 7 registros, inserimos uma duplicidade exata do registro anterior (quando existir).
        if idx > 1 and idx % 7 == 0:
            records.append(records[-1].copy())
            continue

        record = _build_valid_record(idx, rng)

        # A cada 5 registros, aplicamos uma anomalia controlada para testes de qualidade.
        if idx % 5 == 0:
            anomaly_kind = anomaly_cycle[(idx // 5 - 1) % len(anomaly_cycle)]
            record = _apply_controlled_anomaly(record, anomaly_kind)

        records.append(record)

    return records


def save_sample_csv(
    output_path: str | Path,
    total_records: int = 50,
    seed: int = 42,
    encoding: str = "utf-8",
    delimiter: str = ",",
) -> Path:
    """Gera e grava um arquivo CSV fictício no caminho informado."""
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)

    records = generate_sample_records(total_records=total_records, seed=seed)

    with destination.open("w", encoding=encoding, newline="") as csv_file:
        writer = csv.DictWriter(
            csv_file,
            fieldnames=list(REQUIRED_CSV_COLUMNS),
            delimiter=delimiter,
        )
        writer.writeheader()
        writer.writerows(records)

    return destination
