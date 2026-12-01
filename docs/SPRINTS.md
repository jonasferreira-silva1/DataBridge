# 📋 Planejamento de Sprints — DataBridge

Este documento registra a evolução incremental do projeto **DataBridge**, garantindo rastreabilidade entre decisões técnicas, entregas testadas e commits no GitHub.

---

## Sprint 0 — Fundação, Narrativa & Planejamento *(Em andamento)*
- **Objetivo:** Estabelecer o propósito do projeto, documentar a arquitetura conceitual e preparar o repositório Git/GitHub com padrões profissionais.
- **Entregáveis:**
  - `README.md` em formato de storytelling conectando o problema real ao contexto de P&D em saúde.
  - `.gitignore` configurado para Python, ambiente virtual, variáveis sensíveis e frontend futuro.
  - `docs/SPRINTS.md` com o roadmap completo de desenvolvimento.
  - Inicialização do repositório Git e primeiro commit estruturado.

---

## Sprint 1 — Estrutura Base, Dados Fictícios & Extração (ETL - Parte 1)
- **Objetivo:** Montar a estrutura de pastas do backend Python, configurar ambiente isolado, criar gerador de CSV fictício realista (com erros propositais controlados) e integrar a API externa de municípios (ex.: IBGE).
- **Critérios de aceite:**
  - Leitura de CSV via Pandas funcionando e tipada.
  - Consumo da API externa com tratamento de timeout/falhas e cache/fallback.
  - Testes unitários cobrindo extração e integração.

---

## Sprint 2 — Tratamento, Validação & Qualidade de Dados (ETL - Parte 2)
- **Objetivo:** Implementar o núcleo de saneamento e auditoria de qualidade de dados.
- **Entregáveis:**
  - Padronização de textos, datas, códigos e formatos.
  - Detecção e contabilização de duplicidades.
  - Motor de validação de regras obrigatórias e inconsistências, gerando relatório estruturado por linha/campo.
  - Logs estruturados de execução.
- **Critérios de aceite:**
  - Testes unitários validando cada regra de negócio (válidos, inválidos, duplicados e casos de borda).

---

## Sprint 3 — PostgreSQL, SQL Analítico & API REST (FastAPI)
- **Objetivo:** Persistir execuções, registros tratados e erros no PostgreSQL e expor os recursos via FastAPI.
- **Entregáveis:**
  - Modelagem relacional (`importacoes`, `atendimentos_tratados`, `erros_validacao`, `logs_execucao`) e `docker-compose.yml` com PostgreSQL.
  - Consultas SQL para KPIs de qualidade.
  - Endpoints FastAPI: upload de CSV, listagem de importações, consulta de registros, consulta de erros e métricas.
- **Critérios de aceite:**
  - Testes de integração da API e persistência passando.

---

## Sprint 4 — Assistente de IA & Relatórios Explicativos
- **Objetivo:** Integrar serviço de IA para analisar erros agregados de uma importação, explicar causas prováveis e sugerir correções práticas em linguagem natural.
- **Entregáveis:**
  - Camada de serviço de IA desacoplada (com tratamento seguro de chave via `.env` e modo fallback/mock para testes automatizados).
  - Endpoint de análise/relatório inteligente por importação.
- **Critérios de aceite:**
  - Testes automatizados cobrindo o contrato do serviço e geração de relatório sem exposição de credenciais.

---

## Sprint 5 — Dashboard Visual, CI/CD & Documentação Final
- **Objetivo:** Construir o painel visual em React/Next.js, automatizar testes no GitHub Actions e finalizar a documentação técnica de portfólio.
- **Entregáveis:**
  - Dashboard com KPIs (processados, válidos, erros, duplicidades), upload de CSV, histórico, visualização de erros e painel do Assistente de IA.
  - Workflow `.github/workflows/ci.yml` rodando lint e testes.
  - Dockerização completa e guia de execução rápida.
