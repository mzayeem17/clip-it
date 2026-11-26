# Getting Started with Clip-It

This guide covers setup and basic operations across macOS, Linux, and Windows.

---

## 1. Operating System Setup

### macOS (Apple Silicon / Intel)
Ensure Homebrew or Python 3.10+ is installed.
```bash
brew install ffmpeg  # Or use Clip-It's bundled static binary detector
uv venv
source .venv/bin/activate
uv pip install -e .
clip-it doctor
```

### Linux (Ubuntu / Debian / Fedora)
```bash
sudo apt update && sudo apt install -y ffmpeg python3-pip
uv venv
source .venv/bin/activate
uv pip install -e .
clip-it doctor
```

### Windows (PowerShell)
```powershell
winget install Gyan.FFmpeg
uv venv
.venv\Scripts\Activate.ps1
uv pip install -e .
clip-it doctor
```

---

## 2. CLI Command Quick Reference

- `clip-it doctor`: Check system health and encoders.
- `clip-it inspect <file>`: View technical video/audio properties.
- `clip-it transcribe <file>`: Generate speech-to-text transcript.
- `clip-it clips <file> --limit 5`: Identify top 5 candidate moments.
- `clip-it render --source <file> --start <s> --end <e> --output <out.mp4>`: Render 9:16 vertical short.
- `clip-it serve`: Launch local visual web editor at `http://127.0.0.1:8765`.
