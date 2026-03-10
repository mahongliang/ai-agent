"""
Voice pipeline configuration
"""

import asyncio
import logging
from typing import Optional

from livekit.agents import llm, stt, tts, vad
from livekit.plugins import deepgram, openai, silero

from realtime_api.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class VoicePipeline:
    """Configuration for the voice processing pipeline"""

    def __init__(
        self,
        vad: Optional[vad.VAD] = None,
        stt: Optional[stt.STT] = None,
        llm: Optional[llm.LLM] = None,
        tts: Optional[tts.TTS] = None,
    ):
        self.vad = vad
        self.stt = stt
        self.llm = llm
        self.tts = tts

    @classmethod
    def create_default(cls) -> "VoicePipeline":
        """Create default voice pipeline with Deepgram and OpenAI"""
        return cls(
            vad=silero.VAD.load(),
            stt=deepgram.STT(
                model="nova-2",
                language="en-US",
            ),
            llm=openai.LLM(
                model="gpt-4o",
            ),
            tts=deepgram.TTS(
                model="aura-asteria-en",
            ),
        )

    @classmethod
    def create_with_openai_stt_tts(cls) -> "VoicePipeline":
        """Create pipeline with OpenAI STT/TTS"""
        return cls(
            vad=silero.VAD.load(),
            stt=openai.STT(model="whisper-1"),
            llm=openai.LLM(model="gpt-4o"),
            tts=openai.TTS(
                model="tts-1",
                voice="alloy",
            ),
        )


class AudioConfig:
    """Audio configuration"""

    # Input audio
    INPUT_SAMPLE_RATE = 24000
    INPUT_CHANNELS = 1
    INPUT_FORMAT = "pcm16"

    # Output audio
    OUTPUT_SAMPLE_RATE = 24000
    OUTPUT_CHANNELS = 1
    OUTPUT_FORMAT = "pcm16"

    # VAD settings
    VAD_THRESHOLD = 0.5
    VAD_PREFIX_PADDING_MS = 300
    VAD_SILENCE_DURATION_MS = 500

    @classmethod
    def get_input_frame_size(cls, duration_ms: int = 100) -> int:
        """Get frame size for input audio"""
        return int(cls.INPUT_SAMPLE_RATE * duration_ms / 1000)

    @classmethod
    def get_output_frame_size(cls, duration_ms: int = 100) -> int:
        """Get frame size for output audio"""
        return int(cls.OUTPUT_SAMPLE_RATE * duration_ms / 1000)


class VideoConfig:
    """Video configuration for multimodal support"""

    # Input video
    INPUT_WIDTH = 640
    INPUT_HEIGHT = 480
    INPUT_FPS = 15
    INPUT_FORMAT = "jpeg"

    @classmethod
    def get_frame_interval_ms(cls) -> int:
        """Get interval between frames in milliseconds"""
        return int(1000 / cls.INPUT_FPS)