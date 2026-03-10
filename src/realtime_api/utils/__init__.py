"""
Utilities package
"""

from realtime_api.utils.auth import (
    create_token,
    verify_token,
    get_user_id,
    AuthMiddleware,
)
from realtime_api.utils.audio import (
    pcm16_to_float32,
    float32_to_pcm16,
    base64_to_pcm16,
    pcm16_to_base64,
    resample_audio,
    calculate_rms,
)

__all__ = [
    # Auth
    "create_token",
    "verify_token",
    "get_user_id",
    "AuthMiddleware",
    # Audio
    "pcm16_to_float32",
    "float32_to_pcm16",
    "base64_to_pcm16",
    "pcm16_to_base64",
    "resample_audio",
    "calculate_rms",
]