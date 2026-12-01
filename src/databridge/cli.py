"""Interface de linha de comando (CLI) para demonstrar a Sprint 1 do DataBridge.

Permite gerar um CSV 100% fictício, executar a extração via Pandas e
enriquecer os municípios com a API pública do IBGE.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from databridge.config import SAMPLE_DATA_PATH
from databridge.etl.extractor import extract_csv
from databridge.generators.sample_data import save_sample_csv
from databridge.integrations.ibge_client import IBGEConsultationClient


def run_sprint1_pipeline(
    csv_path: Path = SAMPLE_DATA_PATH,
    generate_if_missing: bool = True,
    total_records: int = 30,
) -> dict[str, int | str]:
    """Executa o fluxo completo da Sprint 1: geração opcional, extração e IBGE."""
    if generate_if_missing and not csv_path.exists():
        save_sample_csv(csv_path, total_records=total_records)

    extraction = extract_csv(csv_path)
    ibge_client = IBGEConsultationClient()
    enriched_df = ibge_client.enrich_dataframe(extraction.dataframe)

    municipios_encontrados = int((enriched_df["municipio_nome_oficial"] != "").sum())

    return {
        "arquivo": str(extraction.source_path),
        "linhas_extraidas": extraction.total_rows,
        "encoding": extraction.encoding_used,
        "separador": extraction.separator_used,
        "municipios_enriquecidos": municipios_encontrados,
    }


def main() -> None:
    """Ponto de entrada via terminal (`python -m databridge.cli`)."""
    parser = argparse.ArgumentParser(
        description="DataBridge Sprint 1 — Extração de CSV fictício e enriquecimento IBGE."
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

    summary = run_sprint1_pipeline(csv_path=args.csv, total_records=args.registros)
    print("=== Resumo da Execução (Sprint 1) ===")
    for key, value in summary.items():
        print(f"- {key}: {value}")


if __name__ == "__main__":
    main()
