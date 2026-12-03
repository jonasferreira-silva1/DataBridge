"use client";

/**
 * Painel de ingestão de dados: permite enviar um CSV próprio ou rodar uma
 * simulação com lote 100% fictício em um clique para demonstração imediata.
 */

import { useRef, useState } from "react";

interface UploadPanelProps {
  isLoading: boolean;
  onUploadFile: (file: File) => Promise<void>;
  onSimulateSample: () => Promise<void>;
}

export function UploadPanel({
  isLoading,
  onUploadFile,
  onSimulateSample,
}: UploadPanelProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!selectedFile || isLoading) return;

    await onUploadFile(selectedFile);
    setSelectedFile(null);
    if (inputRef.current) {
      inputRef.current.value = "";
    }
  };

  return (
    <section className="panel-card">
      <div className="panel-header">
        <div>
          <h2>Nova Importação ETL</h2>
          <p className="muted-text">
            Envie um CSV com atendimentos fictícios ou execute uma simulação
            automática com anomalias controladas.
          </p>
        </div>
        <button
          type="button"
          className="btn-secondary"
          disabled={isLoading}
          onClick={onSimulateSample}
        >
          {isLoading ? "Processando..." : "Simular Lote Fictício (30 linhas)"}
        </button>
      </div>

      <form className="upload-form" onSubmit={handleSubmit}>
        <input
          ref={inputRef}
          type="file"
          accept=".csv"
          disabled={isLoading}
          onChange={(event) =>
            setSelectedFile(event.target.files?.[0] ?? null)
          }
        />
        <button
          type="submit"
          className="btn-primary"
          disabled={!selectedFile || isLoading}
        >
          {isLoading ? "Executando ETL..." : "Processar CSV"}
        </button>
      </form>
    </section>
  );
}
