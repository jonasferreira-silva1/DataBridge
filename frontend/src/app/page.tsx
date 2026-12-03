"use client";

/**
 * Página principal do painel DataBridge:
 * coordena carga inicial de KPIs SQL, upload/simulação de CSV, histórico
 * de importações, auditoria detalhada e análise inteligente via IA.
 */

import { useCallback, useEffect, useMemo, useState } from "react";

import { ImportDetailsTabs } from "@/components/ImportDetailsTabs";
import { ImportHistoryList } from "@/components/ImportHistoryList";
import { KpiCards } from "@/components/KpiCards";
import { SqlAnalyticsPanel } from "@/components/SqlAnalyticsPanel";
import { UploadPanel } from "@/components/UploadPanel";
import {
  fetchAttendances,
  fetchErrors,
  fetchImports,
  fetchIndicators,
  fetchLogs,
  generateAiAnalysis,
  simulateSampleImport,
  uploadCsvFile,
} from "@/lib/api";
import type {
  AtendimentoTratado,
  ErroValidacao,
  ImportacaoResumo,
  IndicatorsDashboard,
  LogExecucao,
  QualityAIReport,
} from "@/types/databridge";

const EMPTY_INDICATORS: IndicatorsDashboard = {
  kpis_globais: {
    total_importacoes: 0,
    total_processados: 0,
    total_validos: 0,
    total_erros: 0,
    total_duplicados: 0,
    taxa_validade_media: 0,
  },
  principais_erros: [],
  resumo_clinicas: [],
};

export default function HomePage() {
  const [indicators, setIndicators] =
    useState<IndicatorsDashboard>(EMPTY_INDICATORS);
  const [imports, setImports] = useState<ImportacaoResumo[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [attendances, setAttendances] = useState<AtendimentoTratado[]>([]);
  const [errors, setErrors] = useState<ErroValidacao[]>([]);
  const [logs, setLogs] = useState<LogExecucao[]>([]);
  const [aiReport, setAiReport] = useState<QualityAIReport | null>(null);
  const [isProcessing, setIsProcessing] = useState(false);
  const [isGeneratingAi, setIsGeneratingAi] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const loadImportDetails = useCallback(async (importId: number) => {
    const [attList, errList, logList] = await Promise.all([
      fetchAttendances(importId),
      fetchErrors(importId),
      fetchLogs(importId),
    ]);
    setAttendances(attList);
    setErrors(errList);
    setLogs(logList);
    setAiReport(null);
  }, []);

  const refreshDashboard = useCallback(
    async (preferredImportId?: number) => {
      try {
        setErrorMessage(null);
        const [indData, impList] = await Promise.all([
          fetchIndicators(),
          fetchImports(),
        ]);
        setIndicators(indData);
        setImports(impList);

        const targetId = preferredImportId ?? impList[0]?.id ?? null;
        setSelectedId(targetId);
        if (targetId !== null) {
          await loadImportDetails(targetId);
        }
      } catch (err) {
        setErrorMessage(
          err instanceof Error
            ? err.message
            : "Não foi possível carregar os dados da API DataBridge."
        );
      }
    },
    [loadImportDetails]
  );

  useEffect(() => {
    void refreshDashboard();
  }, [refreshDashboard]);

  const handleSelectImport = async (importId: number) => {
    setSelectedId(importId);
    try {
      setErrorMessage(null);
      await loadImportDetails(importId);
    } catch (err) {
      setErrorMessage(
        err instanceof Error ? err.message : "Falha ao carregar detalhes."
      );
    }
  };

  const handleIngest = async (action: () => Promise<ImportacaoResumo>) => {
    setIsProcessing(true);
    setErrorMessage(null);
    try {
      const created = await action();
      await refreshDashboard(created.id);
    } catch (err) {
      setErrorMessage(
        err instanceof Error ? err.message : "Erro ao processar importação."
      );
    } finally {
      setIsProcessing(false);
    }
  };

  const handleGenerateAi = async () => {
    if (selectedId === null) return;
    setIsGeneratingAi(true);
    setErrorMessage(null);
    try {
      const report = await generateAiAnalysis(selectedId);
      setAiReport(report);
    } catch (err) {
      setErrorMessage(
        err instanceof Error ? err.message : "Falha ao gerar relatório com IA."
      );
    } finally {
      setIsGeneratingAi(false);
    }
  };

  const selectedImport = useMemo(
    () => imports.find((item) => item.id === selectedId) ?? null,
    [imports, selectedId]
  );

  return (
    <main className="container">
      <header className="topbar">
        <div>
          <h1>DataBridge — Qualidade e Integração de Dados</h1>
          <p>
            Pipeline ETL automatizado com enriquecimento IBGE, SQL analítico e
            Assistente de IA explicativo.
          </p>
        </div>
        <span className="lgpd-pill">LGPD · 100% Dados Fictícios</span>
      </header>

      {errorMessage && (
        <div className="alert-error" role="alert">
          <strong>Atenção:</strong> {errorMessage}
        </div>
      )}

      <KpiCards kpis={indicators.kpis_globais} />

      <UploadPanel
        isLoading={isProcessing}
        onUploadFile={(file) => handleIngest(() => uploadCsvFile(file))}
        onSimulateSample={() => handleIngest(() => simulateSampleImport(30))}
      />

      <div className="workspace-grid">
        <ImportHistoryList
          imports={imports}
          selectedId={selectedId}
          onSelect={handleSelectImport}
        />

        <ImportDetailsTabs
          selectedImport={selectedImport}
          attendances={attendances}
          errors={errors}
          logs={logs}
          aiReport={aiReport}
          isGeneratingAi={isGeneratingAi}
          onGenerateAi={handleGenerateAi}
        />
      </div>

      <SqlAnalyticsPanel
        topErrors={indicators.principais_erros}
        clinicSummary={indicators.resumo_clinicas}
      />
    </main>
  );
}
