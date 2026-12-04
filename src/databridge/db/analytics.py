"""Consultas SQL analíticas para indicadores de qualidade e acompanhamento gerencial.

Todas as queries utilizam SQL padrão compatível com PostgreSQL (e SQLite em testes),
permitindo demonstrar agregações, agrupamentos e cálculo de KPIs diretamente no banco.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session


def fetch_overall_quality_kpis(session: Session) -> dict[str, Any]:
    """Calcula os KPIs consolidados de todas as importações registradas via SQL."""
    query = text(
        """
        SELECT
            COUNT(id) AS total_importacoes,
            COALESCE(SUM(total_processados), 0) AS total_processados,
            COALESCE(SUM(total_validos), 0) AS total_validos,
            COALESCE(SUM(total_erros), 0) AS total_erros,
            COALESCE(SUM(total_duplicados), 0) AS total_duplicados
        FROM importacoes
        """
    )
    row = session.execute(query).mappings().one()

    total_processados = int(row["total_processados"])
    total_validos = int(row["total_validos"])
    taxa_media = (
        round((total_validos / total_processados) * 100, 2)
        if total_processados > 0
        else 0.0
    )

    return {
        "total_importacoes": int(row["total_importacoes"]),
        "total_processados": total_processados,
        "total_validos": total_validos,
        "total_erros": int(row["total_erros"]),
        "total_duplicados": int(row["total_duplicados"]),
        "taxa_validade_media": taxa_media,
    }


def fetch_top_error_rules(
    session: Session,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Agrupa e ranqueia as regras de erro mais recorrentes no banco via SQL."""
    query = text(
        """
        SELECT
            codigo_regra,
            campo,
            COUNT(id) AS total_ocorrencias
        FROM erros_validacao
        GROUP BY codigo_regra, campo
        ORDER BY total_ocorrencias DESC, codigo_regra ASC
        LIMIT :limit
        """
    )
    rows = session.execute(query, {"limit": limit}).mappings().all()
    return [
        {
            "codigo_regra": str(item["codigo_regra"]),
            "campo": str(item["campo"]),
            "total_ocorrencias": int(item["total_ocorrencias"]),
        }
        for item in rows
    ]


def fetch_clinic_summary(session: Session) -> list[dict[str, Any]]:
    """Consolida quantidade de atendimentos válidos e valor faturável por clínica."""
    query = text(
        """
        SELECT
            codigo_clinica,
            nome_clinica,
            COUNT(id) AS total_atendimentos,
            ROUND(CAST(COALESCE(SUM(valor_procedimento), 0) AS NUMERIC), 2) AS valor_total
        FROM atendimentos_tratados
        GROUP BY codigo_clinica, nome_clinica
        ORDER BY total_atendimentos DESC, codigo_clinica ASC
        """
    )
    rows = session.execute(query).mappings().all()
    return [
        {
            "codigo_clinica": str(item["codigo_clinica"]),
            "nome_clinica": str(item["nome_clinica"]),
            "total_atendimentos": int(item["total_atendimentos"]),
            "valor_total": float(item["valor_total"]),
        }
        for item in rows
    ]
