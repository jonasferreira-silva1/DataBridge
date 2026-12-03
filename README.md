# 🌉 DataBridge — Integração, Automação e Qualidade de Dados

> *“Em sistemas de gestão em saúde, um dado errado ou perdido nunca é apenas um erro de planilha — é um indicador distorcido, um faturamento travado ou uma decisão clínica e operacional tomada no escuro.”*

---

## 📖 A História por Trás do DataBridge

Imagine o cotidiano de uma clínica ou rede de saúde que cresce rápido.

Todos os dias, chegam informações de lugares diferentes:
- Planilhas **CSV** enviadas por unidades ou parceiros com atendimentos e procedimentos;
- Tabelas cadastrais com códigos de municípios desatualizados ou nomes digitados fora do padrão;
- Registros duplicados, campos obrigatórios em branco, datas invertidas e identificadores inconsistentes.

Na prática, alguém da equipe acaba abrindo planilhas manualmente, conferindo linha por linha, cruzando códigos em sites externos e corrigindo erros no braço antes de tentar subir os dados para o sistema de gestão. Esse trabalho manual consome horas, não deixa rastreabilidade confiável e, pior: **o mesmo erro volta a acontecer na semana seguinte porque ninguém enxerga o padrão por trás das falhas.**

Foi observando exatamente esse tipo de gargalo operacional no ecossistema de **Healthtech** que nasceu o **DataBridge**.

### Por que estamos construindo este projeto?

O **DataBridge** é um projeto de portfólio desenvolvido com foco na vaga de **Analista de P&D Júnior na MV**, empresa referência em tecnologia e sistemas de gestão para a saúde.

A proposta aqui não é construir “mais um CRUD”, mas sim uma **Prova de Conceito (PoC) realista e bem documentada**, capaz de demonstrar na prática como **Pesquisa & Desenvolvimento** resolve dores reais de operação:

1. **Investigar** um problema recorrente de integração e qualidade de dados;
2. **Arquitetar** um pipeline automatizado de ponta a ponta (ETL + API + Banco de Dados);
3. **Garantir rastreabilidade e governança**, utilizando **exclusivamente dados fictícios/sintéticos** (em total alinhamento com boas práticas de privacidade e **LGPD**);
4. **Aplicar Inteligência Artificial com propósito real**: não como enfeite, mas como um assistente técnico que interpreta os erros encontrados, explica o motivo da falha e sugere correções acionáveis para o time.

---

## ⚙️ Como o DataBridge Funciona na Prática

O fluxo da plataforma simula a jornada completa de entrada, saneamento, persistência e análise de dados em saúde:

```text
[1. Extração]       CSV fictício (clínicas, procedimentos, atendimentos)
        │
        ▼
[2. Integração]     Consulta a API externa (ex.: dados oficiais de municípios)
        │
        ▼
[3. Tratamento]     Python + Pandas padronizam campos, formatos e removem duplicidades
        │
        ▼
[4. Validação]      Motor de regras separa registros válidos, inválidos e duplicados
        │
        ▼
[5. Armazenamento]  PostgreSQL persiste dados tratados, histórico, erros e logs
        │
        ▼
[6. Automação]      Processamento automatizado com rastreabilidade por execução
        │
        ▼
[7. IA Analítica]   Serviço de IA interpreta erros e gera relatórios de qualidade
```

### Indicadores e Capacidades Planejadas

- **Painel de Qualidade dos Dados:** acompanhamento de métricas por importação (ex.: *Registros Processados*, *Registros Válidos*, *Registros com Erros*, *Duplicidades*);
- **Upload e Processamento de CSV:** ingestão padronizada e automatizada;
- **Histórico de Importações e Logs:** auditoria completa do que aconteceu em cada execução;
- **API REST para Consulta:** acesso estruturado aos registros tratados, erros e indicadores;
- **Assistente de IA:** explicação em linguagem clara dos erros detectados e recomendações de correção.

> 🔒 **Privacidade e LGPD:** nenhum dado real de paciente, profissional ou instituição é utilizado. Todos os datasets do projeto são 100% fictícios e gerados exclusivamente para simulação técnica.

---

## 🎯 Aderência Direta à Vaga de Analista P&D Júnior (MV)

| Competência / Requisito | Como o DataBridge demonstra na prática |
| :--- | :--- |
| **Python e Automações** | Pipeline modular de extração, padronização e validação |
| **SQL e Bancos de Dados** | Modelagem relacional no PostgreSQL e consultas de indicadores |
| **ETL** | Fluxo completo de Extract, Transform & Load com métricas de qualidade |
| **Integração de APIs** | API REST própria com FastAPI + consumo de API externa |
| **Inteligência Artificial** | Análise inteligente de erros e geração de relatórios explicativos |
| **RPA e Automação** | Execução automatizada de ingestão e registro de logs |
| **Pesquisa & Desenvolvimento** | Construção iterativa de uma PoC funcional orientada a problema real |
| **Documentação** | Storytelling, arquitetura, histórico por Sprints e decisões técnicas |
| **Governança e LGPD** | Dados 100% fictícios, rastreabilidade por lote e controle de logs |

---

## 🛠️ Stack Tecnológica Planejada

| Tecnologia | Papel no Projeto |
| :--- | :--- |
| **Python** | Extração, regras de tratamento, validação e orquestração |
| **Pandas** | Manipulação, limpeza e deduplicação de dados tabulares |
| **FastAPI** | Exposição da API REST para upload, consultas e histórico |
| **PostgreSQL** | Armazenamento relacional dos dados tratados, logs e auditoria |
| **SQL** | Consultas analíticas e cálculo de indicadores de qualidade |
| **Docker** | Padronização e containerização do ambiente |
| **GitHub Actions** | Automação de testes, qualidade de código e CI/CD |
| **API de IA** | Interpretação de falhas e geração de relatórios de qualidade |
| **React / Next.js** | Painel visual para acompanhamento das importações e KPIs |

---

## 🗺️ Desenvolvimento por Sprints

Este projeto está sendo construído de forma incremental, orientada a testes e com commits documentados a cada entrega:

- **Sprint 0 — Fundação, Narrativa & Arquitetura** *(Concluída)*
  Estrutura inicial do repositório, documentação em storytelling, `.gitignore` e planejamento das Sprints.
- **Sprint 1 — Estrutura, Extração & Enriquecimento (ETL Parte 1)** *(Concluída)*
  Estrutura Python (`src/databridge`), gerador de datasets 100% fictícios, extração resiliente de CSV com Pandas, integração com a API pública de municípios do IBGE (com cache e fallback) e 15 testes automatizados com `pytest`.
- **Sprint 2 — Tratamento, Validação & Qualidade (ETL Parte 2)** *(Concluída)*
  Padronização de textos, datas e valores (`transformer.py`), detecção de duplicidades, regras de validação com relatório por campo (`validator.py`), logs estruturados em JSON (`logging_config.py`), orquestrador ETL (`pipeline.py`) e 22 testes automatizados com `pytest`.
- **Sprint 3 — Banco de Dados PostgreSQL & API REST (FastAPI)** *(Concluída)*
  Containerização do PostgreSQL (`docker-compose.yml`), modelagem relacional SQLAlchemy 2.0 (`importacoes`, `atendimentos_tratados`, `erros_validacao`, `logs_execucao`), consultas SQL analíticas, API REST FastAPI (`upload`, histórico, registros, erros, logs e indicadores) e 26 testes automatizados passando.
- **Sprint 4 — Inteligência Artificial Aplicada à Qualidade** *(Concluída)*
  Assistente de IA desacoplado (`error_analyst.py`) com integração compatível com Chat Completions + fallback heurístico determinístico, endpoint `POST /api/v1/importacoes/{id}/analise-ia`, geração de relatório em Markdown e 30 testes automatizados passando.
- **Sprint 5 — Dashboard Visual, Automação CI/CD & Entrega Final** *(Concluída)*
  Painel interativo em React/Next.js (`frontend/`) conectado à FastAPI (CORS + simulação em 1 clique + upload CSV + histórico + abas de auditoria e Assistente de IA), `Dockerfile.backend`, `frontend/Dockerfile`, `docker-compose.yml` completo, CI/CD backend+frontend no GitHub Actions e suíte de testes validada.

> 📌 **Compromisso de transparência técnica:** cada tecnologia e funcionalidade do projeto foi efetivamente implementada e validada por testes automatizados e build real.

---

## ▶️ Como Executar Localmente (Projeto Completo)

### Opção 1 — Tudo via Docker Compose (PostgreSQL + FastAPI + Next.js)

```powershell
docker compose up --build
```
- **Dashboard Next.js:** `http://localhost:3000`
- **API FastAPI (Swagger):** `http://localhost:8000/docs`
- **PostgreSQL:** `localhost:5432`

### Opção 2 — Execução Local (Desenvolvimento)

```powershell
# 1. Backend Python
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 2. Executar testes automatizados do backend
pytest

# 3. Iniciar API FastAPI
$env:PYTHONPATH="src"
uvicorn databridge.api.main:app --reload

# 4. Em outro terminal, iniciar o Dashboard Next.js
cd frontend
npm install
npm run dev
```

---

## 👤 Autor

**Jonas Silva**
- GitHub: [@jonasferreira-silva1](https://github.com/jonasferreira-silva1)
