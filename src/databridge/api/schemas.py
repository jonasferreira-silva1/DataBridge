"""Schemas Pydantic para contratos de entrada e saída da API REST DataBridge."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class HealthResponse(BaseModel):
    """Resposta padrão do endpoint de verificação de saúde da API e banco."""

    status: str
    database_connected: bool


class ImportacaoResumoSchema(BaseModel):
    """Representa os metadados e KPIs consolidados de uma importação."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    run_id: str
    arquivo_nome: str
    encoding_utilizado: str
    separador_utilizado: str
    total_processados: int
    total_validos: int
    total_erros: int
    total_duplicados: int
    taxa_validade: float
    duracao_ms: float
    criado_em: datetime


class AtendimentoTratadoSchema(BaseModel):
    """Representa um registro fictício validado e persistido no banco."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    importacao_id: int
    numero_linha: int
    id_atendimento: str
    codigo_clinica: str
    nome_clinica: str
    codigo_procedimento: str
    nome_procedimento: str
    data_atendimento: str
    codigo_municipio_ibge: str
    municipio_oficial: str
    uf_oficial: str
    valor_procedimento: float
    status_atendimento: str


class ErroValidacaoSchema(BaseModel):
    """Representa uma falha de validação associada a uma importação."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    importacao_id: int
    numero_linha: int
    id_atendimento: str
    campo: str
    codigo_regra: str
    mensagem: str
    valor_bruto: str


class LogExecucaoSchema(BaseModel):
    """Representa um evento estruturado salvo na trilha de auditoria."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    importacao_id: int
    etapa: str
    nivel: str
    mensagem: str
    detalhes_json: str
    registrado_em: datetime


class OverallKpisSchema(BaseModel):
    """Indicadores globais consolidados a partir de todas as importações."""

    total_importacoes: int
    total_processados: int
    total_validos: int
    total_erros: int
    total_duplicados: int
    taxa_validade_media: float


class TopErrorRuleSchema(BaseModel):
    """Frequência agregada de cada regra de erro violada."""

    codigo_regra: str
    campo: str
    total_ocorrencias: int


class ClinicSummarySchema(BaseModel):
    """Volume e valor faturável consolidado por clínica fictícia."""

    codigo_clinica: str
    nome_clinica: str
    total_atendimentos: int
    valor_total: float


class IndicatorsDashboardSchema(BaseModel):
    """Resposta completa do endpoint analítico de indicadores SQL."""

    kpis_globais: OverallKpisSchema
    principais_erros: list[TopErrorRuleSchema]
    resumo_clinicas: list[ClinicSummarySchema]


class ErrorPatternSchema(BaseModel):
    """Padrão agregado de falhas detectado em uma importação."""

    codigo_regra: str
    campo: str
    total_ocorrencias: int
    exemplos_valores: list[str]


class QualityAIReportSchema(BaseModel):
    """Relatório explicativo e recomendações gerados pelo Assistente de IA."""

    importacao_id: int
    source: str
    model_used: str
    executive_summary: str
    root_causes: list[str]
    recommended_actions: list[str]
    error_patterns: list[ErrorPatternSchema]
    markdown_report: str
