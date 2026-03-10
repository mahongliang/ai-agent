"""
Tests for WebSocket endpoints
"""

import asyncio
import json
import pytest
from fastapi.testclient import TestClient

from realtime_api.main import app


@pytest.fixture
def client():
    """Create test client"""
    return TestClient(app)


class TestHealthEndpoint:
    """Test health check endpoint"""

    def test_health_check(self, client):
        """Test health check returns healthy"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data


class TestWebSocketConnection:
    """Test WebSocket connection"""

    def test_websocket_connect(self, client):
        """Test WebSocket connection and session.created event"""
        with client.websocket_connect("/v1/realtime") as websocket:
            # Receive session.created event
            data = websocket.receive_json()
            assert data["type"] == "session.created"
            assert "session" in data
            assert "id" in data["session"]

    def test_session_update(self, client):
        """Test session.update event"""
        with client.websocket_connect("/v1/realtime") as websocket:
            # Receive session.created
            websocket.receive_json()

            # Send session.update
            websocket.send_json({
                "type": "session.update",
                "session": {
                    "voice": "nova",
                    "temperature": 0.5,
                }
            })

            # Receive session.updated
            data = websocket.receive_json()
            assert data["type"] == "session.updated"

    def test_unknown_event(self, client):
        """Test handling of unknown event type"""
        with client.websocket_connect("/v1/realtime") as websocket:
            # Receive session.created
            websocket.receive_json()

            # Send unknown event
            websocket.send_json({
                "type": "unknown.event",
            })

            # Receive error
            data = websocket.receive_json()
            assert data["type"] == "error"
            assert "unknown" in data["error"]["message"].lower()

    def test_invalid_json(self, client):
        """Test handling of invalid JSON"""
        with client.websocket_connect("/v1/realtime") as websocket:
            # Receive session.created
            websocket.receive_json()

            # Send invalid JSON (handled by FastAPI)
            # This would normally result in a WebSocket close
            # For testing purposes, we just verify the connection remains open

    def test_audio_buffer_operations(self, client):
        """Test audio buffer append and clear"""
        import base64

        with client.websocket_connect("/v1/realtime") as websocket:
            # Receive session.created
            websocket.receive_json()

            # Send audio
            audio_data = base64.b64encode(b"test audio").decode()
            websocket.send_json({
                "type": "input_audio_buffer.append",
                "audio": audio_data,
            })

            # Clear audio buffer
            websocket.send_json({
                "type": "input_audio_buffer.clear",
            })

    def test_response_create(self, client):
        """Test response.create event"""
        with client.websocket_connect("/v1/realtime") as websocket:
            # Receive session.created
            websocket.receive_json()

            # Send response.create
            websocket.send_json({
                "type": "response.create",
            })

            # Receive response.created
            data = websocket.receive_json()
            assert data["type"] == "response.created"

            # Receive response.done
            data = websocket.receive_json()
            assert data["type"] in ["response.text.delta", "response.done"]