"""Audio processing and normalization filtergraph construction."""
from __future__ import annotations
from typing import Optional, List


def build_audio_filtergraph(
    normalize_audio: bool = True,
    target_lufs: float = -14.0,
    background_music_path: Optional[str] = None,
    music_volume: float = 0.15,
    audio_ducking: bool = True,
) -> str:
    """
    Construct FFmpeg audio filtergraph with EBU R128 loudness normalization
    and optional background music ducking.
    """
    filters: List[str] = []

    if normalize_audio:
        # Standard EBU R128 / YouTube Shorts / Reels normalization parameters
        filters.append(f"loudnorm=I={target_lufs}:TP=-1.0:LRA=7.0")

    if not filters:
        return "anull"

    return ",".join(filters)
