"""
Authentication utilities
"""

import logging
from datetime import datetime, timedelta
from typing import Optional

import jwt

from realtime_api.config import get_settings

logger = logging.getLogger(__name__)


def create_token(
    user_id: str,
    expires_in_hours: int = 24,
    extra_claims: Optional[dict] = None
) -> str:
    """Create a JWT token"""
    settings = get_settings()

    payload = {
        "sub": user_id,
        "iat": datetime.utcnow(),
        "exp": datetime.utcnow() + timedelta(hours=expires_in_hours),
    }

    if extra_claims:
        payload.update(extra_claims)

    token = jwt.encode(
        payload,
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm
    )

    return token


def verify_token(token: str) -> Optional[dict]:
    """
    Verify a JWT token and return the payload.

    Returns None if token is invalid.
    """
    settings = get_settings()

    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm]
        )
        return payload
    except jwt.ExpiredSignatureError:
        logger.warning("Token has expired")
        return None
    except jwt.InvalidTokenError as e:
        logger.warning(f"Invalid token: {e}")
        return None


def get_user_id(token: str) -> Optional[str]:
    """Extract user ID from token"""
    payload = verify_token(token)
    if payload:
        return payload.get("sub")
    return None


class AuthMiddleware:
    """Authentication middleware for WebSocket connections"""

    def __init__(self):
        self.settings = get_settings()

    async def authenticate(self, token: Optional[str]) -> Optional[str]:
        """
        Authenticate a WebSocket connection.

        Args:
            token: JWT token from query params or header

        Returns:
            User ID if authenticated, None otherwise
        """
        if not token:
            logger.warning("No token provided")
            return None

        user_id = get_user_id(token)
        if user_id:
            logger.info(f"Authenticated user: {user_id}")
        return user_id

    def extract_token(
        self,
        query_params: dict,
        headers: dict
    ) -> Optional[str]:
        """Extract token from query params or headers"""
        # Try query params first
        token = query_params.get("token")
        if token:
            return token

        # Try Authorization header
        auth_header = headers.get("authorization", "") or headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            return auth_header[7:]

        return None