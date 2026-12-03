"""
VeristasOS — MongoDB Database Service
Provides persistent, cloud-ready document storage for conversations, analysis audits, and system state.
Includes automatic failover and local SQLite fallback.
"""

from __future__ import annotations

import logging
import os
from datetime import datetime
from typing import Any, Dict, List, Optional

logger = logging.getLogger("veristasos.mongodb")

import sys
try:
    from pymongo import MongoClient, ASCENDING, DESCENDING
    from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
    PYMONGO_AVAILABLE = True
    PYMONGO_IMPORT_ERROR = None
except Exception as e:
    PYMONGO_AVAILABLE = False
    PYMONGO_IMPORT_ERROR = f"{type(e).__name__}: {e} (executable: {sys.executable})"


class MongoDBService:
    """Enterprise-grade MongoDB connector with resilience and failover."""

    def __init__(self):
        self._client: Optional[Any] = None
        self._db: Optional[Any] = None
        self._connected: bool = False
        self._error_message: Optional[str] = None
        self._initialized: bool = False
        self._uri: str = ""
        self._db_name: str = "veristasos"

        self._load_config()

    def _load_config(self):
        """Extract and sanitize MongoDB URI and DB name from environment."""
        raw_uri = os.getenv("MONGODB_URI", "").strip()
        # Handle cases where user enclosed URI in quotes or left it empty
        self._uri = raw_uri.strip('"').strip("'").strip()
        self._db_name = os.getenv("MONGODB_DB_NAME", "veristasos").strip().strip('"').strip("'") or "veristasos"

    @property
    def is_configured(self) -> bool:
        """True if a non-empty MongoDB URI is defined in environment."""
        self._load_config()
        return bool(self._uri)

    @property
    def is_connected(self) -> bool:
        """True if actively connected and ping succeeded."""
        if not self._initialized:
            self.connect()
        return self._connected

    def connect(self) -> bool:
        """
        Attempt to establish connection to MongoDB cluster.
        Returns True if connected successfully, False otherwise without raising errors.
        """
        self._load_config()
        self._initialized = True

        if not PYMONGO_AVAILABLE:
            self._connected = False
            self._error_message = "pymongo is not installed in the active Python environment."
            logger.warning("MongoDB skipped: pymongo not installed.")
            return False

        if not self._uri:
            self._connected = False
            self._error_message = "MONGODB_URI is not set in environment or .env file."
            logger.info("MongoDB not configured. Running in local SQLite mode.")
            return False

        try:
            # Resolve CA certificates for macOS TLS handshake compatibility with MongoDB Atlas
            ca_file = None
            try:
                import certifi
                ca_file = certifi.where()
            except Exception:
                pass

            client_kwargs = {
                "serverSelectionTimeoutMS": 3500,
                "connectTimeoutMS": 3500,
                "socketTimeoutMS": 5000,
                "retryWrites": True,
                "appname": "VeristasOS",
            }
            if ca_file:
                client_kwargs["tlsCAFile"] = ca_file

            # 3.5s timeout prevents hanging during network/DNS issues
            self._client = MongoClient(
                self._uri,
                **client_kwargs,
            )
            # Verify connectivity with an admin ping
            self._client.admin.command("ping")
            self._db = self._client[self._db_name]

            # Ensure optimal indexes on key collections
            self._init_indexes()

            self._connected = True
            self._error_message = None
            logger.info("MongoDB successfully connected to database: '%s'", self._db_name)
            return True

        except (ConnectionFailure, ServerSelectionTimeoutError, Exception) as exc:
            self._connected = False
            self._error_message = str(exc)
            logger.warning("MongoDB connection failed (%s). Falling back to local storage.", exc)
            return False

    def _init_indexes(self):
        """Create indexes for high-speed queries on conversation and analysis records."""
        try:
            if self._db is not None:
                # Conversations index
                self._db.conversations.create_index([("conversation_id", ASCENDING)])
                self._db.conversations.create_index([("timestamp", DESCENDING)])

                # Analysis audits index
                self._db.analysis_records.create_index([("created_at", DESCENDING)])
                self._db.analysis_records.create_index([("analysis_type", ASCENDING)])
        except Exception as exc:
            logger.debug("MongoDB index creation notice: %s", exc)

    def get_status(self) -> Dict[str, Any]:
        """Return diagnostic connection status."""
        self._load_config()
        # Mask credentials in URI for safe display
        masked_uri = ""
        if self._uri:
            if "@" in self._uri:
                prefix = self._uri.split("@")[0].split("://")[0] + "://***:***@"
                suffix = self._uri.split("@")[1]
                masked_uri = prefix + suffix
            else:
                masked_uri = self._uri[:15] + "..."

        return {
            "configured": bool(self._uri),
            "connected": self.is_connected,
            "database": self._db_name,
            "uri_masked": masked_uri,
            "driver": "pymongo" if PYMONGO_AVAILABLE else "none",
            "error": self._error_message,
            "storage_mode": "MONGODB_CLOUD" if self._connected else "LOCAL_SQLITE_FALLBACK",
        }

    # ============================================================
    # CONVERSATION STORAGE
    # ============================================================

    def save_message(
        self,
        conversation_id: str,
        role: str,
        message: str,
        user_name: str = "User",
    ) -> bool:
        """Persist a conversation turn into MongoDB."""
        if not self.is_connected or self._db is None:
            return False

        try:
            doc = {
                "conversation_id": conversation_id,
                "user_name": user_name,
                "role": role,
                "message": message,
                "timestamp": datetime.utcnow().isoformat(),
            }
            self._db.conversations.insert_one(doc)
            return True
        except Exception as exc:
            logger.error("MongoDB save_message error: %s", exc)
            return False

    def get_recent_history(
        self,
        conversation_id: str,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """Retrieve sliding-window conversation turns from MongoDB."""
        if not self.is_connected or self._db is None or not conversation_id:
            return []

        try:
            cursor = (
                self._db.conversations.find({"conversation_id": conversation_id})
                .sort("_id", DESCENDING)
                .limit(limit)
            )
            records = list(cursor)
            records.reverse()

            return [
                {
                    "role": doc.get("role", ""),
                    "message": doc.get("message", ""),
                    "user_name": doc.get("user_name", "User"),
                    "timestamp": doc.get("timestamp", ""),
                }
                for doc in records
            ]
        except Exception as exc:
            logger.error("MongoDB get_recent_history error: %s", exc)
            return []

    def clear_conversation(self, conversation_id: str) -> bool:
        """Remove conversation messages for a session."""
        if not self.is_connected or self._db is None or not conversation_id:
            return False

        try:
            res = self._db.conversations.delete_many({"conversation_id": conversation_id})
            return res.deleted_count > 0
        except Exception as exc:
            logger.error("MongoDB clear_conversation error: %s", exc)
            return False

    def list_conversations(self, user_name: Optional[str] = None) -> List[Dict[str, Any]]:
        """Aggregate unique conversation sessions with message counts, title, snippet and timestamps."""
        if not self.is_connected or self._db is None:
            return []

        try:
            match_stage = {"$match": {"user_name": user_name}} if user_name else {"$match": {}}
            pipeline = [
                match_stage,
                {"$sort": {"timestamp": 1}},
                {
                    "$group": {
                        "_id": "$conversation_id",
                        "last_updated": {"$last": "$timestamp"},
                        "message_count": {"$sum": 1},
                        "user_name": {"$first": "$user_name"},
                        "first_msg": {"$first": "$message"},
                        "last_msg": {"$last": "$message"},
                    }
                },
                {"$sort": {"last_updated": -1}},
            ]
            results = list(self._db.conversations.aggregate(pipeline))
            convs = []
            for r in results:
                raw_title = r.get("first_msg") or "Conversation"
                title = str(raw_title).strip().replace("\n", " ")
                if len(title) > 80:
                    title = title[:77] + "..."
                raw_snippet = str(r.get("last_msg") or "").strip().replace("\n", " ")
                if len(raw_snippet) > 100:
                    raw_snippet = raw_snippet[:97] + "..."
                convs.append({
                    "conversation_id": r["_id"],
                    "title": title,
                    "snippet": raw_snippet,
                    "last_updated": r["last_updated"],
                    "message_count": r["message_count"],
                    "user_name": r.get("user_name", "User"),
                })
            return convs
        except Exception as exc:
            logger.error("MongoDB list_conversations error: %s", exc)
            return []

    # ============================================================
    # AUDIT & ANALYSIS LOG STORAGE
    # ============================================================

    def save_analysis_record(self, record_type: str, data: Dict[str, Any]) -> bool:
        """Save analysis audit record (Scam Shield, Trust Lens, Email Verification)."""
        if not self.is_connected or self._db is None:
            return False

        try:
            doc = {
                "analysis_type": record_type,
                "data": data,
                "created_at": datetime.utcnow().isoformat(),
            }
            self._db.analysis_records.insert_one(doc)
            return True
        except Exception as exc:
            logger.error("MongoDB save_analysis_record error: %s", exc)
            return False

    def get_recent_analyses(self, record_type: Optional[str] = None, limit: int = 15) -> List[Dict[str, Any]]:
        """Fetch recent analysis records for dashboard inspection."""
        if not self.is_connected or self._db is None:
            return []

        try:
            query = {"analysis_type": record_type} if record_type else {}
            cursor = self._db.analysis_records.find(query).sort("created_at", DESCENDING).limit(limit)
            return [
                {
                    "id": str(doc["_id"]),
                    "analysis_type": doc.get("analysis_type"),
                    "data": doc.get("data"),
                    "created_at": doc.get("created_at"),
                }
                for doc in cursor
            ]
        except Exception as exc:
            logger.error("MongoDB get_recent_analyses error: %s", exc)
            return []


# Global singleton instance
mongodb_service_instance = MongoDBService()
