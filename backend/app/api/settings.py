from __future__ import annotations

from fastapi import APIRouter

from app.core.config import AnalyzerConfig, load_config, save_user_config

router = APIRouter(prefix="/api", tags=["settings"])


@router.get("/config", response_model=AnalyzerConfig)
def get_config() -> AnalyzerConfig:
    return load_config()


@router.put("/config", response_model=AnalyzerConfig)
def update_config(cfg: AnalyzerConfig) -> AnalyzerConfig:
    return save_user_config(cfg)
