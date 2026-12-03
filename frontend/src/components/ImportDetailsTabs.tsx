"use client";

/**
 * Painel com abas para inspecionar uma importação selecionada:
 * atendimentos tratados, erros de validação, logs e diagnóstico do Assistente de IA.
 */

import { useState } from "react";

import type {
  AtendimentoTratado,
  ErroValidacao,
  ImportacaoResumo,
  LogExecucao,
  QualityAIReport,
} from "@/types/databridge";

interface ImportDetailsTabsProps {
  selectedImport: ImportacaoResumo | null;
  attendances: AtendimentoTratado[];
  errors: ErroValidacao[];
  logs: LogExecucao[];
  aiReport: QualityAIReport | null;
  isGeneratingAi: boolean;
  onGenerateAi: () => Promise<void>;
}

type TabKey = "erros" | "atendimentos" | "logs" | "ia";

export function ImportDetailsTabs({
  selectedImport,
  attendances,
  errors,
  logs,
  aiReport,
  isGeneratingAi,
  onGenerateAi,
}: ImportDetailsTabsProps) {
  const [activeTab, setActiveTab] = useState<TabKey>("erros");

  if (!selectedImport) {
    return (
      <section className="panel-card">
        <h2>Auditoria da Importação</h2>
        <p className="muted-text">
          Selecione uma importação no histórico para visualizar registros, erros,
          logs e o diagnóstico do Assistente de IA.
        </p>
      </section>
    );
  }

  return (
    <section className="panel-card">
      <div className="panel-header">
        <div>
          <h2>
            Auditoria — #{selectedImport.id} ({selectedImport.arquivo_nome})
          </h2>
          <p className="muted-text">
            Encoding: <code>{selectedImport.encoding_utilizado}</code> · Separador:{" "}
            <code>{selectedImport.separador_utilizado}</code> · Duração:{" "}
            {selectedImport.duracao_ms} ms
          </p>
        </div>
        <button
          type="button"
          className="btn-primary"
          disabled={isGeneratingAi}
          onClick={async () => {
            setActiveTab("ia");
            await onGenerateAi();
          }}
        >
          {isGeneratingAi
            ? "Analisando com IA..."
            : "Gerar Diagnóstico com IA"}
        </button>
      </div>

      <div className="tabs-bar" role="tablist">
        <button
          type="button"
          className={`tab-btn ${activeTab === "erros" ? "tab-active" : ""}`}
          onClick={() => setActiveTab("erros")}
        >
          Erros ({errors.length})
        </button>
        <button
          type="button"
          className={`tab-btn ${activeTab === "atendimentos" ? "tab-active" : ""}`}
          onClick={() => setActiveTab("atendimentos")}
        >
          Atendimentos Válidos ({attendances.length})
        </button>
        <button
          type="button"
          className={`tab-btn ${activeTab === "logs" ? "tab-active" : ""}`}
          onClick={() => setActiveTab("logs")}
        >
          Logs ({logs.length})
        </button>
        <button
          type="button"
          className={`tab-btn ${activeTab === "ia" ? "tab-active" : ""}`}
          onClick={() => setActiveTab("ia")}
        >
          Assistente de IA
        </button>
      </div>

      {activeTab === "erros" && (
        <div className="table-wrap">
          {errors.length === 0 ? (
            <p className="muted-text">Nenhum erro de validação neste lote.</p>
          ) : (
            <table>
              <thead>
                <tr>
                  <th>Linha</th>
                  <th>ID Atendimento</th>
                  <th>Campo</th>
                  <th>Regra</th>
                  <th>Mensagem</th>
                  <th>Valor Bruto</th>
                </tr>
              </thead>
              <tbody>
                {errors.map((err) => (
                  <tr key={err.id}>
                    <td>{err.numero_linha}</td>
                    <td>{err.id_atendimento}</td>
                    <td>
                      <code>{err.campo}</code>
                    </td>
                    <td>
                      <span className="badge badge-danger">{err.codigo_regra}</span>
                    </td>
                    <td>{err.mensagem}</td>
                    <td>
                      <code>{err.valor_bruto || "<vazio>"}</code>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}

      {activeTab === "atendimentos" && (
        <div className="table-wrap">
          {attendances.length === 0 ? (
            <p className="muted-text">Nenhum atendimento válido nesta importação.</p>
          ) : (
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Clínica</th>
                  <th>Procedimento</th>
                  <th>Data</th>
                  <th>Município / UF (IBGE)</th>
                  <th>Valor (R$)</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {attendances.map((item) => (
                  <tr key={item.id}>
                    <td>{item.id_atendimento}</td>
                    <td>{item.nome_clinica}</td>
                    <td>{item.nome_procedimento}</td>
                    <td>{item.data_atendimento}</td>
                    <td>
                      {item.municipio_oficial
                        ? `${item.municipio_oficial}/${item.uf_oficial}`
                        : item.codigo_municipio_ibge}
                    </td>
                    <td>{item.valor_procedimento.toFixed(2)}</td>
                    <td>
                      <span className="badge">{item.status_atendimento}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}

      {activeTab === "logs" && (
        <div className="logs-list">
          {logs.map((log) => (
            <div key={log.id} className="log-row">
              <span className="badge">{log.etapa}</span>
              <strong>{log.mensagem}</strong>
              <code className="log-details">{log.detalhes_json}</code>
            </div>
          ))}
        </div>
      )}

      {activeTab === "ia" && (
        <div className="ai-panel">
          {!aiReport ? (
            <p className="muted-text">
              Clique em <strong>Gerar Diagnóstico com IA</strong> para interpretar os
              erros deste lote e receber recomendações práticas de correção.
            </p>
          ) : (
            <div className="ai-content">
              <div className="ai-meta">
                <span className="badge">Origem: {aiReport.source}</span>
                <span className="badge">Modelo: {aiReport.model_used}</span>
              </div>
              <p className="ai-summary">{aiReport.executive_summary}</p>

              {aiReport.root_causes.length > 0 && (
                <div>
                  <h3>Causas Prováveis</h3>
                  <ul>
                    {aiReport.root_causes.map((cause) => (
                      <li key={cause}>{cause}</li>
                    ))}
                  </ul>
                </div>
              )}

              <div>
                <h3>Ações Recomendadas</h3>
                <ul>
                  {aiReport.recommended_actions.map((action) => (
                    <li key={action}>{action}</li>
                  ))}
                </ul>
              </div>

              <div>
                <h3>Relatório Markdown</h3>
                <pre className="markdown-box">{aiReport.markdown_report}</pre>
              </div>
            </div>
          )}
        </div>
      )}
    </section>
  );
}
