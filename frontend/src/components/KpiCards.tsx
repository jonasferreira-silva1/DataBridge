/**
 * Cartões de indicadores de qualidade (KPIs) exibidos no topo do painel.
 */

import type { OverallKpis } from "@/types/databridge";

interface KpiCardsProps {
  kpis: OverallKpis;
}

const formatNumber = (value: number): string =>
  new Intl.NumberFormat("pt-BR").format(value);

export function KpiCards({ kpis }: KpiCardsProps) {
  const cards = [
    {
      label: "Registros Processados",
      value: formatNumber(kpis.total_processados),
      helper: `${formatNumber(kpis.total_importacoes)} importações registradas`,
      tone: "neutral",
    },
    {
      label: "Registros Válidos",
      value: formatNumber(kpis.total_validos),
      helper: `${kpis.taxa_validade_media.toFixed(1)}% de taxa média de validade`,
      tone: "success",
    },
    {
      label: "Registros com Erros",
      value: formatNumber(kpis.total_erros),
      helper: "Falhas estruturais ou de regra",
      tone: "danger",
    },
    {
      label: "Duplicidades",
      value: formatNumber(kpis.total_duplicados),
      helper: "Bloqueadas automaticamente no ETL",
      tone: "warning",
    },
  ] as const;

  return (
    <section className="kpi-grid" aria-label="Indicadores de Qualidade dos Dados">
      {cards.map((card) => (
        <article key={card.label} className={`kpi-card kpi-${card.tone}`}>
          <span className="kpi-label">{card.label}</span>
          <strong className="kpi-value">{card.value}</strong>
          <span className="kpi-helper">{card.helper}</span>
        </article>
      ))}
    </section>
  );
}
