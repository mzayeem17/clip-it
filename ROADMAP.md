# Project Roadmap: KlipForge

## V1.0.0 — Initial Production Release (Current Target)
- Local media ingestion and inspection (MP4, MOV, WebM, MP3, WAV)
- High-accuracy local speech-to-text with faster-whisper
- Word-level timestamp extraction and alignment
- Smart 9:16 vertical reframing with face tracking & motion smoothing
- Kinetic subtitle engine with 10 presets (ASS formatting via libass)
- Triple intelligence modes (Host Agent, Local LLM/Heuristic, Optional API)
- Agency client workspaces and brand kit management
- Complete client delivery package generation (clean MP4, captioned MP4, SRT, VTT, metadata, zip)
- Local Web Editor (FastAPI + React 19 / TypeScript)
- Model Context Protocol (MCP) server & Portable Agent Skill (`SKILL.md`)
- Standalone CLI (`clipforge`)

## V1.1.0 — Multilingual & Enhanced Audio
- Right-to-left (RTL) script rendering optimizations (Arabic, Urdu, Hebrew)
- Automatic background music library integration with authorized royalty-free tracks
- Audio stem separation (vocals vs background music) via Demucs / Spleeter

## V1.2.0 — Multimodal B-Roll & Visual Intelligence
- Automatic relevant B-roll insertion from authorized open media libraries
- Active visual object tracking (products, whiteboard drawings, demonstrations)
- Scene transition presets (whip pan, glitch, subtle zoom, punch-in)

## V2.0.0 — Distributed & Collaborative Workflows
- Multi-GPU cluster rendering support for large agencies
- Live collaborative web timeline editing
- Direct publishing integrations for authorized social platform webhooks
