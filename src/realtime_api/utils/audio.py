"""
Audio utility functions
"""

import base64
import struct
from typing import List, Optional

import numpy as np


def pcm16_to_float32(pcm_bytes: bytes) -> np.ndarray:
    """Convert PCM16 bytes to float32 numpy array"""
    samples = np.frombuffer(pcm_bytes, dtype=np.int16)
    return samples.astype(np.float32) / 32768.0


def float32_to_pcm16(floats: np.ndarray) -> bytes:
    """Convert float32 numpy array to PCM16 bytes"""
    # Clip and convert
    floats = np.clip(floats, -1.0, 1.0)
    samples = (floats * 32767).astype(np.int16)
    return samples.tobytes()


def base64_to_pcm16(base64_str: str) -> bytes:
    """Decode base64 audio string to PCM16 bytes"""
    return base64.b64decode(base64_str)


def pcm16_to_base64(pcm_bytes: bytes) -> str:
    """Encode PCM16 bytes to base64 string"""
    return base64.b64encode(pcm_bytes).decode("utf-8")


def resample_audio(
    audio: np.ndarray,
    from_rate: int,
    to_rate: int
) -> np.ndarray:
    """
    Resample audio using linear interpolation.

    Args:
        audio: Float32 numpy array
        from_rate: Source sample rate
        to_rate: Target sample rate

    Returns:
        Resampled audio array
    """
    if from_rate == to_rate:
        return audio

    ratio = to_rate / from_rate
    new_length = int(len(audio) * ratio)

    indices = np.linspace(0, len(audio) - 1, new_length)
    resampled = np.interp(indices, np.arange(len(audio)), audio)

    return resampled


def mix_audio_streams(
    streams: List[np.ndarray],
    weights: Optional[List[float]] = None
) -> np.ndarray:
    """
    Mix multiple audio streams together.

    Args:
        streams: List of float32 numpy arrays
        weights: Optional weights for each stream

    Returns:
        Mixed audio array
    """
    if not streams:
        return np.array([], dtype=np.float32)

    # Find the longest stream
    max_len = max(len(s) for s in streams)

    # Pad shorter streams
    padded = []
    for s in streams:
        if len(s) < max_len:
            padded.append(np.pad(s, (0, max_len - len(s))))
        else:
            padded.append(s)

    # Mix with weights
    if weights:
        weights = np.array(weights).reshape(-1, 1)
        mixed = np.sum(np.array(padded) * weights, axis=0)
    else:
        mixed = np.mean(padded, axis=0)

    # Normalize to prevent clipping
    max_val = np.max(np.abs(mixed))
    if max_val > 1.0:
        mixed = mixed / max_val

    return mixed


def calculate_rms(audio: np.ndarray) -> float:
    """Calculate RMS energy of audio"""
    return float(np.sqrt(np.mean(audio ** 2)))


def calculate_db(audio: np.ndarray) -> float:
    """Calculate dB level of audio"""
    rms = calculate_rms(audio)
    if rms == 0:
        return -float("inf")
    return 20 * np.log10(rms)


def detect_silence(
    audio: np.ndarray,
    threshold_db: float = -40.0,
    min_silence_samples: int = 1000
) -> List[tuple]:
    """
    Detect silent regions in audio.

    Returns list of (start, end) sample indices for silent regions.
    """
    db = calculate_db(audio)
    threshold_rms = 10 ** (threshold_db / 20)

    is_silent = audio < threshold_rms

    regions = []
    start = None

    for i, silent in enumerate(is_silent):
        if silent and start is None:
            start = i
        elif not silent and start is not None:
            if i - start >= min_silence_samples:
                regions.append((start, i))
            start = None

    return regions


def create_sine_wave(
    frequency: float,
    duration_seconds: float,
    sample_rate: int = 24000,
    amplitude: float = 0.5
) -> np.ndarray:
    """Create a sine wave"""
    t = np.linspace(0, duration_seconds, int(sample_rate * duration_seconds), False)
    wave = amplitude * np.sin(2 * np.pi * frequency * t)
    return wave.astype(np.float32)