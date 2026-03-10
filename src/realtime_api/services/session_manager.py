"""
Session Manager for managing realtime sessions

Optimized for high concurrency with sharded locks and connection limits.
"""

import asyncio
import logging
import time
from typing import Dict, Optional, Any, List
from dataclasses import dataclass, field

from fastapi import WebSocket

from realtime_api.models import Session, SessionConfig, SessionCreatedEvent, SessionUpdatedEvent

logger = logging.getLogger(__name__)


@dataclass
class SessionMetrics:
    """Metrics for a session"""
    created_at: float = field(default_factory=time.time)
    last_activity: float = field(default_factory=time.time)
    message_count: int = 0


class ShardedLock:
    """Sharded lock for reduced contention in high-concurrency scenarios"""

    def __init__(self, num_shards: int = 16):
        self._shards: List[asyncio.Lock] = [asyncio.Lock() for _ in range(num_shards)]
        self._num_shards = num_shards

    def _get_shard(self, key: str) -> asyncio.Lock:
        """Get lock shard based on key hash"""
        shard_index = hash(key) % self._num_shards
        return self._shards[shard_index]


class SessionManager:
    """Manages realtime sessions with optimized concurrency support"""

    def __init__(
        self,
        max_connections: int = 10000,
        lock_shards: int = 16
    ):
        self._sessions: Dict[str, Session] = {}
        self._connections: Dict[str, WebSocket] = {}
        self._metrics: Dict[str, SessionMetrics] = {}

        # Configuration
        self._max_connections = max_connections

        # Sharded locks for better concurrency
        self._sharded_lock = ShardedLock(num_shards=lock_shards)
        # Global lock for operations affecting all sessions
        self._global_lock = asyncio.Lock()

    async def create_session(
        self,
        websocket: WebSocket,
        config: Optional[SessionConfig] = None
    ) -> Session:
        """Create a new session

        Raises:
            RuntimeError: If max connections exceeded
        """
        # Check connection limit under global lock
        async with self._global_lock:
            if len(self._sessions) >= self._max_connections:
                logger.warning(f"Max connections ({self._max_connections}) reached")
                raise RuntimeError(f"Maximum connections ({self._max_connections}) reached")

            session = Session(config=config or SessionConfig())
            session_id = session.id

        # Use sharded lock for session-specific operations
        lock = self._sharded_lock._get_shard(session_id)
        async with lock:
            self._sessions[session_id] = session
            self._connections[session_id] = websocket
            self._metrics[session_id] = SessionMetrics()

        logger.info(f"Created session: {session_id} (active: {len(self._sessions)})")
        return session

    async def get_session(self, session_id: str) -> Optional[Session]:
        """Get a session by ID"""
        return self._sessions.get(session_id)

    async def update_session(
        self,
        session_id: str,
        config: SessionConfig
    ) -> Optional[Session]:
        """Update session configuration"""
        session = self._sessions.get(session_id)
        if session:
            session.update_config(config)
            # Update metrics
            if session_id in self._metrics:
                self._metrics[session_id].last_activity = time.time()
            logger.info(f"Updated session: {session_id}")
        return session

    async def close_session(self, session_id: str) -> None:
        """Close and remove a session"""
        lock = self._sharded_lock._get_shard(session_id)
        async with lock:
            if session_id in self._sessions:
                del self._sessions[session_id]
                logger.info(f"Closed session: {session_id} (active: {len(self._sessions)})")
            if session_id in self._connections:
                del self._connections[session_id]
            if session_id in self._metrics:
                del self._metrics[session_id]

    def get_connection(self, session_id: str) -> Optional[WebSocket]:
        """Get WebSocket connection for a session"""
        return self._connections.get(session_id)

    async def send_event(self, session_id: str, event: Any) -> None:
        """Send an event to a session's WebSocket connection"""
        websocket = self._connections.get(session_id)
        if websocket:
            try:
                await websocket.send_json(event.model_dump() if hasattr(event, "model_dump") else event)
                # Update metrics
                if session_id in self._metrics:
                    self._metrics[session_id].last_activity = time.time()
                    self._metrics[session_id].message_count += 1
            except Exception as e:
                logger.error(f"Error sending event to session {session_id}: {e}")

    async def broadcast_event(self, event: Any) -> None:
        """Broadcast an event to all sessions"""
        session_ids = list(self._sessions.keys())
        tasks = [
            self.send_event(session_id, event)
            for session_id in session_ids
        ]
        await asyncio.gather(*tasks, return_exceptions=True)

    def get_active_sessions(self) -> int:
        """Get count of active sessions"""
        return len(self._sessions)

    def get_metrics(self) -> Dict[str, Any]:
        """Get session manager metrics"""
        if not self._metrics:
            return {
                "active_sessions": 0,
                "total_messages": 0,
            }

        total_messages = sum(m.message_count for m in self._metrics.values())
        return {
            "active_sessions": len(self._sessions),
            "max_connections": self._max_connections,
            "total_messages": total_messages,
            "lock_shards": self._sharded_lock._num_shards,
        }

    async def cleanup_idle_sessions(self, idle_timeout_seconds: float = 3600) -> int:
        """Remove sessions that have been idle for too long

        Returns:
            Number of sessions cleaned up
        """
        current_time = time.time()
        sessions_to_close = []

        for session_id, metrics in self._metrics.items():
            if current_time - metrics.last_activity > idle_timeout_seconds:
                sessions_to_close.append(session_id)

        for session_id in sessions_to_close:
            await self.close_session(session_id)

        if sessions_to_close:
            logger.info(f"Cleaned up {len(sessions_to_close)} idle sessions")

        return len(sessions_to_close)


# Global session manager instance with default configuration
session_manager = SessionManager()