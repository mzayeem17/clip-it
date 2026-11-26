# Technology Evaluation & Architecture Selection

*Date: November 2026*  
*Author: Core Architecture Team*

---

## 1. Video Processing & Media Transformation

### FFmpeg vs MoviePy vs GStreamer
- **MoviePy:** Historically popular in Python AI scripts. *Evaluation: Rejected.* MoviePy loads uncompressed video frames into NumPy arrays in RAM, causing severe memory bloat (>16 GB RAM for a 30-minute 4K video) and catastrophic crashes. Subtitle rendering relies on ImageMagick which has known security vulnerabilities and severe font-rendering quirks.
- **GStreamer:** Powerful but complex native C bindings with difficult cross-platform distribution and fragile pipeline syntax for dynamic layout compositing.
- **Raw FFmpeg (v7.0+):** *Selected.* Direct CLI invocation or subprocess streaming with `libass`, `libfreetype`, `libharfbuzz`, and hardware encoders (`h264_videotoolbox`, `h264_nvenc`, `libx264`). Deterministic filtergraphs (`crop`, `scale`, `overlay`, `boxblur`, `ass`, `loudnorm`) execute with minimal memory overhead and zero intermediate disk bloat when piped.

---

## 2. Speech-to-Text & Timestamp Alignment

### Whisper Variants Evaluated:
1. **OpenAI Whisper (vanilla PyTorch):** Slow, high VRAM usage (often 4–8 GB), lacks quantization optimizations for CPU/Apple Silicon.
2. **whisper.cpp:** Extremely fast on CPU/Metal, but complex dynamic binding in Python environments and less flexible word-level alignment output compared to CTranslate2.
3. **MLX Whisper:** Excellent on Apple Silicon Mac, but strictly macOS-only, violating our cross-platform mandate.
4. **faster-whisper (CTranslate2):** *Selected as Default Core.* 4x faster than vanilla Whisper, 70% less memory usage, native `int8` and `float16` quantization, full support for CPU (AVX2/NEON) and CUDA, rock-solid word-level timestamps (`Word.start`, `Word.end`, `Word.probability`), robust VAD filter built-in.

---

## 3. Computer Vision & Smart Reframing

### Face Detection & Speaker Tracking:
- **MediaPipe:** Fast face detection and 468-point face mesh. Works well for front-facing subjects.
- **OpenCV (Haar Cascade & DNN Face Detector):** Lightweight, zero extra dependencies when OpenCV-headless is present, fast CPU inference.
- **Active-Speaker Estimation Strategy:**
  1. Detect all faces in candidate frame intervals.
  2. Compute face bounding box centers and motion variance.
  3. Correlate mouth/lip region optical flow with speech audio energy (VAD).
  4. Apply smooth exponential moving average (EMA) or Kalman filtering to avoid jerky camera movement.
  5. Fallback gracefully to stable two-speaker split or 9:16 blurred background crop when confidence is low.

---

## 4. Subtitle & Kinetic Caption Engine

### Rendering Techniques:
- **Canvas / WebGL rasterization:** Good for web preview, but slow for batch headless rendering.
- **SRT/VTT:** Only supports plain text without word-by-word highlight colors, animations, borders, or safe-area styling.
- **Advanced SubStation Alpha (ASS / SSA):** *Selected.* The industry standard for high-fidelity subtitle rendering in FFmpeg via `libass`.
  - Supports exact microsecond word-level karaoke timing (`{\k...}`).
  - Fine-grained font typography, margins, shadows, outline borders, multi-color highlighting, and alignment (`\an8`, `\an5`, `\an2`).
  - Zero performance penalty during FFmpeg encode.

---

## 5. Audio Normalization & Mastering

- **EBU R128 / ITU-R BS.1770:**
  - FFmpeg `loudnorm` filter (integrated loudness: -14 LUFS for YouTube Shorts / TikTok / Reels, true peak: -1.0 dBFS, loudness range: 7.0 LU).
  - Eliminates jarring volume discrepancies between quiet talking segments and music.
  - Automatic audio ducking: Sidechain compression lowers background music volume when speech is active.

---

## 6. AI Intelligence Modes

- **Mode A (Host Agent):** Leverages the parent LLM session (Antigravity, Claude Code, Codex) via MCP tools or Agent Skill prompts. Zero API key needed.
- **Mode B (Local LLM / Heuristic):**
  - Local LLM: Native integration with Ollama (`http://localhost:11434/api/generate`) or llama.cpp server.
  - Deterministic Heuristic Fallback: Scores candidate segments using speech pacing, sentence completeness, hook keyword signals, pause cadence, and topic boundary detection. Works 100% offline with zero external compute.
- **Mode C (Optional BYO API):** Direct SDK / HTTP connectors for Google Gemini (`google-genai`), Anthropic Claude, and OpenAI with secure local credential storage.

---

## 7. Web Application Stack

- **Backend:** FastAPI (Python 3.10–3.12) with Pydantic v2 data models, async job queues, SSE (Server-Sent Events) for live progress streaming, and strict localhost loopback binding (`127.0.0.1`).
- **Frontend:** Modern Single Page App (SPA) built with React 19, TypeScript, Vite, Tailwind CSS, Lucide icons, and Wavesurfer / HTML5 video canvas preview.
