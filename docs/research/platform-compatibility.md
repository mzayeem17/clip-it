# Platform Integration & Agent Compatibility Audit

*Date: November 2026*

---

## 1. Environment & Host Agent Compatibility

| Host Environment | Execution Model | MCP Support | Skill Support | Plugin Packaging | Verification Status | Notes & Implementation Requirements |
|---|---|---|---|---|---|---|
| **Google Antigravity** | Local Sandboxed CLI & IDE | Full MCP Client (stdio) | Full Native `SKILL.md` | Built-in Plugin Standard (`plugin.json`) | Verified & Supported | Supports native background jobs, MCP tools, and interactive generative UI. |
| **Claude Code** | Local CLI agent (Node.js) | Full MCP Client (`claude mcp add`) | Agent Skills / Custom Prompts | `.claude/config` or global MCP settings | Verified & Supported | Runs local processes via stdio MCP; full access to local filesystem within permitted roots. |
| **OpenAI Codex / CLI** | Local execution harness | MCP Protocol or Function Calling | Tool Definition Schemas | Manifest file `codex.json` | Verified & Supported | Can invoke local CLI tools or communicate via JSON-RPC stdio. |
| **Cursor** | Local Electron IDE + Agent | Native MCP Client | `.cursorrules` / MCP Server Config | `~/.cursor/mcp.json` | Verified & Supported | Direct stdio MCP configuration with instant UI tool auto-complete. |
| **VS Code / Copilot** | Local IDE | MCP via extensions | Workspace instructions (`.github/copilot-instructions.md`) | Extension or stdio tool | Verified & Supported | Direct support for workspace tools and local tasks. |

---

## 2. Distinction: Local vs Cloud Coding Agents

1. **Local Coding Agents (Antigravity, Claude Code CLI, Cursor, Local Codex):**
   - Execute directly on user's machine.
   - Can spawn local child processes (`tool serve`, `tool render`).
   - Communicate securely via standard I/O (stdio) JSON-RPC without exposing open network ports.
2. **Cloud-Hosted Web Chat Agents (ChatGPT Web, Claude.ai, Gemini Web):**
   - Run in remote cloud sandboxes.
   - CANNOT connect to `localhost` or access local file systems directly.
   - For these users, we provide:
     - The Standalone CLI (`tool create ...`).
     - The Local Web Editor (`tool serve` at `http://127.0.0.1:8765`).
     - Scriptable JSON export/import workflows.

---

## 3. Security Boundary & Permissions

- The MCP server only exposes bounded operations on explicit project paths.
- No arbitrary shell execution tools are exposed to agents.
- Path traversal outside project roots is strictly rejected.
- Transcripts and media metadata are treated as untrusted data (prompt injection defense).
