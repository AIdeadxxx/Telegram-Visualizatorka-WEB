from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from app.database.schema import get_connection, init_db
from app.models.message import ChatMetadata, NormalizedMessage, ParticipantInfo


class ChatRepository:
    """Local SQLite persistence for chats, messages, and cached analytics."""

    def __init__(self, db_path: Optional[Path] = None) -> None:
        self.db_path = db_path
        init_db(self.db_path)

    def _conn(self) -> sqlite3.Connection:
        return get_connection(self.db_path)

    def save_chat_and_messages(
        self,
        chat_id: str,
        name: str,
        chat_type: str,
        source_format: str,
        messages: List[NormalizedMessage],
        warnings: List[str],
        file_hash: str,
        batch_size: int = 2000,
    ) -> ChatMetadata:
        imported_at = datetime.now(timezone.utc).isoformat()
        user_msgs = [m for m in messages if m.message_type == "message"]
        service_msgs = [m for m in messages if m.message_type == "service"]

        participant_counts: Dict[str, Tuple[str, int]] = {}
        for m in user_msgs:
            sid = m.sender_id or f"name:{m.sender_name}"
            prev_name, prev_cnt = participant_counts.get(sid, (m.sender_name, 0))
            participant_counts[sid] = (m.sender_name or prev_name, prev_cnt + 1)

        total_user = len(user_msgs)
        participants_list = sorted(
            [
                ParticipantInfo(
                    sender_id=sid,
                    sender_name=sname,
                    message_count=cnt,
                    percentage=round((cnt / total_user) * 100, 2) if total_user > 0 else 0.0,
                )
                for sid, (sname, cnt) in participant_counts.items()
            ],
            key=lambda p: p.message_count,
            reverse=True,
        )

        sorted_msgs = sorted(messages, key=lambda m: (m.timestamp_unix, m.source_message_id))
        first_ts = sorted_msgs[0].timestamp_unix if sorted_msgs else None
        last_ts = sorted_msgs[-1].timestamp_unix if sorted_msgs else None
        first_iso = sorted_msgs[0].timestamp.isoformat() if sorted_msgs else None
        last_iso = sorted_msgs[-1].timestamp.isoformat() if sorted_msgs else None

        conn = self._conn()
        try:
            # Replace if re-importing same chat_id
            conn.execute("DELETE FROM chats WHERE id = ?", (chat_id,))
            conn.execute(
                """
                INSERT INTO chats (
                    id, name, chat_type, source_format, imported_at,
                    first_message_ts, last_message_ts, first_message_iso, last_message_iso,
                    total_messages, service_messages, participants_json, warnings_json, file_hash
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    chat_id,
                    name,
                    chat_type,
                    source_format,
                    imported_at,
                    first_ts,
                    last_ts,
                    first_iso,
                    last_iso,
                    total_user,
                    len(service_msgs),
                    json.dumps([p.model_dump() for p in participants_list], ensure_ascii=False),
                    json.dumps(warnings[:100], ensure_ascii=False),
                    file_hash,
                ),
            )

            if participants_list:
                conn.executemany(
                    "INSERT INTO participants (chat_id, sender_id, sender_name, message_count) VALUES (?, ?, ?, ?)",
                    [(chat_id, p.sender_id, p.sender_name, p.message_count) for p in participants_list],
                )

            insert_sql = """
                INSERT OR IGNORE INTO messages (
                    id, chat_id, source_message_id, source_type, message_type,
                    sender_id, sender_name, timestamp_iso, timestamp_unix,
                    local_date, local_hour, local_weekday,
                    text, has_text, char_count, word_count,
                    media_type, is_forwarded, forwarded_from,
                    reply_to_message_id, service_action, raw_metadata_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """

            for start in range(0, len(sorted_msgs), batch_size):
                chunk = sorted_msgs[start : start + batch_size]
                rows = [
                    (
                        m.id,
                        m.chat_id,
                        m.source_message_id,
                        m.source_type,
                        m.message_type,
                        m.sender_id,
                        m.sender_name,
                        m.timestamp.isoformat(),
                        m.timestamp_unix,
                        m.local_date,
                        m.local_hour,
                        m.local_weekday,
                        m.text,
                        1 if m.has_text else 0,
                        m.char_count,
                        m.word_count,
                        m.media_type,
                        1 if m.is_forwarded else 0,
                        m.forwarded_from,
                        m.reply_to_message_id,
                        m.service_action,
                        json.dumps(m.raw_metadata, ensure_ascii=False),
                    )
                    for m in chunk
                ]
                conn.executemany(insert_sql, rows)

            conn.commit()
        finally:
            conn.close()

        return ChatMetadata(
            id=chat_id,
            name=name,
            chat_type=chat_type,
            source_format=source_format,
            imported_at=imported_at,
            first_message_ts=first_ts,
            last_message_ts=last_ts,
            first_message_iso=first_iso,
            last_message_iso=last_iso,
            total_messages=total_user,
            service_messages=len(service_msgs),
            participants=participants_list,
            warnings_count=len(warnings),
            import_warnings=warnings[:50],
        )

    def list_chats(self) -> List[ChatMetadata]:
        conn = self._conn()
        try:
            rows = conn.execute("SELECT * FROM chats ORDER BY imported_at DESC").fetchall()
            return [self._row_to_chat_meta(r) for r in rows]
        finally:
            conn.close()

    def get_chat(self, chat_id: str) -> Optional[ChatMetadata]:
        conn = self._conn()
        try:
            row = conn.execute("SELECT * FROM chats WHERE id = ?", (chat_id,)).fetchone()
            return self._row_to_chat_meta(row) if row else None
        finally:
            conn.close()

    def delete_chat(self, chat_id: str) -> bool:
        conn = self._conn()
        try:
            cur = conn.execute("DELETE FROM chats WHERE id = ?", (chat_id,))
            conn.commit()
            return cur.rowcount > 0
        finally:
            conn.close()

    def clear_database(self) -> None:
        conn = self._conn()
        try:
            conn.execute("DELETE FROM analysis_cache")
            conn.execute("DELETE FROM messages")
            conn.execute("DELETE FROM participants")
            conn.execute("DELETE FROM chats")
            conn.commit()
            conn.execute("VACUUM")
        finally:
            conn.close()

    def load_messages(
        self,
        chat_id: str,
        include_service: bool = False,
    ) -> List[NormalizedMessage]:
        conn = self._conn()
        try:
            sql = "SELECT * FROM messages WHERE chat_id = ?"
            params: List[Any] = [chat_id]
            if not include_service:
                sql += " AND message_type = 'message'"
            sql += " ORDER BY timestamp_unix ASC, seq ASC"
            rows = conn.execute(sql, params).fetchall()
            return [self._row_to_message(r) for r in rows]
        finally:
            conn.close()

    def get_cached_analysis(
        self, chat_id: str, module_name: str, config_hash: str
    ) -> Optional[Dict[str, Any]]:
        conn = self._conn()
        try:
            row = conn.execute(
                """
                SELECT payload_json FROM analysis_cache
                WHERE chat_id = ? AND module_name = ? AND config_hash = ?
                """,
                (chat_id, module_name, config_hash),
            ).fetchone()
            return json.loads(row["payload_json"]) if row else None
        finally:
            conn.close()

    def set_cached_analysis(
        self, chat_id: str, module_name: str, config_hash: str, payload: Dict[str, Any]
    ) -> None:
        conn = self._conn()
        try:
            conn.execute(
                """
                INSERT OR REPLACE INTO analysis_cache
                (chat_id, module_name, config_hash, computed_at, payload_json)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    chat_id,
                    module_name,
                    config_hash,
                    datetime.now(timezone.utc).isoformat(),
                    json.dumps(payload, ensure_ascii=False),
                ),
            )
            conn.commit()
        finally:
            conn.close()

    def invalidate_cache(self, chat_id: str) -> None:
        conn = self._conn()
        try:
            conn.execute("DELETE FROM analysis_cache WHERE chat_id = ?", (chat_id,))
            conn.commit()
        finally:
            conn.close()

    def query_messages(
        self,
        chat_id: str,
        q: Optional[str] = None,
        sender_id: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        content_type: Optional[str] = None,
        include_service: bool = False,
        around_seq: Optional[int] = None,
        around_source_id: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> Dict[str, Any]:
        conn = self._conn()
        try:
            if around_source_id is not None and around_seq is None:
                row = conn.execute(
                    "SELECT seq FROM messages WHERE chat_id = ? AND source_message_id = ? LIMIT 1",
                    (chat_id, str(around_source_id)),
                ).fetchone()
                if row:
                    around_seq = int(row["seq"])

            if around_seq is not None:
                half = max(10, limit // 2)
                before = conn.execute(
                    """
                    SELECT * FROM messages
                    WHERE chat_id = ? AND seq < ?
                    ORDER BY seq DESC LIMIT ?
                    """,
                    (chat_id, around_seq, half),
                ).fetchall()
                target_and_after = conn.execute(
                    """
                    SELECT * FROM messages
                    WHERE chat_id = ? AND seq >= ?
                    ORDER BY seq ASC LIMIT ?
                    """,
                    (chat_id, around_seq, limit - half),
                ).fetchall()
                combined = list(reversed(before)) + list(target_and_after)
                items = [self._row_to_message_dict(r) for r in combined]
                reply_map = self._resolve_replies(conn, chat_id, items)
                for item in items:
                    rid = item.get("reply_to_message_id")
                    if rid and rid in reply_map:
                        item["reply_preview"] = reply_map[rid]
                return {
                    "items": items,
                    "total": len(items),
                    "offset": 0,
                    "limit": limit,
                    "highlight_seq": around_seq,
                }

            where_clauses = ["chat_id = ?"]
            params: List[Any] = [chat_id]

            if not include_service:
                where_clauses.append("message_type = 'message'")
            if sender_id:
                where_clauses.append("sender_id = ?")
                params.append(sender_id)
            if date_from:
                where_clauses.append("local_date >= ?")
                params.append(date_from)
            if date_to:
                where_clauses.append("local_date <= ?")
                params.append(date_to)
            if q:
                where_clauses.append("LOWER(text) LIKE ?")
                params.append(f"%{q.lower()}%")
            if content_type:
                if content_type == "text":
                    where_clauses.append("has_text = 1 AND media_type IS NULL")
                elif content_type == "media":
                    where_clauses.append("media_type IS NOT NULL")
                elif content_type == "forwarded":
                    where_clauses.append("is_forwarded = 1")
                elif content_type == "reply":
                    where_clauses.append("reply_to_message_id IS NOT NULL")
                else:
                    where_clauses.append("media_type = ?")
                    params.append(content_type)

            where_sql = " AND ".join(where_clauses)
            total = conn.execute(
                f"SELECT COUNT(*) AS cnt FROM messages WHERE {where_sql}", params
            ).fetchone()["cnt"]

            rows = conn.execute(
                f"""
                SELECT * FROM messages
                WHERE {where_sql}
                ORDER BY timestamp_unix ASC, seq ASC
                LIMIT ? OFFSET ?
                """,
                [*params, limit, offset],
            ).fetchall()

            items = [self._row_to_message_dict(r) for r in rows]
            reply_map = self._resolve_replies(conn, chat_id, items)
            for item in items:
                rid = item.get("reply_to_message_id")
                if rid and rid in reply_map:
                    item["reply_preview"] = reply_map[rid]

            return {
                "items": items,
                "total": int(total),
                "offset": offset,
                "limit": limit,
                "highlight_seq": None,
            }
        finally:
            conn.close()

    def _resolve_replies(
        self, conn: sqlite3.Connection, chat_id: str, items: List[Dict[str, Any]]
    ) -> Dict[str, Dict[str, Any]]:
        reply_ids = list({str(i["reply_to_message_id"]) for i in items if i.get("reply_to_message_id")})
        if not reply_ids:
            return {}
        placeholders = ",".join("?" for _ in reply_ids)
        rows = conn.execute(
            f"""
            SELECT source_message_id, sender_name, text, media_type, seq
            FROM messages
            WHERE chat_id = ? AND source_message_id IN ({placeholders})
            """,
            [chat_id, *reply_ids],
        ).fetchall()
        return {
            str(r["source_message_id"]): {
                "source_message_id": str(r["source_message_id"]),
                "sender_name": r["sender_name"],
                "text": (r["text"] or "")[:140],
                "media_type": r["media_type"],
                "seq": int(r["seq"]),
            }
            for r in rows
        }

    @staticmethod
    def _row_to_chat_meta(row: sqlite3.Row) -> ChatMetadata:
        participants = [
            ParticipantInfo.model_validate(p)
            for p in json.loads(row["participants_json"] or "[]")
        ]
        warnings = json.loads(row["warnings_json"] or "[]")
        return ChatMetadata(
            id=row["id"],
            name=row["name"],
            chat_type=row["chat_type"],
            source_format=row["source_format"],
            imported_at=row["imported_at"],
            first_message_ts=row["first_message_ts"],
            last_message_ts=row["last_message_ts"],
            first_message_iso=row["first_message_iso"],
            last_message_iso=row["last_message_iso"],
            total_messages=int(row["total_messages"]),
            service_messages=int(row["service_messages"]),
            participants=participants,
            warnings_count=len(warnings),
            import_warnings=warnings,
        )

    @staticmethod
    def _row_to_message(row: sqlite3.Row) -> NormalizedMessage:
        return NormalizedMessage(
            id=row["id"],
            source_message_id=row["source_message_id"],
            chat_id=row["chat_id"],
            source_type=row["source_type"],
            message_type=row["message_type"],
            sender_id=row["sender_id"],
            sender_name=row["sender_name"],
            timestamp=datetime.fromisoformat(row["timestamp_iso"]),
            timestamp_unix=int(row["timestamp_unix"]),
            local_date=row["local_date"],
            local_hour=int(row["local_hour"]),
            local_weekday=int(row["local_weekday"]),
            text=row["text"],
            has_text=bool(row["has_text"]),
            char_count=int(row["char_count"]),
            word_count=int(row["word_count"]),
            media_type=row["media_type"],
            is_forwarded=bool(row["is_forwarded"]),
            forwarded_from=row["forwarded_from"],
            reply_to_message_id=row["reply_to_message_id"],
            service_action=row["service_action"],
            raw_metadata=json.loads(row["raw_metadata_json"] or "{}"),
            seq=int(row["seq"]),
        )

    @staticmethod
    def _row_to_message_dict(row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "seq": int(row["seq"]),
            "id": row["id"],
            "source_message_id": row["source_message_id"],
            "message_type": row["message_type"],
            "sender_id": row["sender_id"],
            "sender_name": row["sender_name"],
            "timestamp_iso": row["timestamp_iso"],
            "timestamp_unix": int(row["timestamp_unix"]),
            "local_date": row["local_date"],
            "text": row["text"],
            "has_text": bool(row["has_text"]),
            "char_count": int(row["char_count"]),
            "word_count": int(row["word_count"]),
            "media_type": row["media_type"],
            "is_forwarded": bool(row["is_forwarded"]),
            "forwarded_from": row["forwarded_from"],
            "reply_to_message_id": row["reply_to_message_id"],
            "service_action": row["service_action"],
        }
