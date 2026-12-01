"""Serviço de IA para interpretação de erros e geração de relatórios de qualidade.

Desacoplado do framework web e do provedor de LLM:
- Quando `AI_API_KEY` está configurada, envia um resumo agregado e anônimo
  dos padrões de erro para uma API compatível com Chat Completions.
- Sem chave ou em caso de indisponibilidade externa, ativa automaticamente
  o modo heurístico local para garantir continuidade operacional e testes
  determinísticos.
"""

from __future__ import annotations

import json
from collections import defaultdict
from dataclasses import dataclass
from typing import Sequence

import httpx

from databridge.config import load_settings
from databridge.db.models import ErroValidacao, Importacao

# Base de conhecimento local usada no fallback heurístico para explicar cada regra.
_RULE_GUIDANCE: dict[str, tuple[str, str]] = {
    "CAMPO_OBRIGATORIO_VAZIO": (
        "Registros exportados da origem sem preenchimento de campo obrigatório (ex.: código de clínica ausente).",
        "Configurar validação obrigatória na tela/planilha de origem antes da exportação do CSV.",
    ),
    "DATA_INVALIDA": (
        "Datas fora do calendário válido ou em formato incompatível com os padrões ISO e BR.",
        "Padronizar a coluna de data como YYYY-MM-DD ou DD/MM/YYYY com máscara no sistema emissor.",
    ),
    "VALOR_NAO_NUMERICO": (
        "Valores monetários contendo caracteres textuais ou formatação corrompida.",
        "Garantir exportação numérica limpa (ex.: 180.00 ou 180,00) sem textos na coluna de valor.",
    ),
    "VALOR_NAO_POSITIVO": (
        "Procedimentos lançados com valor negativo ou zerado por falha de digitação ou estorno.",
        "Bloquear lançamentos <= 0 no faturamento ou separar estornos em fluxo próprio antes da carga.",
    ),
    "STATUS_INVALIDO": (
        "Status de atendimento fora do domínio homologado (CONCLUIDO, FATURADO, PENDENTE, CANCELADO).",
        "Aplicar lista suspensa (enum) na origem ou mapear sinônimos antes do envio ao DataBridge.",
    ),
    "IBGE_FORMATO_INVALIDO": (
        "Código de município IBGE com tamanho diferente de 7 dígitos ou caracteres não numéricos.",
        "Validar o código IBGE de 7 dígitos no cadastro da clínica parceira.",
    ),
    "MUNICIPIO_NAO_ENCONTRADO": (
        "Código IBGE de 7 dígitos inexistente na base oficial de localidades.",
        "Sincronizar a tabela auxiliar de municípios da origem com os códigos oficiais do IBGE.",
    ),
}


@dataclass(frozen=True)
class ErrorPatternSummary:
    """Agrupa ocorrências repetidas de uma regra de erro em determinado campo."""

    codigo_regra: str
    campo: str
    total_ocorrencias: int
    exemplos_valores: tuple[str, ...]


@dataclass(frozen=True)
class QualityAIReport:
    """Relatório diagnóstico gerado pelo Assistente de IA sobre uma importação."""

    importacao_id: int
    source: str  # "llm_api", "heuristic_fallback" ou "no_errors"
    model_used: str
    executive_summary: str
    root_causes: tuple[str, ...]
    recommended_actions: tuple[str, ...]
    error_patterns: tuple[ErrorPatternSummary, ...]
    markdown_report: str


def summarize_error_patterns(
    errors: Sequence[ErroValidacao],
) -> list[ErrorPatternSummary]:
    """Consolida erros individuais por `(codigo_regra, campo)` sem duplicar lógica."""
    grouped_counts: dict[tuple[str, str], int] = defaultdict(int)
    grouped_examples: dict[tuple[str, str], list[str]] = defaultdict(list)

    for error in errors:
        key = (error.codigo_regra, error.campo)
        grouped_counts[key] += 1
        raw = error.valor_bruto or "<vazio>"
        if raw not in grouped_examples[key] and len(grouped_examples[key]) < 3:
            grouped_examples[key].append(raw)

    sorted_keys = sorted(
        grouped_counts.keys(),
        key=lambda item: (-grouped_counts[item], item[0], item[1]),
    )

    return [
        ErrorPatternSummary(
            codigo_regra=rule,
            campo=field,
            total_ocorrencias=grouped_counts[(rule, field)],
            exemplos_valores=tuple(grouped_examples[(rule, field)]),
        )
        for rule, field in sorted_keys
    ]


def _render_markdown_report(
    importacao: Importacao,
    executive_summary: str,
    root_causes: Sequence[str],
    recommended_actions: Sequence[str],
    patterns: Sequence[ErrorPatternSummary],
) -> str:
    """Monta relatório executivo legível em Markdown pronto para visualização."""
    lines = [
        f"# Relatório de Qualidade de Dados — Lote #{importacao.id} (`{importacao.arquivo_nome}`)",
        "",
        "## Indicadores do Processamento",
        f"- **Processados:** {importacao.total_processados}",
        f"- **Válidos:** {importacao.total_validos} ({importacao.taxa_validade}%)",
        f"- **Com erros:** {importacao.total_erros}",
        f"- **Duplicidades:** {importacao.total_duplicados}",
        "",
        "## Resumo Executivo",
        executive_summary,
        "",
    ]

    if patterns:
        lines.append("## Padrões de Erro Identificados")
        for pattern in patterns:
            examples = ", ".join(f"`{val}`" for val in pattern.exemplos_valores)
            lines.append(
                f"- **{pattern.codigo_regra}** no campo `{pattern.campo}` "
                f"({pattern.total_ocorrencias}x) — exemplos: {examples}"
            )
        lines.append("")

    if root_causes:
        lines.append("## Causas Prováveis")
        lines.extend(f"- {cause}" for cause in root_causes)
        lines.append("")

    if recommended_actions:
        lines.append("## Ações Recomendadas")
        lines.extend(f"- {action}" for action in recommended_actions)

    return "\n".join(lines).strip()


def _strip_json_fences(raw_text: str) -> str:
    """Remove cercas Markdown ```json ... ``` caso o modelo retorne texto formatado."""
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if len(lines) >= 3:
            cleaned = "\n".join(lines[1:-1]).strip()
    return cleaned


class AIErrorAnalystService:
    """Serviço de diagnóstico inteligente de erros de qualidade de dados."""

    def __init__(
        self,
        api_key: str | None = None,
        api_base_url: str | None = None,
        model: str | None = None,
        timeout_seconds: float | None = None,
        http_client: httpx.Client | None = None,
    ) -> None:
        settings = load_settings()
        self.api_key = settings.ai_api_key if api_key is None else api_key.strip()
        self.api_base_url = (api_base_url or settings.ai_api_base_url).rstrip("/")
        self.model = model or settings.ai_model
        self.timeout_seconds = (
            timeout_seconds
            if timeout_seconds is not None
            else settings.http_timeout_seconds
        )
        self._external_client = http_client

    def _build_llm_prompt(
        self,
        importacao: Importacao,
        patterns: Sequence[ErrorPatternSummary],
    ) -> str:
        """Constrói prompt seguro contendo apenas métricas agregadas e padrões fictícios."""
        patterns_payload = [
            {
                "regra": item.codigo_regra,
                "campo": item.campo,
                "ocorrencias": item.total_ocorrencias,
                "exemplos_brutos": list(item.exemplos_valores),
            }
            for item in patterns
        ]
        context = {
            "arquivo": importacao.arquivo_nome,
            "total_processados": importacao.total_processados,
            "total_validos": importacao.total_validos,
            "total_erros": importacao.total_erros,
            "total_duplicados": importacao.total_duplicados,
            "taxa_validade_percentual": importacao.taxa_validade,
            "padroes_erro": patterns_payload,
        }
        return (
            "Você é um analista especialista em qualidade de dados em sistemas de saúde.\n"
            "Analise o resumo agregado da importação abaixo e responda ESTRITAMENTE em JSON válido "
            "com as chaves: executive_summary (string), root_causes (lista de strings) e "
            "recommended_actions (lista de strings), sempre em português claro e objetivo.\n\n"
            f"Dados do lote:\n{json.dumps(context, ensure_ascii=False, indent=2)}"
        )

    def _call_llm_api(
        self,
        importacao: Importacao,
        patterns: Sequence[ErrorPatternSummary],
    ) -> tuple[str, tuple[str, ...], tuple[str, ...]]:
        """Consulta a API externa compatível com Chat Completions."""
        url = f"{self.api_base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "temperature": 0.2,
            "messages": [
                {
                    "role": "system",
                    "content": "Responda apenas com JSON válido em português do Brasil.",
                },
                {
                    "role": "user",
                    "content": self._build_llm_prompt(importacao, patterns),
                },
            ],
        }

        if self._external_client is not None:
            response = self._external_client.post(
                url, headers=headers, json=payload, timeout=self.timeout_seconds
            )
        else:
            with httpx.Client(timeout=self.timeout_seconds) as client:
                response = client.post(url, headers=headers, json=payload)

        response.raise_for_status()
        body = response.json()
        raw_content = body["choices"][0]["message"]["content"]
        parsed = json.loads(_strip_json_fences(raw_content))

        summary = str(parsed["executive_summary"]).strip()
        causes = tuple(str(item).strip() for item in parsed["root_causes"] if str(item).strip())
        actions = tuple(
            str(item).strip() for item in parsed["recommended_actions"] if str(item).strip()
        )
        if not summary or not causes or not actions:
            raise ValueError("Resposta JSON da IA incompleta.")

        return summary, causes, actions

    def _build_heuristic_report(
        self,
        importacao: Importacao,
        patterns: Sequence[ErrorPatternSummary],
    ) -> QualityAIReport:
        """Gera diagnóstico determinístico baseado nas regras de negócio conhecidas."""
        executive_summary = (
            f"O lote '{importacao.arquivo_nome}' processou {importacao.total_processados} registros, "
            f"atingindo {importacao.taxa_validade}% de validade ({importacao.total_validos} válidos, "
            f"{importacao.total_erros} com erros e {importacao.total_duplicados} duplicidades). "
            f"Foram identificados {len(patterns)} padrões distintos de falha que exigem ajuste na origem."
        )

        root_causes: list[str] = []
        recommended_actions: list[str] = []

        for pattern in patterns:
            cause, action = _RULE_GUIDANCE.get(
                pattern.codigo_regra,
                (
                    f"Inconsistência detectada pela regra {pattern.codigo_regra} no campo '{pattern.campo}'.",
                    f"Revisar o preenchimento do campo '{pattern.campo}' antes de reenviar o lote.",
                ),
            )
            root_causes.append(f"[{pattern.codigo_regra} - {pattern.campo}] {cause}")
            recommended_actions.append(action)

        if importacao.total_duplicados > 0:
            root_causes.append(
                f"[DUPLICIDADE] {importacao.total_duplicados} registros chegaram com identificadores repetidos no mesmo lote."
            )
            recommended_actions.append(
                "Aplicar controle de idempotência ou deduplicação por id_atendimento na rotina de exportação."
            )

        # Remove ações repetidas preservando a ordem original.
        unique_actions = tuple(dict.fromkeys(recommended_actions))
        unique_causes = tuple(root_causes)

        return QualityAIReport(
            importacao_id=importacao.id,
            source="heuristic_fallback",
            model_used="databridge-heuristic-v1",
            executive_summary=executive_summary,
            root_causes=unique_causes,
            recommended_actions=unique_actions,
            error_patterns=tuple(patterns),
            markdown_report=_render_markdown_report(
                importacao=importacao,
                executive_summary=executive_summary,
                root_causes=unique_causes,
                recommended_actions=unique_actions,
                patterns=patterns,
            ),
        )

    def analyze_import(
        self,
        importacao: Importacao,
        errors: Sequence[ErroValidacao],
    ) -> QualityAIReport:
        """Gera análise inteligente e relatório explicativo para uma importação."""
        # Retorno antecipado: evita acionar LLM quando o lote não possui erros de validação.
        if not errors:
            dup_note = (
                f" Contudo, foram filtradas {importacao.total_duplicados} duplicidades."
                if importacao.total_duplicados > 0
                else ""
            )
            summary = (
                f"O lote '{importacao.arquivo_nome}' não apresentou erros de validação "
                f"({importacao.total_validos} de {importacao.total_processados} registros aprovados).{dup_note}"
            )
            actions = (
                (
                    "Revisar geração de IDs na origem para evitar reenvio de registros duplicados.",
                )
                if importacao.total_duplicados > 0
                else ("Nenhuma ação corretiva necessária; manter o padrão atual de envio.",)
            )
            return QualityAIReport(
                importacao_id=importacao.id,
                source="no_errors",
                model_used="none",
                executive_summary=summary,
                root_causes=(),
                recommended_actions=actions,
                error_patterns=(),
                markdown_report=_render_markdown_report(
                    importacao=importacao,
                    executive_summary=summary,
                    root_causes=(),
                    recommended_actions=actions,
                    patterns=(),
                ),
            )

        patterns = summarize_error_patterns(errors)

        if self.api_key:
            try:
                summary, causes, actions = self._call_llm_api(importacao, patterns)
                return QualityAIReport(
                    importacao_id=importacao.id,
                    source="llm_api",
                    model_used=self.model,
                    executive_summary=summary,
                    root_causes=causes,
                    recommended_actions=actions,
                    error_patterns=tuple(patterns),
                    markdown_report=_render_markdown_report(
                        importacao=importacao,
                        executive_summary=summary,
                        root_causes=causes,
                        recommended_actions=actions,
                        patterns=patterns,
                    ),
                )
            except (httpx.HTTPError, KeyError, IndexError, ValueError, TypeError):
                # Em qualquer falha de API externa, garantimos continuidade via fallback local.
                pass

        return self._build_heuristic_report(importacao, patterns)
