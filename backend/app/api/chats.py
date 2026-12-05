from __future__ import annotations

from typing import List, Optional
from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, UploadFile

from app.core.jobs import job_manager
from app.database.repository import ChatRepository
from app.models.analytics import JobStatus
from app.models.message import ChatMetadata
from app.services.pipeline import run_import_pipeline

router = APIRouter(prefix="/api", tags=["chats"])
repo = ChatRepository()


@router.post("/chats/import", response_model=JobStatus)
async def import_chats(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(...),
    tz_offset_minutes: Optional[int] = Form(default=None),
) -> JobStatus:
    if not files:
        raise HTTPException(status_code=400, detail="Не выбраны JSON-файлы для импорта.")

    file_tuples = []
    for f in files:
        content = await f.read()
        file_tuples.append((f.filename or "export.json", content))

    job_id = job_manager.create_job()
    background_tasks.add_task(
        run_import_pipeline,
        job_id=job_id,
        files=file_tuples,
        repo=repo,
        tz_offset_minutes=tz_offset_minutes,
    )
    status = job_manager.get(job_id)
    assert status is not None
    return status


@router.get("/jobs/{job_id}", response_model=JobStatus)
def get_job_status(job_id: str) -> JobStatus:
    status = job_manager.get(job_id)
    if not status:
        raise HTTPException(status_code=404, detail="Задача не найдена.")
    return status


@router.post("/jobs/{job_id}/cancel")
def cancel_job(job_id: str) -> dict:
    ok = job_manager.cancel(job_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Задача не найдена.")
    return {"cancelled": True, "job_id": job_id}


@router.get("/chats", response_model=List[ChatMetadata])
def list_chats() -> List[ChatMetadata]:
    return repo.list_chats()


@router.get("/chats/{chat_id}", response_model=ChatMetadata)
def get_chat(chat_id: str) -> ChatMetadata:
    chat = repo.get_chat(chat_id)
    if not chat:
        raise HTTPException(status_code=404, detail="Переписка не найдена.")
    return chat


@router.delete("/chats/{chat_id}")
def delete_chat(chat_id: str) -> dict:
    deleted = repo.delete_chat(chat_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Переписка не найдена.")
    return {"deleted": True, "chat_id": chat_id}


@router.delete("/database")
def clear_database() -> dict:
    repo.clear_database()
    return {"cleared": True}
