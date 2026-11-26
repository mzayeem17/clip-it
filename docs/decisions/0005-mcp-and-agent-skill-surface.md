# ADR 0005: Model Context Protocol (MCP) & Portable Skill Surface

## Status
Accepted

## Context
AI agents need to assist users in discovering clips, refining timestamps, previewing crops, and triggering renders. However, exposing unrestricted shell execution or unbounded file reads creates severe security vulnerabilities and token bloat.

## Decision
1. Implement an MCP Server over stdio implementing the standard JSON-RPC protocol.
2. Expose high-level, strongly-typed tools (`import_source`, `get_transcript_segment`, `get_candidate_clips`, `submit_clip_plan`, `generate_preview`, `start_render`, `export_delivery_package`).
3. Enforce strict filesystem sandboxing restricted to the active workspace/project directory.
4. Truncate and paginate transcript responses to prevent token overflow.
5. Create a self-contained `SKILL.md` that guides agents with explicit progressive disclosure patterns.

## Consequences
- Seamless integration with Antigravity, Claude Code, Cursor, and Codex.
- Bulletproof prompt injection resistance (transcripts are processed strictly as passive data).
