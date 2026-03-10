"""
Tests for event models
"""

import pytest

from realtime_api.models.events import (
    SessionConfig,
    SessionUpdateEvent,
    InputAudioBufferAppendEvent,
    InputAudioBufferCommitEvent,
    ResponseCreateEvent,
    SessionCreatedEvent,
    ResponseAudioDeltaEvent,
    ErrorEvent,
    Modality,
    AudioFormat,
    TurnDetectionType,
    generate_event_id,
)


class TestEventID:
    """Test event ID generation"""

    def test_generate_event_id(self):
        """Test that event IDs are unique"""
        id1 = generate_event_id()
        id2 = generate_event_id()
        assert id1 != id2
        assert id1.startswith("event_")


class TestSessionConfig:
    """Test session configuration"""

    def test_default_config(self):
        """Test default session configuration"""
        config = SessionConfig()
        assert config.model == "gpt-4o-realtime"
        assert config.modalities == [Modality.TEXT, Modality.AUDIO]
        assert config.voice == "alloy"
        assert config.input_audio_format == AudioFormat.PCM16
        assert config.output_audio_format == AudioFormat.PCM16

    def test_custom_config(self):
        """Test custom session configuration"""
        config = SessionConfig(
            model="gpt-4o-mini-realtime",
            voice="echo",
            temperature=0.5,
        )
        assert config.model == "gpt-4o-mini-realtime"
        assert config.voice == "echo"
        assert config.temperature == 0.5


class TestClientEvents:
    """Test client event models"""

    def test_session_update_event(self):
        """Test session.update event"""
        config = SessionConfig(voice="nova")
        event = SessionUpdateEvent(session=config)

        assert event.type == "session.update"
        assert event.session.voice == "nova"
        assert event.event_id.startswith("event_")

    def test_input_audio_buffer_append_event(self):
        """Test input_audio_buffer.append event"""
        event = InputAudioBufferAppendEvent(
            audio="dGVzdCBhdWRpbyBkYXRh"  # base64 encoded "test audio data"
        )

        assert event.type == "input_audio_buffer.append"
        assert event.audio == "dGVzdCBhdWRpbyBkYXRh"

    def test_input_audio_buffer_commit_event(self):
        """Test input_audio_buffer.commit event"""
        event = InputAudioBufferCommitEvent()

        assert event.type == "input_audio_buffer.commit"
        assert event.event_id.startswith("event_")

    def test_response_create_event(self):
        """Test response.create event"""
        event = ResponseCreateEvent()

        assert event.type == "response.create"


class TestServerEvents:
    """Test server event models"""

    def test_session_created_event(self):
        """Test session.created event"""
        event = SessionCreatedEvent(
            session={
                "id": "sess_test123",
                "model": "gpt-4o-realtime",
            }
        )

        assert event.type == "session.created"
        assert event.session["id"] == "sess_test123"

    def test_response_audio_delta_event(self):
        """Test response.audio.delta event"""
        event = ResponseAudioDeltaEvent(
            response_id="resp_test123",
            item_id="item_test123",
            output_index=0,
            delta="dGVzdCBhdWRpbyBkZWx0YQ==",
        )

        assert event.type == "response.audio.delta"
        assert event.response_id == "resp_test123"
        assert event.delta == "dGVzdCBhdWRpbyBkZWx0YQ=="

    def test_error_event(self):
        """Test error event"""
        event = ErrorEvent(
            error={
                "type": "invalid_request_error",
                "code": "invalid_event",
                "message": "The event type is not supported.",
            }
        )

        assert event.type == "error"
        assert event.error["code"] == "invalid_event"