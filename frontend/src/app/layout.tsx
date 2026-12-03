import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "DataBridge — Qualidade e Integração de Dados em Saúde",
  description:
    "Painel de monitoramento ETL, indicadores SQL e Assistente de IA com dados 100% fictícios.",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="pt-BR">
      <body>{children}</body>
    </html>
  );
}
