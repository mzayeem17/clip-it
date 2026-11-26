# AGENTS.md — Agent Collaboration & System Context

Welcome to the KlipForge project. This document guides AI agents (Antigravity, Claude Code, Codex, Cursor, and custom subagents) interacting with or extending this repository.

## Architecture Principles
1. **Single Processing Core:** All interfaces (CLI, Web UI, MCP, and Agent Skill) call `src/video_engine`. Never write duplicate processing code.
2. **Deterministic & Safe Subprocesses:** Never execute arbitrary shell strings. Always pass array arguments to `subprocess.run` with timeouts and validation.
3. **Data Contracts:** All data models must inherit from `pydantic.BaseModel` in `src/video_engine/schemas/` with strict validation.
4. **Local First:** Do not introduce unapproved network requests or cloud telemetry.
5. **Non-destructive:** Always treat source media as immutable. Edits belong in project JSON files.

## Running Engine Commands
- Virtual Environment: `.venv/bin/python`
- Run CLI: `.venv/bin/python -m video_engine.cli.main --help`
- Run Tests: `.venv/bin/python -m unittest discover tests` or `pytest`
- Run MCP Server: `.venv/bin/python -m video_engine.mcp.server`
- Run Local Web App: `.venv/bin/python -m video_engine.web.server`
