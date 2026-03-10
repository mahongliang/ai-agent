"""
Audio processor for handling audio buffers and VAD
"""

import asyncio
import base64
import io
import logging
from typing import Optional, Callable, Awaitable

import numpy as np

from realtime_api.config import get_settings

logger = logging.getLogger(__name__)


class AudioProcessor:
    """Processes audio buffers and detects speech activity"""

    def __init__(
        self,
        sample_rate: int = 24000,
        vad_threshold: float = 0.5,
        silence_duration_ms: int = 500,
        speech_callback: Optional[Callable[[bytes], Awaitable[None]]] = None,
    ):
        self.sample_rate = sample_rate
        self.vad_threshold = vad_threshold
        self.silence_duration_ms = silence_duration_ms
        self.speech_callback = speech_callback

        # Audio buffer
        self._buffer: bytearray = bytearray()
        self._is_speaking = False
        self._silence_samples = 0
        self._speech_start_sample = 0

        # VAD state
        self._energy_threshold = 0.01  # Will be calibrated

    def append_audio(self, audio_base64: str) -> None:
        """Append base64 encoded audio to buffer"""
        audio_bytes = base64.b64decode(audio_base64)
        self._buffer.extend(audio_bytes)

    def get_audio_bytes(self) -> bytes:
        """Get the current audio buffer"""
        return bytes(self._buffer)

    def clear_buffer(self) -> None:
        """Clear the audio buffer"""
        self._buffer = bytearray()
        self._is_speaking = False
        self._silence_samples = 0

    def process_audio_chunk(self, audio_bytes: bytes) -> dict:
        """
        Process a chunk of audio for VAD.
        Returns dict with speech detection info.
        """
        # Convert bytes to numpy array (PCM16)
        audio_array = np.frombuffer(audio_bytes, dtype=np.int16)
        audio_float = audio_array.astype(np.float32) / 32768.0

        # Calculate RMS energy
        rms = np.sqrt(np.mean(audio_float ** 2))

        # Simple energy-based VAD
        is_speech = rms > self._energy_threshold

        result = {
            "is_speech": is_speech,
            "energy": float(rms),
            "speech_started": False,
            "speech_stopped": False,
        }

        samples_per_chunk = len(audio_array)
        samples_per_ms = self.sample_rate / 1000

        if is_speech:
            if not self._is_speaking:
                # Speech started
                self._is_speaking = True
                self._speech_start_sample = len(self._buffer) - len(audio_bytes)
                result["speech_started"] = True
                logger.debug(f"Speech started at sample {self._speech_start_sample}")
            self._silence_samples = 0
        else:
            if self._is_speaking:
                self._silence_samples += samples_per_chunk
                silence_ms = self._silence_samples / samples_per_ms

                if silence_ms >= self.silence_duration_ms:
                    # Speech stopped
                    self._is_speaking = False
                    result["speech_stopped"] = True
                    logger.debug(f"Speech stopped after {silence_ms:.0f}ms silence")

        return result

    def get_speech_start_ms(self) -> int:
        """Get speech start position in milliseconds"""
        return int(self._speech_start_sample / (self.sample_rate / 1000))

    def resample_audio(
        self,
        audio_bytes: bytes,
        from_rate: int,
        to_rate: int
    ) -> bytes:
        """Resample audio to a different sample rate"""
        if from_rate == to_rate:
            return audio_bytes

        # Simple linear interpolation resampling
        audio_array = np.frombuffer(audio_bytes, dtype=np.int16)
        ratio = to_rate / from_rate
        new_length = int(len(audio_array) * ratio)

        indices = np.linspace(0, len(audio_array) - 1, new_length)
        resampled = np.interp(indices, np.arange(len(audio_array)), audio_array)
        resampled = resampled.astype(np.int16)

        return resampled.tobytes()

    @staticmethod
    def pcm16_to_base64(audio_bytes: bytes) -> str:
        """Convert PCM16 bytes to base64 string"""
        return base64.b64encode(audio_bytes).decode("utf-8")

    @staticmethod
    def base64_to_pcm16(audio_base64: str) -> bytes:
        """Convert base64 string to PCM16 bytes"""
        return base64.b64decode(audio_base64)


class AudioBuffer:
    """Circular audio buffer for streaming"""

    def __init__(self, max_duration_seconds: float = 30.0, sample_rate: int = 24000):
        self.sample_rate = sample_rate
        self.max_samples = int(max_duration_seconds * sample_rate)
        self._buffer = np.zeros(self.max_samples, dtype=np.int16)
        self._write_pos = 0
        self._read_pos = 0
        self._count = 0

    def write(self, audio_bytes: bytes) -> int:
        """Write audio bytes to buffer"""
        audio = np.frombuffer(audio_bytes, dtype=np.int16)
        n_samples = len(audio)

        for i in range(n_samples):
            self._buffer[self._write_pos] = audio[i]
            self._write_pos = (self._write_pos + 1) % self.max_samples
            if self._count < self.max_samples:
                self._count += 1
            else:
                self._read_pos = (self._read_pos + 1) % self.max_samples

        return n_samples

    def read(self, n_samples: int) -> bytes:
        """Read n samples from buffer"""
        if n_samples > self._count:
            n_samples = self._count

        result = np.zeros(n_samples, dtype=np.int16)
        for i in range(n_samples):
            result[i] = self._buffer[self._read_pos]
            self._read_pos = (self._read_pos + 1) % self.max_samples
            self._count -= 1

        return result.tobytes()

    def get_available_samples(self) -> int:
        """Get number of available samples"""
        return self._count

    def clear(self) -> None:
        """Clear the buffer"""
        self._write_pos = 0
        self._read_pos = 0
        self._count = 0