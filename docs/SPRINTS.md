# 📋 Planejamento de Sprints — DataBridge

Este documento registra a evolução incremental do projeto **DataBridge**, garantindo rastreabilidade entre decisões técnicas, entregas testadas e commits no GitHub.

---

## Sprint 0 — Fundação, Narrativa & Planejamento *(Concluída — `819931b`)*
- **Objetivo:** Estabelecer o propósito do projeto, documentar a arquitetura conceitual e preparar o repositório Git/GitHub com padrões profissionais.
- **Entregáveis:**
  - `README.md` em formato de storytelling conectando o problema real ao contexto de P&D em saúde.
  - `.gitignore` configurado para Python, ambiente virtual, variáveis sensíveis e frontend futuro.
  - `docs/SPRINTS.md` com o roadmap completo de desenvolvimento.
  - Inicialização do repositório Git e primeiro commit estruturado.

---

## Sprint 1 — Estrutura Base, Dados Fictícios & Extração (ETL - Parte 1) *(Concluída — `6e5f3ee`)*
- **Objetivo:** Montar a estrutura de pastas do backend Python, configurar ambiente isolado, criar gerador de CSV fictício realista (com erros propositais controlados) e integrar a API externa de municípios (IBGE).
- **Entregáveis:**
  - Configuração Python (`pyproject.toml`, `requirements.txt`, `.env.example`) e módulo central `src/databridge/config.py`.
  - Gerador determinístico de dados 100% fictícios em `src/databridge/generators/sample_data.py` e amostra em `data/samples/atendimentos_ficticios.csv`.
  - Extrator de CSV com Pandas em `src/databridge/etl/extractor.py` (suporte a `utf-8-sig`/`utf-8`/`latin-1` e delimitadores `,`/`;`, validação de arquivo e colunas obrigatórias).
  - Cliente HTTP resiliente para API do IBGE em `src/databridge/integrations/ibge_client.py` (cache em memória, tratamento de timeout/erro HTTP e fallback local).
  - CLI demonstrativa em `src/databridge/cli.py`.
  - Suíte de 15 testes unitários em `tests/` passando com `pytest`.
- **Critérios de aceite:**
  - Leitura de CSV via Pandas funcionando e tipada. ✅
  - Consumo da API externa com tratamento de timeout/falhas e cache/fallback. ✅
  - Testes unitários cobrindo extração, geração sintética, CLI e integração IBGE. ✅

---

## Sprint 2 — Tratamento, Validação & Qualidade de Dados (ETL - Parte 2) *(Concluída — `7c6ea44`)*
- **Objetivo:** Implementar o núcleo de saneamento e auditoria de qualidade de dados.
- **Entregáveis:**
  - Padronização de textos, datas (`YYYY-MM-DD`), códigos, valores monetários e formatos em `src/databridge/etl/transformer.py`.
  - Motor de validação de regras obrigatórias, detecção de duplicidades e indicadores de qualidade em `src/databridge/etl/validator.py`.
  - Logs estruturados em JSON por execução (`run_id`) em `src/databridge/logging_config.py`.
  - Orquestrador ETL completo em `src/databridge/etl/pipeline.py` e atualização da CLI em `src/databridge/cli.py`.
  - Suíte expandida para 22 testes automatizados (`tests/test_transformer.py`, `tests/test_validator.py`, `tests/test_pipeline.py` e `tests/test_cli.py`).
- **Critérios de aceite:**
  - Testes unitários validando cada regra de negócio (válidos, inválidos, duplicados e casos de borda). ✅
  - Execução ponta a ponta emitindo logs estruturados e métricas consistentes (`processados = válidos + erros + duplicidades`). ✅

---

## Sprint 3 — PostgreSQL, SQL Analítico & API REST (FastAPI) *(Concluída — `a093135`)*
- **Objetivo:** Persistir execuções, registros tratados e erros no PostgreSQL e expor os recursos via FastAPI.
- **Entregáveis:**
  - `docker-compose.yml` com PostgreSQL 16 + `.env.example` configurado para `psycopg` v3 (e fallback automático para SQLite local em dev).
  - Modelagem relacional SQLAlchemy 2.0 (`importacoes`, `atendimentos_tratados`, `erros_validacao`, `logs_execucao`) em `src/databridge/db/models.py` e repositório em `src/databridge/db/repository.py`.
  - Consultas SQL analíticas para KPIs globais, ranking de erros e resumo por clínica em `src/databridge/db/analytics.py`.
  - API REST FastAPI em `src/databridge/api/` (`upload`, histórico, detalhes, atendimentos filtrados, erros, logs e indicadores SQL).
  - Suíte expandida para 26 testes automatizados (`tests/test_database_and_analytics.py` e `tests/test_api.py`).
- **Critérios de aceite:**
  - Testes de integração da API e persistência passando. ✅

---

## Sprint 4 — Assistente de IA & Relatórios Explicativos *(Concluída — `27826fd`)*
- **Objetivo:** Integrar serviço de IA para analisar erros agregados de uma importação, explicar causas prováveis e sugerir correções práticas em linguagem natural.
- **Entregáveis:**
  - Serviço desacoplado `AIErrorAnalystService` em `src/databridge/ai/error_analyst.py` compatível com API OpenAI Chat Completions (via `AI_API_KEY` / `AI_API_BASE_URL` / `AI_MODEL`) e fallback heurístico determinístico local.
  - Endpoint `POST /api/v1/importacoes/{importacao_id}/analise-ia` na FastAPI retornando resumo executivo, causas prováveis, ações recomendadas, padrões agregados e relatório em Markdown.
  - Suíte expandida para 30 testes automatizados (`tests/test_ai_analyst.py` e `tests/test_api.py`).
- **Critérios de aceite:**
  - Testes automatizados cobrindo o contrato do serviço (LLM simulada, fallback resiliente e lote sem erros) e geração de relatório sem exposição de credenciais. ✅

---

## Sprint 5 — Dashboard Visual, CI/CD & Documentação Final *(Concluída)*
- **Objetivo:** Construir o painel visual em React/Next.js, automatizar testes no GitHub Actions e finalizar a documentação técnica de portfólio.
- **Entregáveis:**
  - Painel React/Next.js + TypeScript em `frontend/` com KPIs (processados, válidos, erros, duplicidades), upload de CSV, simulação de lote em 1 clique, histórico de importações, abas de auditoria (erros, atendimentos, logs, Assistente de IA) e rankings SQL.
  - CORS e endpoint `POST /api/v1/importacoes/simular` adicionados à API FastAPI (`src/databridge/api/app.py`).
  - Containerização completa com `Dockerfile.backend`, `frontend/Dockerfile` e `docker-compose.yml` (`postgres` + `backend` + `frontend`).
  - Pipeline CI/CD atualizado em `.github/workflows/CICD.yml` validando backend Python (`pytest`) e frontend Next.js (`tsc --noEmit` + `next build`).
- **Critérios de aceite:**
  - Suíte backend `pytest` passando integralmente (31/31 testes). ✅
  - Build e validação TypeScript do frontend (`npm run lint` e `npm run build`) concluídos sem erros. ✅
