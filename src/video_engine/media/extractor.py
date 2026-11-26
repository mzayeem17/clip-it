"""Audio stream extraction and preprocessing using FFmpeg."""
from __future__ import annotations
import subprocess
from pathlib import Path
from video_engine.media.probe import find_binary


def extract_audio_for_transcription(
    video_path: str,
    output_wav_path: Optional[str] = None
) -> str:
    """
    Extract audio as 16kHz mono 16-bit PCM WAV (ideal standard for Whisper models).
    """
    source = Path(video_path).resolve()
    if not source.exists():
        raise FileNotFoundError(f"Video file not found: {video_path}")

    if output_wav_path is None:
        target = source.with_suffix(".16k.wav")
    else:
        target = Path(output_wav_path).resolve()

    target.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg = find_binary("ffmpeg")

    cmd = [
        ffmpeg,
        "-y",               # Overwrite existing
        "-i", str(source),
        "-vn",              # Disable video
        "-acodec", "pcm_s16le",
        "-ar", "16000",     # 16kHz sample rate
        "-ac", "1",         # Mono channel
        str(target)
    ]

    subprocess.run(cmd, capture_output=True, text=True, check=True)
    return str(target)
