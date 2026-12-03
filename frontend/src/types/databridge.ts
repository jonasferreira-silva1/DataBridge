/**
 * Contratos TypeScript espelhando os schemas Pydantic da API FastAPI.
 * Manter tipos alinhados evita erros silenciosos ao consumir os endpoints.
 */

export interface ImportacaoResumo {
  id: number;
  run_id: string;
  arquivo_nome: string;
  encoding_utilizado: string;
  separador_utilizado: string;
  total_processados: number;
  total_validos: number;
  total_erros: number;
  total_duplicados: number;
  taxa_validade: number;
  duracao_ms: number;
  criado_em: string;
}

export interface AtendimentoTratado {
  id: number;
  importacao_id: number;
  numero_linha: number;
  id_atendimento: string;
  codigo_clinica: string;
  nome_clinica: string;
  codigo_procedimento: string;
  nome_procedimento: string;
  data_atendimento: string;
  codigo_municipio_ibge: string;
  municipio_oficial: string;
  uf_oficial: string;
  valor_procedimento: number;
  status_atendimento: string;
}

export interface ErroValidacao {
  id: number;
  importacao_id: number;
  numero_linha: number;
  id_atendimento: string;
  campo: string;
  codigo_regra: string;
  mensagem: string;
  valor_bruto: string;
}

export interface LogExecucao {
  id: number;
  importacao_id: number;
  etapa: string;
  nivel: string;
  mensagem: string;
  detalhes_json: string;
  registrado_em: string;
}

export interface OverallKpis {
  total_importacoes: number;
  total_processados: number;
  total_validos: number;
  total_erros: number;
  total_duplicados: number;
  taxa_validade_media: number;
}

export interface TopErrorRule {
  codigo_regra: string;
  campo: string;
  total_ocorrencias: number;
}

export interface ClinicSummary {
  codigo_clinica: string;
  nome_clinica: string;
  total_atendimentos: number;
  valor_total: number;
}

export interface IndicatorsDashboard {
  kpis_globais: OverallKpis;
  principais_erros: TopErrorRule[];
  resumo_clinicas: ClinicSummary[];
}

export interface ErrorPattern {
  codigo_regra: string;
  campo: string;
  total_ocorrencias: number;
  exemplos_valores: string[];
}

export interface QualityAIReport {
  importacao_id: number;
  source: string;
  model_used: string;
  executive_summary: string;
  root_causes: string[];
  recommended_actions: string[];
  error_patterns: ErrorPattern[];
  markdown_report: string;
}
