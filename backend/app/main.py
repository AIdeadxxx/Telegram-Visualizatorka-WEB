from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import analytics, chats, explorer, settings
from app.database.schema import init_db


def create_app() -> FastAPI:
    init_db()
    app = FastAPI(
        title="Telegram Analyzer Local API",
        version="1.0.0",
        description="Локальный аналитический движок переписок Telegram без отправки данных во внешние сервисы.",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://127.0.0.1:5173",
            "http://localhost:5173",
            "http://127.0.0.1:4173",
            "http://localhost:4173",
            "tauri://localhost",
            "http://tauri.localhost",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(chats.router)
    app.include_router(analytics.router)
    app.include_router(explorer.router)
    app.include_router(settings.router)

    @app.get("/api/health")
    def health() -> dict:
        return {"status": "ok", "local_only": True}

    return app


app = create_app()
