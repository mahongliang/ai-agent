"""
LiveKit Agent implementation for Realtime API
"""

import asyncio
import base64
import logging
from typing import Any, Callable, Dict, List, Optional

from livekit.agents import (
    AutoSubscribe,
    JobContext,
    WorkerOptions,
    WorkerType,
    cli,
    llm,
    stt,
    tts,
    vad,
)
from livekit.agents.pipeline import VoicePipelineAgent
from livekit.rtc import AudioFrame, AudioStream, Room

from realtime_api.config import get_settings
from realtime_api.models.tools import ToolRegistry

logger = logging.getLogger(__name__)
settings = get_settings()


class RealtimeAgent(VoicePipelineAgent):
    """
    Voice pipeline agent with OpenAI Realtime API compatibility.

    This agent extends LiveKit's VoicePipelineAgent to support:
    - OpenAI-compatible event protocol
    - Function calling (tools)
    - Video input processing
    - Audio truncation
    """

    def __init__(
        self,
        *,
        vad: vad.VAD,
        stt: stt.STT,
        llm: llm.LLM,
        tts: tts.TTS,
        tools: Optional[ToolRegistry] = None,
        send_event_callback: Optional[Callable[[Dict[str, Any]], None]] = None,
        **kwargs,
    ):
        super().__init__(
            vad=vad,
            stt=stt,
            llm=llm,
            tts=tts,
            **kwargs,
        )
        self.tools = tools or ToolRegistry()
        self.send_event_callback = send_event_callback
        self._current_response_id: Optional[str] = None
        self._is_responding = False

    async def send_event(self, event: Dict[str, Any]) -> None:
        """Send an event to the WebSocket client"""
        if self.send_event_callback:
            await self.send_event_callback(event)

    async def on_audio_input(self, audio: bytes) -> None:
        """
        Process incoming audio data.

        Args:
            audio: PCM16 audio bytes (24kHz mono)
        """
        # Audio is automatically processed by VoicePipelineAgent
        # This method can be overridden for custom processing
        logger.debug(f"Received audio input: {len(audio)} bytes")

    async def on_video_input(self, video_frame: bytes) -> None:
        """
        Process incoming video frame.

        Args:
            video_frame: JPEG encoded video frame
        """
        logger.debug(f"Received video frame: {len(video_frame)} bytes")
        # Video processing for multimodal understanding
        # This would integrate with a vision model

    async def on_text_input(self, text: str) -> None:
        """
        Process incoming text message.

        Args:
            text: Text message from user
        """
        logger.debug(f"Received text input: {text}")

    async def on_function_call(
        self,
        call_id: str,
        name: str,
        arguments: Dict[str, Any]
    ) -> Any:
        """
        Handle a function call request.

        Args:
            call_id: Unique call ID
            name: Function name
            arguments: Function arguments

        Returns:
            Function result
        """
        logger.info(f"Function call: {name}({arguments})")

        tool = self.tools.get(name)
        if tool and tool.handler:
            if asyncio.iscoroutinefunction(tool.handler):
                return await tool.handler(**arguments)
            else:
                return tool.handler(**arguments)

        raise ValueError(f"Tool not found: {name}")

    async def emit_audio_delta(self, audio: bytes) -> None:
        """
        Send audio delta to client.

        Args:
            audio: PCM16 audio bytes
        """
        audio_base64 = base64.b64encode(audio).decode("utf-8")

        event = {
            "type": "response.audio.delta",
            "response_id": self._current_response_id,
            "delta": audio_base64,
        }
        await self.send_event(event)

    async def emit_text_delta(self, text: str) -> None:
        """
        Send text delta to client.

        Args:
            text: Text content
        """
        event = {
            "type": "response.text.delta",
            "response_id": self._current_response_id,
            "delta": text,
        }
        await self.send_event(event)

    async def emit_function_call(
        self,
        call_id: str,
        name: str,
        arguments: str
    ) -> None:
        """
        Send function call event to client.

        Args:
            call_id: Unique call ID
            name: Function name
            arguments: JSON string of arguments
        """
        event = {
            "type": "response.function_call",
            "response_id": self._current_response_id,
            "call_id": call_id,
            "name": name,
            "arguments": arguments,
        }
        await self.send_event(event)

    async def emit_response_done(self, status: str = "completed") -> None:
        """
        Send response done event.

        Args:
            status: Response status (completed/cancelled/failed)
        """
        event = {
            "type": "response.done",
            "response_id": self._current_response_id,
            "status": status,
        }
        await self.send_event(event)
        self._is_responding = False


def create_agent(
    tools: Optional[ToolRegistry] = None,
    send_event_callback: Optional[Callable] = None,
) -> RealtimeAgent:
    """
    Create a RealtimeAgent with default components.

    Returns:
        Configured RealtimeAgent instance
    """
    from livekit.plugins import deepgram, openai, silero

    # Initialize VAD
    vad_instance = silero.VAD.load()

    # Initialize STT (Deepgram)
    stt_instance = deepgram.STT(
        model="nova-2",
        language="en-US",
    )

    # Initialize LLM (OpenAI)
    llm_instance = openai.LLM(
        model="gpt-4o",
    )

    # Initialize TTS (Deepgram)
    tts_instance = deepgram.TTS(
        model="aura-asteria-en",
    )

    return RealtimeAgent(
        vad=vad_instance,
        stt=stt_instance,
        llm=llm_instance,
        tts=tts_instance,
        tools=tools,
        send_event_callback=send_event_callback,
    )


async def entrypoint(ctx: JobContext):
    """LiveKit Agent entrypoint"""
    logger.info(f"Agent starting in room: {ctx.room.name}")

    # Create agent
    agent = create_agent()

    # Start the agent
    await agent.start(ctx.room)

    logger.info("Agent started successfully")


def run_worker():
    """Run the LiveKit Agent worker"""
    cli.run_app(
        WorkerOptions(
            entrypoint_fnc=entrypoint,
            worker_type=WorkerType.ROOM,
        )
    )


if __name__ == "__main__":
    run_worker()