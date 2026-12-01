"""Interface de linha de comando (CLI) do DataBridge.

Permite gerar um CSV 100% fictício (se necessário) e executar o pipeline ETL
completo (extração, enriquecimento IBGE, tratamento, validação e métricas).
"""

from __future__ import annotations

import argparse
from pathlib import Path

from databridge.config import DEFAULT_LOG_PATH, SAMPLE_DATA_PATH
from databridge.etl.pipeline import PipelineExecutionResult, run_etl_pipeline
from databridge.generators.sample_data import save_sample_csv
from databridge.integrations.ibge_client import IBGEConsultationClient
from databridge.logging_config import create_pipeline_logger


def run_cli_pipeline(
    csv_path: Path = SAMPLE_DATA_PATH,
    generate_if_missing: bool = True,
    total_records: int = 30,
    log_file: Path | None = DEFAULT_LOG_PATH,
    ibge_client: IBGEConsultationClient | None = None,
) -> PipelineExecutionResult:
    """Prepara o arquivo de amostra (opcional) e executa o pipeline ETL completo."""
    if generate_if_missing and not csv_path.exists():
        save_sample_csv(csv_path, total_records=total_records)

    logger = create_pipeline_logger(log_file=log_file)
    return run_etl_pipeline(
        csv_path=csv_path,
        ibge_client=ibge_client,
        logger=logger,
    )


def main() -> None:
    """Ponto de entrada via terminal (`python -m databridge.cli`)."""
    parser = argparse.ArgumentParser(
        description="DataBridge — Pipeline ETL com extração, IBGE, tratamento e validação."
    )
    parser.add_argument(
        "--csv",
        type=Path,
        default=SAMPLE_DATA_PATH,
        help="Caminho do arquivo CSV de atendimentos fictícios.",
    )
    parser.add_argument(
        "--registros",
        type=int,
        default=30,
        help="Quantidade de registros fictícios caso o CSV seja gerado automaticamente.",
    )
    args = parser.parse_args()

    result = run_cli_pipeline(csv_path=args.csv, total_records=args.registros)
    metrics = result.validation_report.metrics

    print("\n=== Painel de Qualidade — DataBridge (Terminal) ===")
    print(f"- Execução (run_id):   {result.run_id}")
    print(f"- Tempo total:         {result.duration_ms} ms")
    print(f"- Processados:         {metrics.total_processed}")
    print(f"- Válidos:             {metrics.valid_count}")
    print(f"- Com erros:           {metrics.error_count}")
    print(f"- Duplicidades:        {metrics.duplicate_count}")
    print(f"- Taxa de validade:    {metrics.validity_rate}%")

    if result.validation_report.issues:
        print("\n=== Detalhes dos Erros Encontrados ===")
        for issue in result.validation_report.issues:
            print(
                f"  Linha {issue.row_number} ({issue.attendance_id}) "
                f"[{issue.rule_code}] {issue.message}"
            )


if __name__ == "__main__":
    main()
