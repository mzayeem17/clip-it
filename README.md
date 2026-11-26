# KlipForge 🎬✨
### World-Class, 100% Free & Open-Source, Local-First AI Video Repurposing Toolkit

[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](https://opensource.org/licenses/Apache-2.0)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12-blue)](https://www.python.org/)
[![Hardware Acceleration](https://img.shields.io/badge/Hardware%20Accel-Apple%20Silicon%20%7C%20NVENC%20%7C%20VAAPI-green)](#hardware-optimization)
[![Local First](https://img.shields.io/badge/AI-100%25%20Local%20%7C%20No%20API%20Keys%20Required-success)](#triple-intelligence-architecture)
[![MCP Ready](https://img.shields.io/badge/MCP-Model%20Context%20Protocol-purple)](#agent-integrations)

> **"Bring your own AI. Bring your own content. Create without artificial limitations."**

KlipForge converts authorized long-form videos into viral, high-retention short-form content for **YouTube Shorts, Instagram Reels, TikTok, LinkedIn Video, and X** without monthly subscription fees, forced watermarks, credit quotas, or cloud privacy risks.

---

## ⚡ Key Highlights & Non-Negotiable Principles

- **100% Free & Open Source:** Licensed under Apache 2.0. No paywalls, no credit counters, no locked exports.
- **Local-First Privacy:** Runs entirely on your hardware. Transcripts and media never leave your machine unless you explicitly configure an external API.
- **Triple Intelligence Architecture:**
  - **Mode A (Host Agent):** Leverage your active Antigravity, Claude Code, or Codex session at zero added cost.
  - **Mode B (Free Local Intelligence):** 100% offline heuristic analysis + Ollama / llama.cpp local LLMs.
  - **Mode C (Optional BYO API):** Plug in your own Google Gemini, Anthropic, or OpenAI API key.
- **Kinetic ASS Captions:** Word-level karaoke animation with 10 built-in professional typography presets (Bold Creator, Minimal Cinematic, Cyberpunk Neon, etc.).
- **Smart Reframing:** Active speaker tracking, single-speaker crop, dual split-screen, and blurred background 9:16 layout.
- **Agency Monetization Ready:** Client workspaces, Brand Kits (logos, fonts, palettes), clean + captioned MP4 exports, SRT/VTT subtitles, and instant client delivery `.zip` packaging.
- **Universal Multi-Interface:** Run via **Standalone CLI**, **Local Visual Web Studio**, **MCP Server**, or portable **Agent Skill**.

---

## 🚀 5-Minute Quick Start

### 1. Prerequisites
- macOS (Apple Silicon or Intel), Linux x64, or Windows x64.
- Python 3.10+ and FFmpeg 7.0+.

### 2. Installation
```bash
# Clone the repository
git clone https://github.com/your-org/KlipForge.git
cd KlipForge

# Create and activate virtual environment
uv venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install in editable mode
uv pip install -e .

# Verify hardware & dependencies
klipforge doctor
```

### 3. Produce Your First Short in 1 Command
```bash
klipforge render \
  --source ./podcast.mp4 \
  --start 12.5 \
  --end 42.0 \
  --output ./exports/viral_short.mp4 \
  --style bold_creator \
  --layout blurred_bg
```

### 4. Launch the Local Visual Web Studio
```bash
klipforge serve --port 8765
```
Open **`http://127.0.0.1:8765`** in your browser to inspect footage, scrub timestamps, preview kinetic caption styles, and export delivery packages with one click.

---

## 🤖 AI Agent & MCP Integration

KlipForge is built from the ground up for autonomous coding agents.

### Google Antigravity & Claude Code
Add to your project or user MCP configuration (`plugins/antigravity/plugin.json` or `claude mcp add`):
```json
{
  "mcpServers": {
    "klipforge": {
      "command": ".venv/bin/python",
      "args": ["-m", "video_engine.mcp.server"]
    }
  }
}
```

### Agent Skill
Install the portable skill in `skills/video-repurposing/SKILL.md`. Your agent can now understand natural requests:
> *"Find the top 3 moments in this interview about marketing, apply the bold_creator caption style, and create a client delivery package for Acme Corp."*

---

## 🎨 10 Built-In Caption Presets

1. **Bold Creator:** High-retention uppercase text with Cyber Gold highlight and deep black drop outline.
2. **Minimal Cinematic:** Clean soft off-white typography with gentle sky blue accents for aesthetics.
3. **Professional Business:** High-clarity typography with electric indigo highlights for LinkedIn and keynote talks.
4. **Karaoke:** Real-time green word illumination following spoken cadence.
5. **High Contrast:** Neon lime on black dropshadow for high-action or noisy footage.
6. **Luxury Editorial:** Italic serif typography with warm amber highlights for fashion & lifestyle.
7. **Clean Documentary:** Modern sans newsroom typography with yellow accents.
8. **Modern Podcast:** Vivid orange accents optimized for studio discussions.
9. **Cyberpunk Neon:** Glowing magenta & cyan for gaming and tech content.
10. **Custom Brand:** Automatically pulls primary/secondary colors and fonts from your Client Brand Kit.

---

## 💼 Agency & Freelancer Monetization

KlipForge includes a dedicated operational guide:  
**[`Building a Video Repurposing Service With Free and Open-Source Tools`](docs/user-guide/building-a-video-repurposing-service.md)**

Learn how to:
- Onboard clients and configure distinct Brand Kits.
- Ingest authorized podcast, webinar, and YouTube footage.
- Deliver professional packages containing captioned MP4, clean B-roll MP4, `.srt` and `.vtt` subtitles, thumbnails, and SEO copy in one ZIP file.

---

## 🛠️ Performance & Hardware Optimization

| Task | Apple Silicon (M-Series) | NVIDIA RTX (CUDA) | Multi-Core CPU |
|---|---|---|---|
| **Audio Extraction (16kHz)** | ~0.2s | ~0.2s | ~0.4s |
| **Transcription (faster-whisper base)** | 5.2x Realtime | 8.5x Realtime | 2.8x Realtime |
| **9:16 Render (FFmpeg Hardware)** | ~120+ FPS (`videotoolbox`) | ~140+ FPS (`nvenc`) | ~45 FPS (`libx264`) |

---

## 📄 License & Attribution

Licensed under the **Apache License 2.0**. You are free to use, modify, distribute, and commercially exploit this toolkit. See [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE) for details.
