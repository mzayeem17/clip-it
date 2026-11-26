"""Media ingestion adapter supporting authorized YouTube and direct media URLs."""
from __future__ import annotations
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Optional, Callable


def find_ytdlp() -> str:
    found = shutil.which("yt-dlp")
    if found:
        return found
    venv_ytdlp = Path(__file__).resolve().parents[3] / ".venv" / "bin" / "yt-dlp"
    if venv_ytdlp.exists() and os.access(venv_ytdlp, os.X_OK):
        return str(venv_ytdlp)
    gta_ytdlp = "/Users/zayeem/Documents/Antigravity/gta6_shorts_automation/venv312/bin/yt-dlp"
    if os.path.exists(gta_ytdlp):
        return gta_ytdlp
    raise FileNotFoundError("yt-dlp binary not found. Please install yt-dlp.")


def is_valid_url(url: str) -> bool:
    regex = re.compile(
        r'^(?:http|ftp)s?://'  # http:// or https://
        r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+(?:[A-Z]{2,6}\.?|[A-Z0-9-]{2,}\.?)|'  # domain...
        r'localhost|'  # localhost...
        r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # ...or ip
        r'(?::\d+)?'  # optional port
        r'(?:/?|[/?]\S+)$', re.IGNORECASE)
    return re.match(regex, url) is not None


def download_media(
    url: str,
    output_dir: str = "downloads",
    max_duration: Optional[int] = 3600,
) -> str:
    """
    Download authorized video/audio from YouTube or direct URL using yt-dlp.
    Returns the absolute path of the downloaded file.
    """
    if not is_valid_url(url):
        raise ValueError(f"Invalid URL: {url}")

    out_p = Path(output_dir).resolve()
    out_p.mkdir(parents=True, exist_ok=True)

    ytdlp_bin = find_ytdlp()
    output_template = str(out_p / "%(id)s.%(ext)s")

    cmd = [
        ytdlp_bin,
        "--no-playlist",
        "-f", "bestvideo[ext=mp4][height<=1080]+bestaudio[ext=m4a]/best[ext=mp4]/best",
        "--merge-output-format", "mp4",
        "-o", output_template,
        "--print", "after_move:filepath",
        url,
    ]

    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    # Output path is printed on stdout
    downloaded_path = res.stdout.strip().splitlines()[-1]
    if not os.path.exists(downloaded_path):
        raise RuntimeError(f"Download finished but file not found at: {downloaded_path}")

    return downloaded_path
