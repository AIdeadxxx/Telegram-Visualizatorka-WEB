from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Optional

from app.core.config import DB_PATH


SCHEMA_SQL = """
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;
PRAGMA synchronous = NORMAL;

CREATE TABLE IF NOT EXISTS chats (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    chat_type TEXT NOT NULL,
    source_format TEXT NOT NULL DEFAULT 'telegram_json',
    imported_at TEXT NOT NULL,
    first_message_ts INTEGER,
    last_message_ts INTEGER,
    first_message_iso TEXT,
    last_message_iso TEXT,
    total_messages INTEGER NOT NULL DEFAULT 0,
    service_messages INTEGER NOT NULL DEFAULT 0,
    participants_json TEXT NOT NULL DEFAULT '[]',
    warnings_json TEXT NOT NULL DEFAULT '[]',
    file_hash TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS participants (
    chat_id TEXT NOT NULL,
    sender_id TEXT NOT NULL,
    sender_name TEXT NOT NULL,
    message_count INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (chat_id, sender_id),
    FOREIGN KEY (chat_id) REFERENCES chats(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS messages (
    seq INTEGER PRIMARY KEY AUTOINCREMENT,
    id TEXT NOT NULL UNIQUE,
    chat_id TEXT NOT NULL,
    source_message_id TEXT NOT NULL,
    source_type TEXT NOT NULL DEFAULT 'telegram_json',
    message_type TEXT NOT NULL,
    sender_id TEXT,
    sender_name TEXT NOT NULL,
    timestamp_iso TEXT NOT NULL,
    timestamp_unix INTEGER NOT NULL,
    local_date TEXT NOT NULL,
    local_hour INTEGER NOT NULL,
    local_weekday INTEGER NOT NULL,
    text TEXT NOT NULL DEFAULT '',
    has_text INTEGER NOT NULL DEFAULT 0,
    char_count INTEGER NOT NULL DEFAULT 0,
    word_count INTEGER NOT NULL DEFAULT 0,
    media_type TEXT,
    is_forwarded INTEGER NOT NULL DEFAULT 0,
    forwarded_from TEXT,
    reply_to_message_id TEXT,
    service_action TEXT,
    raw_metadata_json TEXT NOT NULL DEFAULT '{}',
    FOREIGN KEY (chat_id) REFERENCES chats(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS analysis_cache (
    chat_id TEXT NOT NULL,
    module_name TEXT NOT NULL,
    config_hash TEXT NOT NULL,
    computed_at TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    PRIMARY KEY (chat_id, module_name, config_hash),
    FOREIGN KEY (chat_id) REFERENCES chats(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_messages_chat_ts
    ON messages(chat_id, timestamp_unix, seq);

CREATE INDEX IF NOT EXISTS idx_messages_chat_sender
    ON messages(chat_id, sender_id, timestamp_unix);

CREATE INDEX IF NOT EXISTS idx_messages_chat_date
    ON messages(chat_id, local_date);

CREATE INDEX IF NOT EXISTS idx_messages_chat_source_id
    ON messages(chat_id, source_message_id);

CREATE INDEX IF NOT EXISTS idx_messages_chat_media
    ON messages(chat_id, media_type);
"""


def get_connection(db_path: Optional[Path] = None) -> sqlite3.Connection:
    target = db_path or DB_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: Optional[Path] = None) -> None:
    conn = get_connection(db_path)
    try:
        conn.executescript(SCHEMA_SQL)
        conn.commit()
    finally:
        conn.close()
