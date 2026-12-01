"""Ponto de entrada ASGI padrão para execução via Uvicorn (`databridge.api.main:app`)."""

from __future__ import annotations

from databridge.api.app import create_app

app = create_app()
