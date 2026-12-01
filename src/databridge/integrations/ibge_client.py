"""Cliente de integração com a API pública de localidades do IBGE.

Responsável por consultar dados oficiais de municípios a partir do código IBGE
e enriquecer os registros extraídos do CSV, mantendo resiliência contra falhas
de rede e evitando requisições repetidas por meio de cache em memória.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

import httpx
import pandas as pd

from databridge.config import DEFAULT_MUNICIPALITY_FALLBACK, load_settings


@dataclass(frozen=True)
class MunicipalityInfo:
    """Representa o resultado da consulta de um município pelo código IBGE."""

    ibge_code: str
    name: str | None
    state: str | None
    source: str  # Exemplos: "api", "cache", "fallback", "not_found", "invalid_code", "unavailable"

    @property
    def found(self) -> bool:
        """Indica se o município foi identificado com nome e UF válidos."""
        return bool(self.name and self.state)


def _extract_uf_from_ibge_payload(payload: dict) -> str | None:
    """Extrai a sigla da UF da estrutura aninhada retornada pela API do IBGE."""
    # Na API v1 do IBGE, a UF fica em microrregiao -> mesorregiao -> UF -> sigla
    # ou, em versões/regiões alternativas, em regiao-imediata -> regiao-intermediaria -> UF -> sigla.
    micro = payload.get("microrregiao") or {}
    meso = micro.get("mesorregiao") or {}
    uf = meso.get("UF") or {}
    if uf.get("sigla"):
        return str(uf["sigla"])

    imediata = payload.get("regiao-imediata") or {}
    intermediaria = imediata.get("regiao-intermediaria") or {}
    uf_alt = intermediaria.get("UF") or {}
    if uf_alt.get("sigla"):
        return str(uf_alt["sigla"])

    return None


class IBGEConsultationClient:
    """Cliente HTTP para consulta e enriquecimento de municípios via API do IBGE."""

    def __init__(
        self,
        base_url: str | None = None,
        timeout_seconds: float | None = None,
        http_client: httpx.Client | None = None,
        fallback_catalog: Mapping[str, tuple[str, str]] | None = None,
    ) -> None:
        settings = load_settings()
        self.base_url = (base_url or settings.ibge_api_base_url).rstrip("/")
        self.timeout_seconds = (
            timeout_seconds
            if timeout_seconds is not None
            else settings.http_timeout_seconds
        )
        # Injeção de dependência permite passar um cliente mockado nos testes automatizados.
        self._external_client = http_client
        self._fallback_catalog = dict(
            fallback_catalog
            if fallback_catalog is not None
            else DEFAULT_MUNICIPALITY_FALLBACK
        )
        # Cache em memória indexado pelo código IBGE de 7 dígitos.
        self._cache: dict[str, MunicipalityInfo] = {}

    def _resolve_from_fallback(self, normalized_code: str) -> MunicipalityInfo | None:
        """Tenta localizar o município no catálogo local de contingência."""
        if normalized_code not in self._fallback_catalog:
            return None

        name, state = self._fallback_catalog[normalized_code]
        info = MunicipalityInfo(
            ibge_code=normalized_code,
            name=name,
            state=state,
            source="fallback",
        )
        self._cache[normalized_code] = info
        return info

    def _fetch_from_api(self, normalized_code: str) -> MunicipalityInfo:
        """Executa a chamada HTTP para a API de localidades do IBGE."""
        url = f"{self.base_url}/municipios/{normalized_code}"

        if self._external_client is not None:
            response = self._external_client.get(url, timeout=self.timeout_seconds)
        else:
            with httpx.Client(timeout=self.timeout_seconds) as client:
                response = client.get(url)

        if response.status_code == 404:
            return MunicipalityInfo(
                ibge_code=normalized_code,
                name=None,
                state=None,
                source="not_found",
            )

        response.raise_for_status()
        payload = response.json()

        # Quando um código não existe, a API do IBGE costuma retornar um objeto vazio {} ou lista vazia [].
        if not isinstance(payload, dict) or not payload.get("nome"):
            return MunicipalityInfo(
                ibge_code=normalized_code,
                name=None,
                state=None,
                source="not_found",
            )

        return MunicipalityInfo(
            ibge_code=normalized_code,
            name=str(payload["nome"]),
            state=_extract_uf_from_ibge_payload(payload),
            source="api",
        )

    def get_municipality(self, ibge_code: str) -> MunicipalityInfo:
        """Consulta um município pelo código IBGE com cache e fallback resiliente."""
        normalized_code = str(ibge_code).strip()

        # Validação rápida antes de gastar uma chamada de rede com código inválido.
        if not normalized_code.isdigit() or len(normalized_code) != 7:
            return MunicipalityInfo(
                ibge_code=normalized_code,
                name=None,
                state=None,
                source="invalid_code",
            )

        if normalized_code in self._cache:
            cached = self._cache[normalized_code]
            return MunicipalityInfo(
                ibge_code=cached.ibge_code,
                name=cached.name,
                state=cached.state,
                source="cache" if cached.source == "api" else cached.source,
            )

        try:
            result = self._fetch_from_api(normalized_code)
            self._cache[normalized_code] = result
            return result
        except (httpx.HTTPError, ValueError):
            # Em caso de timeout, erro de rede ou resposta inválida, recorremos ao fallback.
            fallback_result = self._resolve_from_fallback(normalized_code)
            if fallback_result is not None:
                return fallback_result

            return MunicipalityInfo(
                ibge_code=normalized_code,
                name=None,
                state=None,
                source="unavailable",
            )

    def enrich_dataframe(
        self,
        dataframe: pd.DataFrame,
        code_column: str = "codigo_municipio_ibge",
    ) -> pd.DataFrame:
        """Adiciona colunas oficiais de município e UF sem alterar o DataFrame original."""
        if code_column not in dataframe.columns:
            raise KeyError(
                f"Coluna '{code_column}' não encontrada para enriquecimento via IBGE."
            )

        enriched = dataframe.copy()
        results = [self.get_municipality(code) for code in enriched[code_column]]

        enriched["municipio_nome_oficial"] = [item.name or "" for item in results]
        enriched["uf_oficial"] = [item.state or "" for item in results]
        enriched["fonte_enriquecimento_ibge"] = [item.source for item in results]

        return enriched
