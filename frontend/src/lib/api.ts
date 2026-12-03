/**
 * Cliente HTTP centralizado para comunicação com a API FastAPI do DataBridge.
 * Concentra tratamento de erros e URL base em um único helper reutilizável.
 */

import type {
  AtendimentoTratado,
  ErroValidacao,
  ImportacaoResumo,
  IndicatorsDashboard,
  LogExecucao,
  QualityAIReport,
} from "@/types/databridge";

const API_BASE_URL = (
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"
).replace(/\/$/, "");

/** Helper genérico que valida status HTTP e extrai detalhes de erro da FastAPI. */
async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    cache: "no-store",
  });

  if (!response.ok) {
    let errorDetail = `Erro HTTP ${response.status}`;
    try {
      const payload = (await response.json()) as { detail?: string };
      if (payload.detail) {
        errorDetail = payload.detail;
      }
    } catch {
      // Mantém mensagem HTTP padrão caso o corpo não seja JSON.
    }
    throw new Error(errorDetail);
  }

  return (await response.json()) as T;
}

export function fetchIndicators(): Promise<IndicatorsDashboard> {
  return requestJson<IndicatorsDashboard>("/api/v1/indicadores");
}

export function fetchImports(limit = 20): Promise<ImportacaoResumo[]> {
  return requestJson<ImportacaoResumo[]>(`/api/v1/importacoes?limit=${limit}`);
}

export function uploadCsvFile(file: File): Promise<ImportacaoResumo> {
  const formData = new FormData();
  formData.append("file", file);
  return requestJson<ImportacaoResumo>("/api/v1/importacoes/upload", {
    method: "POST",
    body: formData,
  });
}

export function simulateSampleImport(
  totalRecords = 30
): Promise<ImportacaoResumo> {
  return requestJson<ImportacaoResumo>(
    `/api/v1/importacoes/simular?total_records=${totalRecords}`,
    { method: "POST" }
  );
}

export function fetchAttendances(
  importacaoId: number,
  statusFilter?: string
): Promise<AtendimentoTratado[]> {
  const query = statusFilter
    ? `?status_atendimento=${encodeURIComponent(statusFilter)}`
    : "";
  return requestJson<AtendimentoTratado[]>(
    `/api/v1/importacoes/${importacaoId}/atendimentos${query}`
  );
}

export function fetchErrors(importacaoId: number): Promise<ErroValidacao[]> {
  return requestJson<ErroValidacao[]>(
    `/api/v1/importacoes/${importacaoId}/erros`
  );
}

export function fetchLogs(importacaoId: number): Promise<LogExecucao[]> {
  return requestJson<LogExecucao[]>(
    `/api/v1/importacoes/${importacaoId}/logs`
  );
}

export function generateAiAnalysis(
  importacaoId: number
): Promise<QualityAIReport> {
  return requestJson<QualityAIReport>(
    `/api/v1/importacoes/${importacaoId}/analise-ia`,
    { method: "POST" }
  );
}
