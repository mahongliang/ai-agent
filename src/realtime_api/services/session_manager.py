"""
Session Manager for managing realtime sessions
"""

import asyncio
import logging
from typing import Dict, Optional, Any

from fastapi import WebSocket

from realtime_api.models import Session, SessionConfig, SessionCreatedEvent, SessionUpdatedEvent

logger = logging.getLogger(__name__)


class SessionManager:
    """Manages realtime sessions"""

    def __init__(self):
        self._sessions: Dict[str, Session] = {}
        self._connections: Dict[str, WebSocket] = {}
        self._lock = asyncio.Lock()

    async def create_session(
        self,
        websocket: WebSocket,
        config: Optional[SessionConfig] = None
    ) -> Session:
        """Create a new session"""
        async with self._lock:
            session = Session(config=config or SessionConfig())
            self._sessions[session.id] = session
            self._connections[session.id] = websocket
            logger.info(f"Created session: {session.id}")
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
            logger.info(f"Updated session: {session_id}")
        return session

    async def close_session(self, session_id: str) -> None:
        """Close and remove a session"""
        async with self._lock:
            if session_id in self._sessions:
                del self._sessions[session_id]
                logger.info(f"Closed session: {session_id}")
            if session_id in self._connections:
                del self._connections[session_id]

    def get_connection(self, session_id: str) -> Optional[WebSocket]:
        """Get WebSocket connection for a session"""
        return self._connections.get(session_id)

    async def send_event(self, session_id: str, event: Any) -> None:
        """Send an event to a session's WebSocket connection"""
        websocket = self._connections.get(session_id)
        if websocket:
            try:
                await websocket.send_json(event.model_dump() if hasattr(event, "model_dump") else event)
            except Exception as e:
                logger.error(f"Error sending event to session {session_id}: {e}")

    async def broadcast_event(self, event: Any) -> None:
        """Broadcast an event to all sessions"""
        tasks = [
            self.send_event(session_id, event)
            for session_id in self._sessions
        ]
        await asyncio.gather(*tasks, return_exceptions=True)

    def get_active_sessions(self) -> int:
        """Get count of active sessions"""
        return len(self._sessions)


# Global session manager instance
session_manager = SessionManager()