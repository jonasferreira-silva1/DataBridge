/**
 * Lista lateral/superior do histórico de importações executadas no sistema.
 */

import type { ImportacaoResumo } from "@/types/databridge";

interface ImportHistoryListProps {
  imports: ImportacaoResumo[];
  selectedId: number | null;
  onSelect: (importId: number) => void;
}

export function ImportHistoryList({
  imports,
  selectedId,
  onSelect,
}: ImportHistoryListProps) {
  if (imports.length === 0) {
    return (
      <section className="panel-card">
        <h2>Histórico de Importações</h2>
        <p className="muted-text">
          Nenhuma importação registrada ainda. Envie um CSV ou clique em{" "}
          <strong>Simular Lote Fictício</strong> para começar.
        </p>
      </section>
    );
  }

  return (
    <section className="panel-card">
      <h2>Histórico de Importações</h2>
      <div className="history-list">
        {imports.map((item) => {
          const isActive = item.id === selectedId;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => onSelect(item.id)}
              className={`history-item ${isActive ? "history-item-active" : ""}`}
            >
              <div className="history-item-top">
                <strong>
                  #{item.id} · {item.arquivo_nome}
                </strong>
                <span className="badge">{item.taxa_validade.toFixed(1)}% válidos</span>
              </div>
              <div className="history-item-meta">
                <span>run_id: {item.run_id}</span>
                <span>
                  {item.total_validos}/{item.total_processados} válidos ·{" "}
                  {item.total_erros} erros · {item.total_duplicados} dup.
                </span>
              </div>
            </button>
          );
        })}
      </div>
    </section>
  );
}
