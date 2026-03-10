"""
Tests for session management
"""

import pytest

from realtime_api.models import Session, SessionConfig, Conversation
from realtime_api.models.session import (
    generate_session_id,
    generate_item_id,
    generate_response_id,
)
from realtime_api.models.events import Modality, AudioFormat


class TestIDGeneration:
    """Test ID generation functions"""

    def test_generate_session_id(self):
        """Test session ID generation"""
        id1 = generate_session_id()
        id2 = generate_session_id()
        assert id1 != id2
        assert id1.startswith("sess_")

    def test_generate_item_id(self):
        """Test item ID generation"""
        id1 = generate_item_id()
        id2 = generate_item_id()
        assert id1 != id2
        assert id1.startswith("item_")

    def test_generate_response_id(self):
        """Test response ID generation"""
        id1 = generate_response_id()
        id2 = generate_response_id()
        assert id1 != id2
        assert id1.startswith("resp_")


class TestSession:
    """Test session model"""

    def test_create_session(self):
        """Test session creation"""
        session = Session()

        assert session.id.startswith("sess_")
        assert session.config is not None
        assert session.conversation is not None

    def test_session_with_config(self):
        """Test session with custom config"""
        config = SessionConfig(
            model="gpt-4o-mini-realtime",
            voice="echo",
        )
        session = Session(config=config)

        assert session.config.model == "gpt-4o-mini-realtime"
        assert session.config.voice == "echo"

    def test_update_config(self):
        """Test updating session config"""
        session = Session()
        new_config = SessionConfig(
            voice="nova",
            temperature=0.5,
        )
        session.update_config(new_config)

        assert session.config.voice == "nova"
        assert session.config.temperature == 0.5

    def test_audio_buffer(self):
        """Test audio buffer operations"""
        session = Session()

        # Append audio
        import base64
        audio_data = b"test audio data"
        audio_base64 = base64.b64encode(audio_data).decode()
        session.append_audio(audio_base64)

        assert len(session.audio_buffer) == len(audio_data)

        # Get audio bytes
        audio_bytes = session.get_audio_buffer_bytes()
        assert audio_bytes == audio_data

        # Clear buffer
        session.clear_audio_buffer()
        assert len(session.audio_buffer) == 0

    def test_to_dict(self):
        """Test session serialization"""
        session = Session()
        data = session.to_dict()

        assert data["id"] == session.id
        assert data["object"] == "realtime.session"
        assert "model" in data
        assert "modalities" in data


class TestConversation:
    """Test conversation model"""

    def test_create_conversation(self):
        """Test conversation creation"""
        conv = Conversation()

        assert conv.id.startswith("conv_")
        assert len(conv.items) == 0

    def test_add_item(self):
        """Test adding items to conversation"""
        from realtime_api.models.events import MessageItem, TextContent, MessageRole

        conv = Conversation()
        item = MessageItem(
            role=MessageRole.USER,
            content=[TextContent(text="Hello")]
        )

        item_id = conv.add_item(item)

        assert item_id is not None
        assert len(conv.items) == 1
        assert conv.items[0].id == item_id

    def test_get_item(self):
        """Test getting item by ID"""
        from realtime_api.models.events import MessageItem, TextContent, MessageRole

        conv = Conversation()
        item = MessageItem(
            role=MessageRole.USER,
            content=[TextContent(text="Hello")]
        )
        item_id = conv.add_item(item)

        retrieved = conv.get_item(item_id)
        assert retrieved is not None
        assert retrieved.content[0].text == "Hello"

    def test_delete_item(self):
        """Test deleting item"""
        from realtime_api.models.events import MessageItem, TextContent, MessageRole

        conv = Conversation()
        item = MessageItem(
            role=MessageRole.USER,
            content=[TextContent(text="Hello")]
        )
        item_id = conv.add_item(item)

        result = conv.delete_item(item_id)
        assert result is True
        assert len(conv.items) == 0

        # Delete non-existent item
        result = conv.delete_item("nonexistent")
        assert result is False