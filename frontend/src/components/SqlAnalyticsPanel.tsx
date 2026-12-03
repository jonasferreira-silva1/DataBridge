/**
 * Painel de métricas SQL analíticas: ranking de erros mais frequentes e
 * volume consolidado de procedimentos por clínica fictícia.
 */

import type { ClinicSummary, TopErrorRule } from "@/types/databridge";

interface SqlAnalyticsPanelProps {
  topErrors: TopErrorRule[];
  clinicSummary: ClinicSummary[];
}

const formatCurrency = (value: number): string =>
  new Intl.NumberFormat("pt-BR", {
    style: "currency",
    currency: "BRL",
  }).format(value);

export function SqlAnalyticsPanel({
  topErrors,
  clinicSummary,
}: SqlAnalyticsPanelProps) {
  return (
    <section className="analytics-grid">
      <article className="panel-card">
        <h2>Ranking SQL de Regras de Erro</h2>
        {topErrors.length === 0 ? (
          <p className="muted-text">Sem erros acumulados até o momento.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Regra</th>
                  <th>Campo</th>
                  <th>Ocorrências</th>
                </tr>
              </thead>
              <tbody>
                {topErrors.map((err) => (
                  <tr key={`${err.codigo_regra}-${err.campo}`}>
                    <td>
                      <code>{err.codigo_regra}</code>
                    </td>
                    <td>{err.campo}</td>
                    <td>{err.total_ocorrencias}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </article>

      <article className="panel-card">
        <h2>Resumo SQL por Clínica Fictícia</h2>
        {clinicSummary.length === 0 ? (
          <p className="muted-text">Nenhum atendimento válido consolidado ainda.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Clínica</th>
                  <th>Atendimentos</th>
                  <th>Valor Total</th>
                </tr>
              </thead>
              <tbody>
                {clinicSummary.map((clinic) => (
                  <tr key={clinic.codigo_clinica}>
                    <td>
                      <strong>{clinic.codigo_clinica}</strong> — {clinic.nome_clinica}
                    </td>
                    <td>{clinic.total_atendimentos}</td>
                    <td>{formatCurrency(clinic.valor_total)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </article>
    </section>
  );
}
