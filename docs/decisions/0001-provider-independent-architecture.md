# ADR 0001: Provider-Independent Processing Architecture

## Status
Accepted

## Context
Commercial video repurposing tools rely strictly on closed, proprietary cloud backends. Users become locked into single AI vendors, subject to credit inflation, API outages, and privacy risks. Furthermore, developers and agents need to interact with the engine uniformly across CLI, MCP, Web UI, and Agent Skills.

## Decision
We decouple all video ingestion, transcription, analysis, layout planning, and rendering into a pure local Python engine (`src/video_engine`).
- All frontends (FastAPI Web App, Standalone CLI, MCP Server, and Agent Skill) interface directly with the same underlying domain modules.
- The AI intelligence layer operates through an abstract interface (`IntelligenceProvider`) supporting three modes:
  1. Host Agent (Antigravity/Claude Code/Codex)
  2. Local Models (Ollama, llama.cpp, and deterministic heuristics)
  3. External APIs (Google Gemini, Anthropic, OpenAI) via user-provided credentials.

## Consequences
- Single source of truth for all video editing logic.
- Zero code duplication between CLI, Web, and Agent tools.
- Easy to test and benchmark headless.
