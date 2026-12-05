from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.api import analytics, chats, explorer
from app.database.repository import ChatRepository
from app.main import create_app
from tests.test_stage2_core import _build_synthetic_export


def test_api_import_analytics_and_explorer(tmp_path: Path):
    db_path = tmp_path / "api_test.db"
    test_repo = ChatRepository(db_path=db_path)

    # Point routers to isolated temporary SQLite DB
    chats.repo = test_repo
    analytics.repo = test_repo
    explorer.repo = test_repo

    app = create_app()
    client = TestClient(app)

    export_bytes = json.dumps(_build_synthetic_export()).encode("utf-8")
    resp = client.post(
        "/api/chats/import",
        files=[("files", ("result.json", export_bytes, "application/json"))],
        data={"tz_offset_minutes": "0"},
    )
    assert resp.status_code == 200
    job = resp.json()
    job_id = job["job_id"]

    # BackgroundTasks executes synchronously in TestClient before returning
    status_resp = client.get(f"/api/jobs/{job_id}")
    assert status_resp.status_code == 200
    status_data = status_resp.json()
    assert status_data["status"] == "completed"
    chat_id = status_data["chat_id"]
    assert chat_id == "999111"

    chats_resp = client.get("/api/chats")
    assert chats_resp.status_code == 200
    assert len(chats_resp.json()) == 1

    ov = client.get(f"/api/chats/{chat_id}/overview")
    assert ov.status_code == 200
    assert ov.json()["statistics"]["total_user_messages"] == 9

    sess = client.get(f"/api/chats/{chat_id}/sessions?gap_hours=2")
    assert sess.status_code == 200
    assert sess.json()["total_sessions"] == 4

    msgs = client.get(f"/api/chats/{chat_id}/messages?q=задач")
    assert msgs.status_code == 200
    assert msgs.json()["total"] == 2

    del_resp = client.delete(f"/api/chats/{chat_id}")
    assert del_resp.status_code == 200
    assert client.get("/api/chats").json() == []
