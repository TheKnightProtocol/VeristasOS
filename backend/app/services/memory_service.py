"""
VeristasOS — SQLite Conversation Memory Service
Provides persistent, sliding-window conversation history management.
"""

import os
import sqlite3
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.services.mongodb_service import mongodb_service_instance

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
DB_PATH = DATA_DIR / "conversations.db"


class MemoryService:
    """SQLite-backed conversation history store."""

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        """Ensure conversation messages table exists."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS conversation_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id TEXT NOT NULL,
                    user_name TEXT NOT NULL DEFAULT 'User',
                    role TEXT NOT NULL,
                    message TEXT NOT NULL,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_conv_id 
                ON conversation_messages(conversation_id)
            """)
            conn.commit()

    def generate_conversation_id(self) -> str:
        """Create a new unique conversation session ID."""
        return f"conv_{uuid.uuid4().hex[:12]}"

    def save_message(
        self,
        conversation_id: str,
        role: str,
        message: str,
        user_name: str = "User",
    ) -> bool:
        """Persist a message turn in conversation memory (MongoDB with SQLite fallback)."""
        if not conversation_id or not message:
            return False

        # If MongoDB is connected, persist to MongoDB cluster
        if mongodb_service_instance.is_connected:
            mongodb_service_instance.save_message(conversation_id, role, message, user_name)

        # Also store to local SQLite as an offline backup / local cache
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    INSERT INTO conversation_messages (conversation_id, user_name, role, message, timestamp)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (conversation_id, user_name, role, message, datetime.utcnow().isoformat()),
                )
                conn.commit()
                return True
        except Exception:
            return False

    def get_recent_history(
        self,
        conversation_id: str,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """Retrieve recent conversation turns (MongoDB first, SQLite fallback)."""
        if not conversation_id:
            return []

        if mongodb_service_instance.is_connected:
            history = mongodb_service_instance.get_recent_history(conversation_id, limit)
            if history:
                return history

        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    SELECT role, message, user_name, timestamp 
                    FROM conversation_messages
                    WHERE conversation_id = ?
                    ORDER BY id DESC
                    LIMIT ?
                    """,
                    (conversation_id, limit),
                )
                rows = cursor.fetchall()
                history = [
                    {
                        "role": row["role"],
                        "message": row["message"],
                        "user_name": row["user_name"],
                        "timestamp": row["timestamp"],
                    }
                    for row in reversed(rows)
                ]
                return history
        except Exception:
            return []

    def clear_conversation(self, conversation_id: str) -> bool:
        """Delete all message turns for a conversation session."""
        if not conversation_id:
            return False

        if mongodb_service_instance.is_connected:
            mongodb_service_instance.clear_conversation(conversation_id)

        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "DELETE FROM conversation_messages WHERE conversation_id = ?",
                    (conversation_id,),
                )
                conn.commit()
                return True
        except Exception:
            return False

    def list_conversations(self, user_name: Optional[str] = None) -> List[Dict[str, Any]]:
        """List distinct active conversations with latest message timestamp, count, title, and snippet."""
        if mongodb_service_instance.is_connected:
            convs = mongodb_service_instance.list_conversations(user_name)
            if convs:
                return convs

        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                query = """
                    SELECT 
                        cm1.conversation_id, 
                        MAX(cm1.timestamp) as last_updated, 
                        COUNT(*) as message_count,
                        cm1.user_name,
                        (
                            SELECT cm2.message FROM conversation_messages cm2 
                            WHERE cm2.conversation_id = cm1.conversation_id AND cm2.role = 'user' 
                            ORDER BY cm2.id ASC LIMIT 1
                        ) as first_user_msg,
                        (
                            SELECT cm3.message FROM conversation_messages cm3 
                            WHERE cm3.conversation_id = cm1.conversation_id 
                            ORDER BY cm3.id DESC LIMIT 1
                        ) as last_msg
                    FROM conversation_messages cm1
                """
                if user_name:
                    query += " WHERE cm1.user_name = ? GROUP BY cm1.conversation_id ORDER BY last_updated DESC"
                    cursor.execute(query, (user_name,))
                else:
                    query += " GROUP BY cm1.conversation_id ORDER BY last_updated DESC"
                    cursor.execute(query)

                rows = cursor.fetchall()
                convs = []
                for row in rows:
                    raw_title = row["first_user_msg"] or row["last_msg"] or "Conversation"
                    title = raw_title.strip().replace("\n", " ")
                    if len(title) > 80:
                        title = title[:77] + "..."
                    raw_snippet = row["last_msg"] or ""
                    snippet = raw_snippet.strip().replace("\n", " ")
                    if len(snippet) > 100:
                        snippet = snippet[:97] + "..."
                    convs.append({
                        "conversation_id": row["conversation_id"],
                        "title": title,
                        "snippet": snippet,
                        "last_updated": row["last_updated"],
                        "message_count": row["message_count"],
                        "user_name": row["user_name"],
                    })
                return convs
        except Exception:
            return []


memory_service_instance = MemoryService()
