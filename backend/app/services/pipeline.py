from __future__ import annotations

import hashlib
from typing import List, Optional, Tuple

from app.analytics.sessions import compute_sessions
from app.analytics.statistics import compute_statistics
from app.analytics.streaks import compute_streaks
from app.analytics.text_analysis import compute_text_analysis
from app.analytics.time_analysis import compute_time_analysis
from app.core.config import AnalyzerConfig, load_config
from app.core.jobs import JobCancelledError, job_manager
from app.database.repository import ChatRepository
from app.models.message import ChatMetadata
from app.normalizer.message_normalizer import MessageNormalizer
from app.parser.telegram_json import TelegramDesktopJsonParser


def run_import_pipeline(
    job_id: str,
    files: List[Tuple[str, bytes]],
    repo: ChatRepository,
    tz_offset_minutes: Optional[int] = None,
    cfg: Optional[AnalyzerConfig] = None,
) -> Optional[ChatMetadata]:
    """Execute staged import, normalization, precomputation, and SQLite persistence."""
    config = cfg or load_config()
    effective_tz = (
        tz_offset_minutes
        if tz_offset_minutes is not None
        else config.time_analysis.timezone_offset_minutes
    )

    try:
        # Stage 1: Import & JSON parse
        job_manager.check_cancelled(job_id)
        job_manager.update(job_id, stage=1, progress_percent=10.0)
        parser = TelegramDesktopJsonParser()
        raw_result = parser.parse_files(files)

        hasher = hashlib.sha256()
        for fname, content in sorted(files, key=lambda x: x[0]):
            hasher.update(fname.encode("utf-8"))
            hasher.update(content)
        file_hash = hasher.hexdigest()[:16]

        # Stage 2: Normalize messages
        job_manager.check_cancelled(job_id)
        job_manager.update(job_id, stage=2, progress_percent=25.0, chat_id=raw_result.chat_id)
        normalizer = MessageNormalizer()
        messages, warnings = normalizer.normalize(raw_result, tz_offset_minutes=effective_tz)

        # Stage 7/persist messages early or at end? Persist messages before caching analytics
        job_manager.check_cancelled(job_id)
        job_manager.update(job_id, stage=3, progress_percent=42.0, warnings=warnings)
        stats = compute_statistics(raw_result.chat_id, messages)

        # Stage 4: Time, sessions, streaks
        job_manager.check_cancelled(job_id)
        job_manager.update(job_id, stage=4, progress_percent=58.0)
        sessions = compute_sessions(
            raw_result.chat_id, messages, gap_hours=config.sessions.default_gap_hours
        )
        time_rep = compute_time_analysis(
            raw_result.chat_id,
            messages,
            periods_cfg=config.time_analysis.periods,
            session_gap_hours=config.sessions.default_gap_hours,
            tz_offset_minutes=effective_tz,
        )
        streaks = compute_streaks(
            raw_result.chat_id, messages, tz_offset_minutes=effective_tz
        )

        # Stage 5: Text analysis
        job_manager.check_cancelled(job_id)
        job_manager.update(job_id, stage=5, progress_percent=74.0)
        text_norm = compute_text_analysis(
            raw_result.chat_id, messages, config.text_analysis, mode="normalized"
        )

        # Stage 6: Bright Moments (optional hook loaded dynamically once Stage 4 module is added)
        job_manager.check_cancelled(job_id)
        job_manager.update(job_id, stage=6, progress_percent=86.0)
        bm_payload = None
        try:
            from app.analytics.highlights import compute_bright_moments  # type: ignore

            bm_report = compute_bright_moments(
                raw_result.chat_id, messages, config.bright_moments
            )
            bm_payload = bm_report.model_dump()
        except ImportError:
            bm_payload = None

        # Stage 7: Save chat, messages & precomputed cache into SQLite
        job_manager.check_cancelled(job_id)
        job_manager.update(job_id, stage=7, progress_percent=94.0)
        chat_meta = repo.save_chat_and_messages(
            chat_id=raw_result.chat_id,
            name=raw_result.chat_name,
            chat_type=raw_result.chat_type,
            source_format=raw_result.source_format,
            messages=messages,
            warnings=warnings,
            file_hash=file_hash,
            batch_size=config.performance.import_batch_size,
        )

        cfg_hash = config.config_hash()
        repo.set_cached_analysis(raw_result.chat_id, "statistics", cfg_hash, stats.model_dump())
        repo.set_cached_analysis(
            raw_result.chat_id,
            f"sessions_{config.sessions.default_gap_hours}",
            cfg_hash,
            sessions.model_dump(),
        )
        repo.set_cached_analysis(
            raw_result.chat_id,
            f"time_{effective_tz}",
            cfg_hash,
            time_rep.model_dump(),
        )
        repo.set_cached_analysis(
            raw_result.chat_id,
            f"streaks_{effective_tz}",
            cfg_hash,
            streaks.model_dump(),
        )
        repo.set_cached_analysis(
            raw_result.chat_id, "text_normalized", cfg_hash, text_norm.model_dump()
        )
        if bm_payload is not None:
            repo.set_cached_analysis(raw_result.chat_id, "bright_moments", cfg_hash, bm_payload)

        job_manager.update(
            job_id,
            stage=7,
            progress_percent=100.0,
            chat_id=chat_meta.id,
            status="completed",
            warnings=warnings,
        )
        return chat_meta

    except JobCancelledError as exc:
        job_manager.update(job_id, stage=1, progress_percent=0.0, status="cancelled", error=str(exc))
        return None
    except Exception as exc:
        job_manager.update(job_id, stage=1, progress_percent=0.0, status="failed", error=str(exc))
        return None
