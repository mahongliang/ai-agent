"""
Session model for managing realtime sessions
"""

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional
from enum import Enum

from realtime_api.models.events import (
    SessionConfig,
    ConversationItem,
    ResponseStatus,
)


def generate_session_id() -> str:
    """Generate a unique session ID"""
    return f"sess_{uuid.uuid4().hex[:24]}"


def generate_item_id() -> str:
    """Generate a unique item ID"""
    return f"item_{uuid.uuid4().hex[:24]}"


def generate_response_id() -> str:
    """Generate a unique response ID"""
    return f"resp_{uuid.uuid4().hex[:24]}"


def generate_conversation_id() -> str:
    """Generate a unique conversation ID"""
    return f"conv_{uuid.uuid4().hex[:24]}"


@dataclass
class Response:
    """Model response"""

    id: str = field(default_factory=generate_response_id)
    status: ResponseStatus = ResponseStatus.IN_PROGRESS
    item_id: Optional[str] = None
    output_index: int = 0
    modalities: List[str] = field(default_factory=lambda: ["text", "audio"])
    created_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "status": self.status.value,
            "item_id": self.item_id,
            "output_index": self.output_index,
            "modalities": self.modalities,
            "created_at": self.created_at.isoformat(),
        }


@dataclass
class Conversation:
    """Conversation container"""

    id: str = field(default_factory=generate_conversation_id)
    items: List[ConversationItem] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.utcnow)

    def add_item(self, item: ConversationItem) -> str:
        """Add an item to the conversation"""
        if item.id is None:
            item.id = generate_item_id()
        self.items.append(item)
        return item.id

    def get_item(self, item_id: str) -> Optional[ConversationItem]:
        """Get an item by ID"""
        for item in self.items:
            if item.id == item_id:
                return item
        return None

    def delete_item(self, item_id: str) -> bool:
        """Delete an item by ID"""
        for i, item in enumerate(self.items):
            if item.id == item_id:
                self.items.pop(i)
                return True
        return False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "items": [item.model_dump() for item in self.items],
            "created_at": self.created_at.isoformat(),
        }


@dataclass
class Session:
    """Realtime session"""

    id: str = field(default_factory=generate_session_id)
    config: SessionConfig = field(default_factory=SessionConfig)
    conversation: Conversation = field(default_factory=Conversation)
    audio_buffer: bytearray = field(default_factory=bytearray)
    video_buffer: List[bytes] = field(default_factory=list)
    current_response: Optional[Response] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def update_config(self, config: SessionConfig) -> None:
        """Update session configuration"""
        # Merge provided config with existing
        update_data = config.model_dump(exclude_unset=True, exclude_none=True)
        current_data = self.config.model_dump()
        current_data.update(update_data)
        self.config = SessionConfig(**current_data)
        self.updated_at = datetime.utcnow()

    def append_audio(self, audio_base64: str) -> None:
        """Append audio data to buffer"""
        import base64
        audio_bytes = base64.b64decode(audio_base64)
        self.audio_buffer.extend(audio_bytes)

    def clear_audio_buffer(self) -> None:
        """Clear the audio buffer"""
        self.audio_buffer = bytearray()

    def get_audio_buffer_bytes(self) -> bytes:
        """Get audio buffer as bytes"""
        return bytes(self.audio_buffer)

    def append_video_frame(self, video_base64: str) -> str:
        """Append video frame to buffer, return frame ID"""
        import base64
        frame_id = f"frame_{uuid.uuid4().hex[:12]}"
        video_bytes = base64.b64decode(video_base64)
        self.video_buffer.append(video_bytes)
        return frame_id

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "object": "realtime.session",
            "model": self.config.model,
            "modalities": [m.value for m in self.config.modalities] if self.config.modalities else ["text", "audio"],
            "instructions": self.config.instructions,
            "voice": self.config.voice,
            "input_audio_format": self.config.input_audio_format.value if self.config.input_audio_format else "pcm16",
            "output_audio_format": self.config.output_audio_format.value if self.config.output_audio_format else "pcm16",
            "input_audio_transcription": self.config.input_audio_transcription.model_dump() if self.config.input_audio_transcription else None,
            "turn_detection": self.config.turn_detection.model_dump() if self.config.turn_detection else None,
            "tools": [t.model_dump() for t in self.config.tools] if self.config.tools else [],
            "tool_choice": self.config.tool_choice,
            "temperature": self.config.temperature,
            "max_response_output_tokens": self.config.max_response_output_tokens,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }