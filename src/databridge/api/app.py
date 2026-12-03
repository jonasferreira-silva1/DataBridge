"""Fábrica da aplicação FastAPI com endpoints REST do DataBridge.

Utilizar uma função `create_app` facilita injetar o banco de dados e o cliente
IBGE nos testes automatizados sem depender de variáveis globais mutáveis.
"""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path
from tempfile import NamedTemporaryFile

from fastapi import Depends, FastAPI, File, HTTPException, Query, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from databridge import __version__
from databridge.ai.error_analyst import AIErrorAnalystService
from databridge.config import load_settings
from databridge.db import analytics, repository
from databridge.db.models import Importacao
from databridge.db.session import create_db_engine, create_session_factory, init_db
from databridge.etl.extractor import ExtractionError
from databridge.etl.pipeline import run_etl_pipeline
from databridge.generators.sample_data import save_sample_csv
from databridge.integrations.ibge_client import IBGEConsultationClient
from databridge.api.schemas import (
    AtendimentoTratadoSchema,
    ErroValidacaoSchema,
    HealthResponse,
    ImportacaoResumoSchema,
    IndicatorsDashboardSchema,
    LogExecucaoSchema,
    QualityAIReportSchema,
)


def _get_import_or_404(session: Session, importacao_id: int) -> Importacao:
    """Busca a importação pelo ID ou dispara erro HTTP 404 padronizado."""
    importacao = repository.get_import_by_id(session, importacao_id)
    if importacao is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Importação com id={importacao_id} não encontrada.",
        )
    return importacao


def create_app(
    database_url: str | None = None,
    ibge_client: IBGEConsultationClient | None = None,
    ai_analyst: AIErrorAnalystService | None = None,
) -> FastAPI:
    """Cria e configura a instância FastAPI com rotas de importação e indicadores."""
    settings = load_settings()
    active_db_url = database_url or settings.database_url
    active_ai_analyst = ai_analyst or AIErrorAnalystService()
    engine = create_db_engine(active_db_url)
    session_factory = create_session_factory(engine)
    init_db(engine)

    app = FastAPI(
        title="DataBridge API",
        version=__version__,
        description=(
            "API REST para ingestão, tratamento, validação e auditoria de dados "
            "fictícios em saúde (PoC P&D)."
        ),
    )

    # Libera acesso do painel React/Next.js configurado em CORS_ORIGINS.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    def _run_and_persist_csv(
        db: Session,
        csv_path: Path,
        display_filename: str,
    ) -> Importacao:
        """Executa o pipeline ETL no arquivo informado e salva tudo atomicamente."""
        try:
            etl_result = run_etl_pipeline(
                csv_path=csv_path,
                ibge_client=ibge_client,
            )
        except ExtractionError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc),
            ) from exc

        return repository.save_pipeline_execution(
            session=db,
            filename=display_filename,
            result=etl_result,
        )

    def get_db() -> Generator[Session, None, None]:
        """Fornece uma sessão de banco por requisição garantindo o fechamento."""
        session = session_factory()
        try:
            yield session
        finally:
            session.close()

    @app.get("/health", response_model=HealthResponse, tags=["Monitoramento"])
    def healthcheck(db: Session = Depends(get_db)) -> HealthResponse:
        """Verifica se a API e a conexão com o banco de dados estão operacionais."""
        db.execute(text("SELECT 1"))
        return HealthResponse(status="ok", database_connected=True)

    @app.post(
        "/api/v1/importacoes/upload",
        response_model=ImportacaoResumoSchema,
        status_code=status.HTTP_201_CREATED,
        tags=["Importações"],
    )
    async def upload_csv(
        file: UploadFile = File(...),
        db: Session = Depends(get_db),
    ) -> Importacao:
        """Recebe um arquivo CSV, executa o pipeline ETL e persiste os resultados."""
        filename = file.filename or "arquivo_sem_nome.csv"
        if not filename.lower().endswith(".csv"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Apenas arquivos com extensão .csv são aceitos.",
            )

        content = await file.read()
        if not content:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="O arquivo CSV enviado está vazio.",
            )

        # Grava em arquivo temporário para reaproveitar exatamente o extrator da Sprint 1.
        temp_path: Path | None = None
        try:
            with NamedTemporaryFile(delete=False, suffix=".csv") as temp_file:
                temp_file.write(content)
                temp_path = Path(temp_file.name)

            return _run_and_persist_csv(
                db=db,
                csv_path=temp_path,
                display_filename=filename,
            )
        finally:
            if temp_path is not None and temp_path.exists():
                temp_path.unlink(missing_ok=True)

    @app.post(
        "/api/v1/importacoes/simular",
        response_model=ImportacaoResumoSchema,
        status_code=status.HTTP_201_CREATED,
        tags=["Importações"],
    )
    def simulate_import(
        total_records: int = Query(default=30, ge=5, le=200),
        seed: int = Query(default=42, ge=1, le=99999),
        db: Session = Depends(get_db),
    ) -> Importacao:
        """Gera um lote CSV 100% fictício e executa o pipeline completo para demonstração."""
        temp_path: Path | None = None
        try:
            with NamedTemporaryFile(delete=False, suffix=".csv") as temp_file:
                temp_path = Path(temp_file.name)

            save_sample_csv(temp_path, total_records=total_records, seed=seed)
            return _run_and_persist_csv(
                db=db,
                csv_path=temp_path,
                display_filename=f"simulacao_ficticia_{total_records}.csv",
            )
        finally:
            if temp_path is not None and temp_path.exists():
                temp_path.unlink(missing_ok=True)

    @app.get(
        "/api/v1/importacoes",
        response_model=list[ImportacaoResumoSchema],
        tags=["Importações"],
    )
    def list_importacoes(
        limit: int = Query(default=20, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
        db: Session = Depends(get_db),
    ) -> list[Importacao]:
        """Lista o histórico das importações executadas."""
        return repository.list_imports(session=db, limit=limit, offset=offset)

    @app.get(
        "/api/v1/importacoes/{importacao_id}",
        response_model=ImportacaoResumoSchema,
        tags=["Importações"],
    )
    def get_importacao(
        importacao_id: int,
        db: Session = Depends(get_db),
    ) -> Importacao:
        """Retorna o resumo e os indicadores de uma importação específica."""
        return _get_import_or_404(db, importacao_id)

    @app.get(
        "/api/v1/importacoes/{importacao_id}/atendimentos",
        response_model=list[AtendimentoTratadoSchema],
        tags=["Registros e Auditoria"],
    )
    def get_atendimentos_importacao(
        importacao_id: int,
        codigo_clinica: str | None = Query(default=None),
        status_atendimento: str | None = Query(default=None),
        limit: int = Query(default=100, ge=1, le=500),
        offset: int = Query(default=0, ge=0),
        db: Session = Depends(get_db),
    ):
        """Lista atendimentos válidos persistidos em uma importação, com filtros."""
        _get_import_or_404(db, importacao_id)
        return repository.list_valid_attendances(
            session=db,
            importacao_id=importacao_id,
            codigo_clinica=codigo_clinica,
            status_atendimento=status_atendimento,
            limit=limit,
            offset=offset,
        )

    @app.get(
        "/api/v1/importacoes/{importacao_id}/erros",
        response_model=list[ErroValidacaoSchema],
        tags=["Registros e Auditoria"],
    )
    def get_erros_importacao(
        importacao_id: int,
        db: Session = Depends(get_db),
    ):
        """Retorna todos os erros de validação identificados na importação."""
        _get_import_or_404(db, importacao_id)
        return repository.list_validation_errors(session=db, importacao_id=importacao_id)

    @app.get(
        "/api/v1/importacoes/{importacao_id}/logs",
        response_model=list[LogExecucaoSchema],
        tags=["Registros e Auditoria"],
    )
    def get_logs_importacao(
        importacao_id: int,
        db: Session = Depends(get_db),
    ):
        """Retorna a trilha de logs de execução registrada para a importação."""
        _get_import_or_404(db, importacao_id)
        return repository.list_execution_logs(session=db, importacao_id=importacao_id)

    @app.get(
        "/api/v1/indicadores",
        response_model=IndicatorsDashboardSchema,
        tags=["Indicadores SQL"],
    )
    def get_indicadores(db: Session = Depends(get_db)) -> IndicatorsDashboardSchema:
        """Consolida KPIs globais, principais regras de erro e resumo por clínica."""
        return IndicatorsDashboardSchema(
            kpis_globais=analytics.fetch_overall_quality_kpis(db),
            principais_erros=analytics.fetch_top_error_rules(db),
            resumo_clinicas=analytics.fetch_clinic_summary(db),
        )

    @app.post(
        "/api/v1/importacoes/{importacao_id}/analise-ia",
        response_model=QualityAIReportSchema,
        tags=["Inteligência Artificial"],
    )
    def generate_ai_error_analysis(
        importacao_id: int,
        db: Session = Depends(get_db),
    ) -> dict:
        """Interpreta os erros de uma importação via IA e gera relatório explicativo."""
        importacao = _get_import_or_404(db, importacao_id)
        errors = repository.list_validation_errors(session=db, importacao_id=importacao_id)
        report = active_ai_analyst.analyze_import(importacao=importacao, errors=errors)

        return {
            "importacao_id": report.importacao_id,
            "source": report.source,
            "model_used": report.model_used,
            "executive_summary": report.executive_summary,
            "root_causes": list(report.root_causes),
            "recommended_actions": list(report.recommended_actions),
            "error_patterns": [
                {
                    "codigo_regra": item.codigo_regra,
                    "campo": item.campo,
                    "total_ocorrencias": item.total_ocorrencias,
                    "exemplos_valores": list(item.exemplos_valores),
                }
                for item in report.error_patterns
            ],
            "markdown_report": report.markdown_report,
        }

    return app
