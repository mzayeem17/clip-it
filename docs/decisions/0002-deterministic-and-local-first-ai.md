# ADR 0002: Deterministic & Local-First AI Architecture

## Status
Accepted

## Context
Requiring paid API keys or an active internet connection violates our core non-negotiable principle: "No mandatory API key, 100% free, local-first." In addition, users processing confidential or embargoed footage must be guaranteed 100% data privacy.

## Decision
1. Default to local transcription using `faster-whisper` (CTranslate2) with automatic hardware acceleration detection (Apple Silicon NEON, NVIDIA CUDA, CPU int8).
2. For intelligence and clipping:
   - Provide a deterministic heuristic engine that analyzes speech cadence, pause frequencies, keyword signals, and VAD audio energy to rank clips without any neural model or network call.
   - Support local LLMs via Ollama / llama.cpp when available.
   - Support Host Agent intelligence via MCP where the agent already running the session supplies the clip decisions.
3. Completely disable external network telemetry.

## Consequences
- The toolkit works reliably even on an airplane or in air-gapped secure corporate networks.
- Predictable, deterministic behavior with zero monthly operational costs.
