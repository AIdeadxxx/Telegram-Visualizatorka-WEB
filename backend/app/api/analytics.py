from __future__ import annotations

from typing import Any, Dict, Literal, Optional
from fastapi import APIRouter, HTTPException, Query

from app.analytics.highlights import compute_bright_moments
from app.analytics.sessions import compute_sessions
from app.analytics.statistics import compute_statistics
from app.analytics.streaks import compute_streaks
from app.analytics.text_analysis import compute_text_analysis
from app.analytics.time_analysis import compute_time_analysis
from app.core.config import load_config
from app.database.repository import ChatRepository
from app.models.analytics import (
    BrightMomentsReport,
    SessionsReport,
    StatisticsReport,
    StreaksReport,
    TextAnalysisReport,
    TimeAnalysisReport,
)

router = APIRouter(prefix="/api/chats/{chat_id}", tags=["analytics"])
repo = ChatRepository()


def _ensure_chat_messages(chat_id: str, include_service: bool = False):
    chat = repo.get_chat(chat_id)
    if not chat:
        raise HTTPException(status_code=404, detail="Переписка не найдена.")
    return repo.load_messages(chat_id, include_service=include_service)


@router.get("/statistics", response_model=StatisticsReport)
def get_statistics(chat_id: str) -> StatisticsReport:
    cfg = load_config()
    cfg_hash = cfg.config_hash()
    cached = repo.get_cached_analysis(chat_id, "statistics", cfg_hash)
    if cached:
        return StatisticsReport.model_validate(cached)

    messages = _ensure_chat_messages(chat_id, include_service=True)
    report = compute_statistics(chat_id, messages)
    repo.set_cached_analysis(chat_id, "statistics", cfg_hash, report.model_dump())
    return report


@router.get("/sessions", response_model=SessionsReport)
def get_sessions(
    chat_id: str,
    gap_hours: Optional[float] = Query(default=None, ge=0.25, le=72.0),
) -> SessionsReport:
    cfg = load_config()
    gap = gap_hours if gap_hours is not None else cfg.sessions.default_gap_hours
    cfg_hash = cfg.config_hash()
    cache_key = f"sessions_{gap}"
    cached = repo.get_cached_analysis(chat_id, cache_key, cfg_hash)
    if cached:
        return SessionsReport.model_validate(cached)

    messages = _ensure_chat_messages(chat_id, include_service=False)
    report = compute_sessions(chat_id, messages, gap_hours=gap)
    repo.set_cached_analysis(chat_id, cache_key, cfg_hash, report.model_dump())
    return report


@router.get("/time-analysis", response_model=TimeAnalysisReport)
def get_time_analysis(
    chat_id: str,
    tz_offset_minutes: Optional[int] = Query(default=None, ge=-720, le=840),
) -> TimeAnalysisReport:
    cfg = load_config()
    eff_tz = tz_offset_minutes if tz_offset_minutes is not None else cfg.time_analysis.timezone_offset_minutes
    cfg_hash = cfg.config_hash()
    cache_key = f"time_{eff_tz}"
    cached = repo.get_cached_analysis(chat_id, cache_key, cfg_hash)
    if cached:
        return TimeAnalysisReport.model_validate(cached)

    messages = _ensure_chat_messages(chat_id, include_service=False)
    report = compute_time_analysis(
        chat_id,
        messages,
        periods_cfg=cfg.time_analysis.periods,
        session_gap_hours=cfg.sessions.default_gap_hours,
        tz_offset_minutes=eff_tz,
    )
    repo.set_cached_analysis(chat_id, cache_key, cfg_hash, report.model_dump())
    return report


@router.get("/streaks", response_model=StreaksReport)
def get_streaks(
    chat_id: str,
    tz_offset_minutes: Optional[int] = Query(default=None, ge=-720, le=840),
) -> StreaksReport:
    cfg = load_config()
    eff_tz = tz_offset_minutes if tz_offset_minutes is not None else cfg.time_analysis.timezone_offset_minutes
    cfg_hash = cfg.config_hash()
    cache_key = f"streaks_{eff_tz}"
    cached = repo.get_cached_analysis(chat_id, cache_key, cfg_hash)
    if cached:
        return StreaksReport.model_validate(cached)

    messages = _ensure_chat_messages(chat_id, include_service=False)
    report = compute_streaks(chat_id, messages, tz_offset_minutes=eff_tz)
    repo.set_cached_analysis(chat_id, cache_key, cfg_hash, report.model_dump())
    return report


@router.get("/text-analysis", response_model=TextAnalysisReport)
def get_text_analysis(
    chat_id: str,
    mode: Literal["raw", "normalized"] = Query(default="normalized"),
) -> TextAnalysisReport:
    cfg = load_config()
    cfg_hash = cfg.config_hash()
    cache_key = f"text_{mode}"
    cached = repo.get_cached_analysis(chat_id, cache_key, cfg_hash)
    if cached:
        return TextAnalysisReport.model_validate(cached)

    messages = _ensure_chat_messages(chat_id, include_service=False)
    report = compute_text_analysis(chat_id, messages, cfg.text_analysis, mode=mode)
    repo.set_cached_analysis(chat_id, cache_key, cfg_hash, report.model_dump())
    return report


@router.get("/bright-moments", response_model=BrightMomentsReport)
def get_bright_moments(
    chat_id: str,
    category: Optional[str] = Query(default=None),
    emotional_category: Optional[str] = Query(default=None),
    participant: Optional[str] = Query(default=None),
    date_from: Optional[str] = Query(default=None),
    date_to: Optional[str] = Query(default=None),
    min_score: Optional[float] = Query(default=None, ge=0.0, le=100.0),
    sort_by: Literal["score", "date"] = Query(default="score"),
) -> BrightMomentsReport:
    cfg = load_config()
    cfg_hash = cfg.config_hash()
    cached = repo.get_cached_analysis(chat_id, "bright_moments", cfg_hash)
    if cached:
        report = BrightMomentsReport.model_validate(cached)
    else:
        messages = _ensure_chat_messages(chat_id, include_service=False)
        report = compute_bright_moments(
            chat_id, messages, cfg.bright_moments, time_cfg=cfg.time_analysis
        )
        repo.set_cached_analysis(chat_id, "bright_moments", cfg_hash, report.model_dump())

    filtered = report.moments
    if category:
        filtered = [m for m in filtered if m.category == category]
    if emotional_category:
        filtered = [m for m in filtered if m.emotional_category == emotional_category]
    if participant:
        filtered = [m for m in filtered if participant in m.participants]
    if date_from:
        filtered = [m for m in filtered if m.start_iso[:10] >= date_from]
    if date_to:
        filtered = [m for m in filtered if m.start_iso[:10] <= date_to]
    if min_score is not None:
        filtered = [m for m in filtered if m.score >= min_score]

    if sort_by == "date":
        filtered = sorted(filtered, key=lambda m: m.start_ts, reverse=True)
    else:
        filtered = sorted(filtered, key=lambda m: (m.score, m.start_ts), reverse=True)

    return BrightMomentsReport(
        chat_id=report.chat_id,
        total_detected=report.total_detected,
        tfidf_grouping=report.tfidf_grouping,
        moments=filtered,
        tfidf_periods=report.tfidf_periods,
        recurring_phrases=report.recurring_phrases,
        disclaimer=report.disclaimer,
    )


@router.get("/overview")
def get_overview(chat_id: str) -> Dict[str, Any]:
    stats = get_statistics(chat_id)
    sessions = get_sessions(chat_id, gap_hours=None)
    time_rep = get_time_analysis(chat_id, tz_offset_minutes=None)
    streaks = get_streaks(chat_id, tz_offset_minutes=None)
    text_rep = get_text_analysis(chat_id, mode="normalized")

    top_moments = []
    try:
        from app.analytics.highlights import compute_bright_moments  # type: ignore

        cfg = load_config()
        cfg_hash = cfg.config_hash()
        cached_bm = repo.get_cached_analysis(chat_id, "bright_moments", cfg_hash)
        if cached_bm:
            top_moments = cached_bm.get("moments", [])[:4]
        else:
            msgs = _ensure_chat_messages(chat_id, include_service=False)
            bm_rep = compute_bright_moments(chat_id, msgs, cfg.bright_moments)
            repo.set_cached_analysis(chat_id, "bright_moments", cfg_hash, bm_rep.model_dump())
            top_moments = [m.model_dump() for m in bm_rep.moments[:4]]
    except ImportError:
        top_moments = []

    return {
        "chat": repo.get_chat(chat_id),
        "statistics": stats,
        "sessions_summary": {
            "total_sessions": sessions.total_sessions,
            "avg_duration_seconds": sessions.avg_duration_seconds,
            "median_duration_seconds": sessions.median_duration_seconds,
            "longest_session": sessions.longest_session,
            "longest_pause_seconds": sessions.longest_pause_seconds,
        },
        "periods": time_rep.periods,
        "daily_timeline": time_rep.daily_timeline,
        "monthly_distribution": time_rep.monthly_distribution,
        "streaks": {
            "shared_any": streaks.shared_any,
            "joint_all": streaks.joint_all,
        },
        "top_words": text_rep.top_words[:12],
        "top_emojis": text_rep.top_emojis[:8],
        "top_bright_moments": top_moments,
    }
