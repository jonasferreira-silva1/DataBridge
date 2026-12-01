"""Módulo de tratamento e padronização de dados tabulares (Transform).

Responsável por limpar espaços extras, padronizar caixa de textos e códigos,
converter datas para o padrão ISO (YYYY-MM-DD) e normalizar valores monetários
antes da etapa de validação de regras de negócio.
"""

from __future__ import annotations

import re
from datetime import datetime

import pandas as pd

from databridge.config import ACCEPTED_DATE_FORMATS

# Preposições mantidas em minúsculo ao formatar nomes próprios em português.
_PT_CONNECTORS: frozenset[str] = frozenset({"da", "das", "de", "do", "dos", "e"})

# Expressão regular para colapsar múltiplos espaços em branco em um único espaço.
_MULTI_SPACE_RE = re.compile(r"\s+")


def clean_text(value: object) -> str:
    """Remove espaços nas extremidades e colapsa espaços internos duplicados."""
    if value is None or pd.isna(value):
        return ""
    return _MULTI_SPACE_RE.sub(" ", str(value)).strip()


def format_title_pt(value: object) -> str:
    """Padroniza nomes em Title Case preservando preposições da língua portuguesa."""
    cleaned = clean_text(value)
    if not cleaned:
        return ""

    words = cleaned.lower().split(" ")
    formatted_words = [
        word if (idx > 0 and word in _PT_CONNECTORS) else word.capitalize()
        for idx, word in enumerate(words)
    ]
    return " ".join(formatted_words)


def normalize_upper_code(value: object) -> str:
    """Limpa e padroniza códigos e status para letras maiúsculas."""
    return clean_text(value).upper()


def normalize_date_iso(
    raw_date: object,
    accepted_formats: tuple[str, ...] = ACCEPTED_DATE_FORMATS,
) -> str | None:
    """Converte uma data textual em formato ISO (`YYYY-MM-DD`) ou retorna `None`.

    Testa uniformemente os formatos aceitos sem gerar exceções para valores ruins,
    permitindo que o validador identifique a falha e preserve o valor original.
    """
    cleaned = clean_text(raw_date)
    if not cleaned:
        return None

    for date_format in accepted_formats:
        try:
            parsed = datetime.strptime(cleaned, date_format)
            return parsed.strftime("%Y-%m-%d")
        except ValueError:
            continue

    return None


def normalize_decimal_value(raw_value: object) -> float | None:
    """Converte strings monetárias (ex.: '180.00', '180,50', 'R$ 95,00') em float."""
    cleaned = clean_text(raw_value)
    if not cleaned:
        return None

    # Remove prefixo monetário comum em planilhas e ajusta separador decimal brasileiro.
    sanitized = cleaned.replace("R$", "").replace("r$", "").strip()
    if "," in sanitized and "." in sanitized:
        # Formato brasileiro com milhar (ex.: "1.250,50") -> remove ponto e troca vírgula.
        sanitized = sanitized.replace(".", "").replace(",", ".")
    elif "," in sanitized:
        sanitized = sanitized.replace(",", ".")

    try:
        return round(float(sanitized), 2)
    except ValueError:
        return None


def transform_dataframe(dataframe: pd.DataFrame) -> pd.DataFrame:
    """Aplica padronização completa em cópia do DataFrame sem mutar a entrada.

    Preserva o número da linha original (`numero_linha`, iniciando em 1 para o
    primeiro registro de dados) e cria colunas normalizadas auxiliares para que
    a etapa de validação tenha acesso tanto ao valor tratado quanto ao bruto.
    """
    transformed = dataframe.copy()

    # Número da linha de dados (1-based) facilita localizar falhas na planilha de origem.
    transformed["numero_linha"] = range(1, len(transformed) + 1)

    upper_columns = (
        "id_atendimento",
        "codigo_clinica",
        "codigo_procedimento",
        "status_atendimento",
    )
    for col in upper_columns:
        if col in transformed.columns:
            transformed[col] = transformed[col].map(normalize_upper_code)

    title_columns = ("nome_clinica", "nome_procedimento")
    for col in title_columns:
        if col in transformed.columns:
            transformed[col] = transformed[col].map(format_title_pt)

    if "codigo_municipio_ibge" in transformed.columns:
        transformed["codigo_municipio_ibge"] = transformed[
            "codigo_municipio_ibge"
        ].map(clean_text)

    if "data_atendimento" in transformed.columns:
        transformed["data_atendimento_raw"] = transformed["data_atendimento"].map(
            clean_text
        )
        transformed["data_atendimento_iso"] = transformed[
            "data_atendimento_raw"
        ].map(normalize_date_iso)

    if "valor_procedimento" in transformed.columns:
        transformed["valor_procedimento_raw"] = transformed["valor_procedimento"].map(
            clean_text
        )
        transformed["valor_procedimento_num"] = transformed[
            "valor_procedimento_raw"
        ].map(normalize_decimal_value)

    return transformed
