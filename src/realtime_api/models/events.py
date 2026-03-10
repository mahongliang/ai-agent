"""
OpenAI-compatible event models for Realtime API
"""

import uuid
from enum import Enum
from typing import Any, Dict, List, Literal, Optional, Union

from pydantic import BaseModel, Field


def generate_event_id() -> str:
    """Generate a unique event ID"""
    return f"event_{uuid.uuid4().hex[:24]}"


# ============================================================================
# Enums
# ============================================================================


class Modality(str, Enum):
    TEXT = "text"
    AUDIO = "audio"


class AudioFormat(str, Enum):
    PCM16 = "pcm16"
    G711_ULAW = "g711_ulaw"
    G711_ALAW = "g711_alaw"


class TurnDetectionType(str, Enum):
    SERVER_VAD = "server_vad"
    NULL = "null"


class ResponseStatus(str, Enum):
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"


class ItemType(str, Enum):
    MESSAGE = "message"
    FUNCTION_CALL = "function_call"
    FUNCTION_CALL_OUTPUT = "function_call_output"


class MessageRole(str, Enum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"


class ContentType(str, Enum):
    TEXT = "text"
    AUDIO = "audio"


# ============================================================================
# Session Configuration
# ============================================================================


class TurnDetection(BaseModel):
    """Turn detection configuration"""

    type: TurnDetectionType = TurnDetectionType.SERVER_VAD
    threshold: Optional[float] = Field(default=0.5, ge=0.0, le=1.0)
    prefix_padding_ms: Optional[int] = Field(default=300, ge=0)
    silence_duration_ms: Optional[int] = Field(default=500, ge=0)


class InputAudioTranscription(BaseModel):
    """Input audio transcription configuration"""

    model: str = "whisper-1"


class ToolDefinition(BaseModel):
    """Function/Tool definition"""

    type: Literal["function"] = "function"
    name: str
    description: Optional[str] = None
    parameters: Optional[Dict[str, Any]] = None


class SessionConfig(BaseModel):
    """Session configuration (for session.update)"""

    model: Optional[str] = "gpt-4o-realtime"
    modalities: Optional[List[Modality]] = Field(default=[Modality.TEXT, Modality.AUDIO])
    instructions: Optional[str] = None
    voice: Optional[str] = "alloy"
    input_audio_format: Optional[AudioFormat] = AudioFormat.PCM16
    output_audio_format: Optional[AudioFormat] = AudioFormat.PCM16
    input_audio_transcription: Optional[InputAudioTranscription] = None
    turn_detection: Optional[TurnDetection] = None
    tools: Optional[List[ToolDefinition]] = None
    tool_choice: Optional[Literal["auto", "none", "required"]] = "auto"
    temperature: Optional[float] = Field(default=0.8, ge=0.0, le=2.0)
    max_response_output_tokens: Optional[Union[int, Literal["inf"]]] = None


# ============================================================================
# Conversation Items
# ============================================================================


class TextContent(BaseModel):
    """Text content part"""

    type: Literal["text"] = "text"
    text: str


class AudioContent(BaseModel):
    """Audio content part"""

    type: Literal["audio"] = "audio"
    audio: str  # base64 encoded


class InputAudioContent(BaseModel):
    """Input audio content (for user messages)"""

    type: Literal["input_audio"] = "input_audio"
    input_audio: Dict[str, Any]  # Contains audio data and format


Content = Union[TextContent, AudioContent, InputAudioContent]


class MessageItem(BaseModel):
    """Message conversation item"""

    type: Literal[ItemType.MESSAGE] = ItemType.MESSAGE
    id: Optional[str] = None
    role: MessageRole
    content: List[Content]


class FunctionCallItem(BaseModel):
    """Function call conversation item"""

    type: Literal[ItemType.FUNCTION_CALL] = ItemType.FUNCTION_CALL
    id: Optional[str] = None
    call_id: str
    name: str
    arguments: str


class FunctionCallOutputItem(BaseModel):
    """Function call output conversation item"""

    type: Literal[ItemType.FUNCTION_CALL_OUTPUT] = ItemType.FUNCTION_CALL_OUTPUT
    id: Optional[str] = None
    call_id: str
    output: str


ConversationItem = Union[MessageItem, FunctionCallItem, FunctionCallOutputItem]


# ============================================================================
# Client Events
# ============================================================================


class ClientEvent(BaseModel):
    """Base class for client events"""

    type: str
    event_id: str = Field(default_factory=generate_event_id)


class SessionUpdateEvent(ClientEvent):
    """Update session configuration"""

    type: Literal["session.update"] = "session.update"
    session: SessionConfig


class InputAudioBufferAppendEvent(ClientEvent):
    """Append audio data to input buffer"""

    type: Literal["input_audio_buffer.append"] = "input_audio_buffer.append"
    audio: str  # base64 encoded PCM16 audio


class InputAudioBufferCommitEvent(ClientEvent):
    """Commit the audio buffer for processing"""

    type: Literal["input_audio_buffer.commit"] = "input_audio_buffer.commit"


class InputAudioBufferClearEvent(ClientEvent):
    """Clear the audio buffer"""

    type: Literal["input_audio_buffer.clear"] = "input_audio_buffer.clear"


class ConversationItemCreateEvent(ClientEvent):
    """Create a new conversation item"""

    type: Literal["conversation.item.create"] = "conversation.item.create"
    item: ConversationItem


class ConversationItemDeleteEvent(ClientEvent):
    """Delete a conversation item"""

    type: Literal["conversation.item.delete"] = "conversation.item.delete"
    item_id: str


class ResponseCreateEvent(ClientEvent):
    """Trigger a model response"""

    type: Literal["response.create"] = "response.create"
    response: Optional[Dict[str, Any]] = None


class ResponseCancelEvent(ClientEvent):
    """Cancel an in-progress response"""

    type: Literal["response.cancel"] = "response.cancel"


class InputVideoBufferAppendEvent(ClientEvent):
    """Append video frame to input buffer (LiveKit extension)"""

    type: Literal["input_video_buffer.append"] = "input_video_buffer.append"
    video: str  # base64 encoded JPEG frame


# Union of all client events
ClientEventType = Union[
    SessionUpdateEvent,
    InputAudioBufferAppendEvent,
    InputAudioBufferCommitEvent,
    InputAudioBufferClearEvent,
    ConversationItemCreateEvent,
    ConversationItemDeleteEvent,
    ResponseCreateEvent,
    ResponseCancelEvent,
    InputVideoBufferAppendEvent,
]


# ============================================================================
# Server Events
# ============================================================================


class ServerEvent(BaseModel):
    """Base class for server events"""

    type: str
    event_id: str = Field(default_factory=generate_event_id)


class SessionCreatedEvent(ServerEvent):
    """Session created notification"""

    type: Literal["session.created"] = "session.created"
    session: Dict[str, Any]


class SessionUpdatedEvent(ServerEvent):
    """Session updated notification"""

    type: Literal["session.updated"] = "session.updated"
    session: Dict[str, Any]


class ConversationCreatedEvent(ServerEvent):
    """Conversation created notification"""

    type: Literal["conversation.created"] = "conversation.created"
    conversation: Dict[str, Any]


class InputAudioBufferCommittedEvent(ServerEvent):
    """Audio buffer committed"""

    type: Literal["input_audio_buffer.committed"] = "input_audio_buffer.committed"
    item_id: str


class InputAudioBufferSpeechStartedEvent(ServerEvent):
    """Speech detected in audio buffer"""

    type: Literal["input_audio_buffer.speech_started"] = "input_audio_buffer.speech_started"
    audio_start_ms: int
    item_id: str


class InputAudioBufferSpeechStoppedEvent(ServerEvent):
    """Speech stopped in audio buffer"""

    type: Literal["input_audio_buffer.speech_stopped"] = "input_audio_buffer.speech_stopped"
    audio_end_ms: int
    item_id: str


class ConversationItemCreatedEvent(ServerEvent):
    """Conversation item created"""

    type: Literal["conversation.item.created"] = "conversation.item.created"
    item: Dict[str, Any]


class ConversationItemDeletedEvent(ServerEvent):
    """Conversation item deleted"""

    type: Literal["conversation.item.delete"] = "conversation.item.delete"
    item_id: str


class InputAudioTranscriptionCompletedEvent(ServerEvent):
    """Audio transcription completed"""

    type: Literal[
        "conversation.item.input_audio_transcription.completed"
    ] = "conversation.item.input_audio_transcription.completed"
    item_id: str
    transcript: str


class ResponseCreatedEvent(ServerEvent):
    """Response created"""

    type: Literal["response.created"] = "response.created"
    response: Dict[str, Any]


class ResponseContentPartAddedEvent(ServerEvent):
    """Content part added to response"""

    type: Literal["response.content_part.added"] = "response.content_part.added"
    response_id: str
    item_id: str
    output_index: int
    content_part: Dict[str, Any]


class ResponseContentPartDoneEvent(ServerEvent):
    """Content part completed"""

    type: Literal["response.content_part.done"] = "response.content_part.done"
    response_id: str
    item_id: str
    output_index: int
    content_part: Dict[str, Any]


class ResponseTextDeltaEvent(ServerEvent):
    """Text delta event"""

    type: Literal["response.text.delta"] = "response.text.delta"
    response_id: str
    item_id: str
    output_index: int
    delta: str


class ResponseTextDoneEvent(ServerEvent):
    """Text completed"""

    type: Literal["response.text.done"] = "response.text.done"
    response_id: str
    item_id: str
    output_index: int
    text: str


class ResponseAudioDeltaEvent(ServerEvent):
    """Audio delta event"""

    type: Literal["response.audio.delta"] = "response.audio.delta"
    response_id: str
    item_id: str
    output_index: int
    delta: str  # base64 encoded


class ResponseAudioDoneEvent(ServerEvent):
    """Audio completed"""

    type: Literal["response.audio.done"] = "response.audio.done"
    response_id: str
    item_id: str
    output_index: int


class ResponseFunctionCallArgumentsDeltaEvent(ServerEvent):
    """Function call arguments delta"""

    type: Literal[
        "response.function_call_arguments.delta"
    ] = "response.function_call_arguments.delta"
    response_id: str
    item_id: str
    call_id: str
    delta: str


class ResponseFunctionCallArgumentsDoneEvent(ServerEvent):
    """Function call arguments completed"""

    type: Literal[
        "response.function_call_arguments.done"
    ] = "response.function_call_arguments.done"
    response_id: str
    item_id: str
    call_id: str
    arguments: str


class ResponseDoneEvent(ServerEvent):
    """Response completed"""

    type: Literal["response.done"] = "response.done"
    response: Dict[str, Any]


class ErrorEvent(ServerEvent):
    """Error event"""

    type: Literal["error"] = "error"
    error: Dict[str, Any]


class VideoFrameProcessedEvent(ServerEvent):
    """Video frame processed (LiveKit extension)"""

    type: Literal["input_video_buffer.processed"] = "input_video_buffer.processed"
    frame_id: str
    timestamp_ms: int


# Union of all server events
ServerEventType = Union[
    SessionCreatedEvent,
    SessionUpdatedEvent,
    ConversationCreatedEvent,
    InputAudioBufferCommittedEvent,
    InputAudioBufferSpeechStartedEvent,
    InputAudioBufferSpeechStoppedEvent,
    ConversationItemCreatedEvent,
    ConversationItemDeletedEvent,
    InputAudioTranscriptionCompletedEvent,
    ResponseCreatedEvent,
    ResponseContentPartAddedEvent,
    ResponseContentPartDoneEvent,
    ResponseTextDeltaEvent,
    ResponseTextDoneEvent,
    ResponseAudioDeltaEvent,
    ResponseAudioDoneEvent,
    ResponseFunctionCallArgumentsDeltaEvent,
    ResponseFunctionCallArgumentsDoneEvent,
    ResponseDoneEvent,
    ErrorEvent,
    VideoFrameProcessedEvent,
]