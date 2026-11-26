"""Media inspection using ffprobe."""
from __future__ import annotations
import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Optional
from video_engine.schemas.models import MediaInfo


def find_binary(binary_name: str) -> str:
    """Find path to executable binary (checking venv, PATH, and known static locations)."""
    # 1. Check system PATH
    found = shutil.which(binary_name)
    if found:
        return found
    
    # 2. Check local venv
    venv_bin = Path(__file__).resolve().parents[3] / ".venv" / "bin" / binary_name
    if venv_bin.exists() and os.access(venv_bin, os.X_OK):
        return str(venv_bin)

    # 3. Check standard search locations
    potential_paths = [
        os.path.expanduser("~/.local/bin/" + binary_name),
        "/opt/homebrew/bin/" + binary_name,
        "/usr/local/bin/" + binary_name,
        "/usr/bin/" + binary_name,
    ]
    for p in potential_paths:
        if os.path.exists(p) and os.access(p, os.X_OK):
            return p

    raise FileNotFoundError(f"Could not locate '{binary_name}'. Ensure ffmpeg/ffprobe is installed.")


def probe_media(file_path: str) -> MediaInfo:
    """Extract complete technical metadata for video/audio file."""
    path = Path(file_path).resolve()
    if not path.exists():
        raise FileNotFoundError(f"Source file not found: {file_path}")
    if not os.access(path, os.R_OK):
        raise PermissionError(f"Permission denied reading file: {file_path}")

    ffprobe = find_binary("ffprobe")
    cmd = [
        ffprobe,
        "-v", "quiet",
        "-print_format", "json",
        "-show_format",
        "-show_streams",
        str(path)
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    except (subprocess.CalledProcessError, RuntimeError) as e:
        raise RuntimeError(f"ffprobe failed to probe media '{file_path}': {e}") from e
    data = json.loads(result.stdout)

    format_info = data.get("format", {})
    streams = data.get("streams", [])

    duration = float(format_info.get("duration", 0.0))
    size_bytes = int(format_info.get("size", 0))
    bitrate = int(format_info.get("bit_rate")) if format_info.get("bit_rate") else None

    video_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)

    width = 0
    height = 0
    fps = 30.0
    video_codec = "none"

    if video_stream:
        width = int(video_stream.get("width", 0))
        height = int(video_stream.get("height", 0))
        video_codec = video_stream.get("codec_name", "unknown")
        # Parse frame rate (e.g., '30/1' or '29.97')
        r_frame_rate = video_stream.get("r_frame_rate", "30/1")
        if "/" in r_frame_rate:
            num, den = r_frame_rate.split("/")
            fps = float(num) / float(den) if float(den) > 0 else 30.0
        else:
            fps = float(r_frame_rate) if r_frame_rate else 30.0

    audio_codec = None
    sample_rate = None
    channels = None

    if audio_stream:
        audio_codec = audio_stream.get("codec_name")
        sample_rate = int(audio_stream.get("sample_rate", 44100))
        channels = int(audio_stream.get("channels", 2))

    aspect_ratio = "16:9"
    if width > 0 and height > 0:
        ratio = width / height
        if abs(ratio - (9/16)) < 0.05:
            aspect_ratio = "9:16"
        elif abs(ratio - 1.0) < 0.05:
            aspect_ratio = "1:1"
        elif abs(ratio - (4/5)) < 0.05:
            aspect_ratio = "4:5"
        elif abs(ratio - (16/9)) < 0.05:
            aspect_ratio = "16:9"
        else:
            aspect_ratio = f"{width}:{height}"

    return MediaInfo(
        file_path=str(path),
        duration=duration,
        width=width,
        height=height,
        fps=round(fps, 3),
        video_codec=video_codec,
        audio_codec=audio_codec,
        audio_sample_rate=sample_rate,
        audio_channels=channels,
        bitrate=bitrate,
        size_bytes=size_bytes,
        aspect_ratio=aspect_ratio,
    )
