from __future__ import annotations

import threading
import uuid
from typing import Dict, List, Optional

from app.models.analytics import JobStatus


STAGE_LABELS = {
    1: "Импорт и разбор JSON",
    2: "Нормализация сообщений и дат",
    3: "Расчёт базовой статистики",
    4: "Анализ времени, сессий и серий",
    5: "Текстовый анализ (RU/UK)",
    6: "Поиск Bright Moments",
    7: "Сохранение результатов в SQLite",
}


class JobCancelledError(Exception):
    """Raised when the user cancels a running import/analysis job."""


class JobManager:
    """Thread-safe tracker for multi-stage import & analysis progress and cancellation."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._jobs: Dict[str, JobStatus] = {}
        self._cancel_flags: Dict[str, threading.Event] = {}

    def create_job(self) -> str:
        job_id = str(uuid.uuid4())
        with self._lock:
            self._jobs[job_id] = JobStatus(
                job_id=job_id,
                status="pending",
                stage=1,
                total_stages=7,
                stage_label=STAGE_LABELS[1],
                progress_percent=0.0,
            )
            self._cancel_flags[job_id] = threading.Event()
        return job_id

    def update(
        self,
        job_id: str,
        stage: int,
        progress_percent: float,
        chat_id: Optional[str] = None,
        status: str = "running",
        warnings: Optional[List[str]] = None,
        error: Optional[str] = None,
    ) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                return
            job.stage = stage
            job.stage_label = STAGE_LABELS.get(stage, job.stage_label)
            job.progress_percent = round(min(100.0, max(0.0, progress_percent)), 1)
            job.status = status  # type: ignore[assignment]
            if chat_id is not None:
                job.chat_id = chat_id
            if warnings is not None:
                job.warnings = warnings
            if error is not None:
                job.error = error

    def cancel(self, job_id: str) -> bool:
        with self._lock:
            ev = self._cancel_flags.get(job_id)
            job = self._jobs.get(job_id)
            if not ev or not job:
                return False
            ev.set()
            if job.status in ("pending", "running"):
                job.status = "cancelled"
            return True

    def check_cancelled(self, job_id: str) -> None:
        ev = self._cancel_flags.get(job_id)
        if ev is not None and ev.is_set():
            raise JobCancelledError("Операция отменена пользователем.")

    def get(self, job_id: str) -> Optional[JobStatus]:
        with self._lock:
            job = self._jobs.get(job_id)
            return job.model_copy() if job else None


job_manager = JobManager()
