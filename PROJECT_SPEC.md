# Project Specification: KlipForge (Internal: clipforge / video_engine)
*Open-Source AI Video Repurposing Toolkit*

## 1. Overview
KlipForge is an open-source, local-first AI video repurposing engine designed to transform authorized long-form videos into high-retention short-form content (YouTube Shorts, Instagram Reels, TikTok, LinkedIn Video) without mandatory cloud subscriptions, recurring fees, or forced watermarks.

## 2. Core Functional Requirements
1. **Source Ingestion:** Local media (MP4, MOV, MKV, WebM, MP3, WAV), direct URLs, audio tracks, and podcast feeds with integrity validation.
2. **Audio Preprocessing & Extraction:** Lossless or high-fidelity audio stream extraction (16kHz mono WAV for Whisper).
3. **Transcription & Alignment:** Local CTranslate2 faster-whisper with word-level and segment-level timestamps, confidence scores, and language detection.
4. **Three-Tier Intelligence:**
   - *Mode A (Host Agent):* Leverages Antigravity / Claude Code / Codex via MCP tool calls.
   - *Mode B (Local Model & Heuristics):* Ollama / llama.cpp or deterministic rule-based analysis (speech pacing, pause frequency, hook keywords).
   - *Mode C (Optional BYO API):* Gemini, Anthropic, or OpenAI API keys stored securely.
5. **Smart Reframing & Layout Engine:**
   - 9:16 vertical crop, 1:1 square, 4:5 social, and 16:9 landscape.
   - Active speaker detection, dual-speaker split, stacked layout, screen + speaker PiP, and blurred background fit.
   - Kalman / EMA motion smoothing to eliminate camera jitter.
6. **Kinetic Caption Engine:**
   - Full ASS/SSA typography with word-level highlight animations (karaoke style).
   - High-contrast outlines, dropshadows, customizable margins, and safe-area margins.
   - Presets: Bold Creator, Minimal Cinematic, Professional Business, Karaoke, High Contrast, Luxury Editorial, Clean Documentary, Modern Podcast, Custom Brand.
7. **Audio Normalization:** EBU R128 loudness normalization (-14 LUFS, -1.0 dBFS true peak) and background audio ducking.
8. **Rendering & Export Engine:** Direct FFmpeg 7.0 hardware-accelerated pipeline (`h264_videotoolbox`, `h264_nvenc`, `libx264`).
9. **Universal Interfaces:**
   - Standalone CLI (`clipforge`)
   - Model Context Protocol (MCP) Server for Agents
   - Portable Agent Skill (`SKILL.md`)
   - Local Web UI Studio (FastAPI + React 19 / TypeScript)
10. **Agency Deliverables:** Client workspaces, brand kits, and complete client delivery packages (clean MP4, captioned MP4, SRT, VTT, metadata JSON, thumbnail, zip export).
