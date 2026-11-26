# Security Policy

## Supported Versions
| Version | Supported |
|---|---|
| 1.0.x | Yes |

## Reporting a Vulnerability
We take the security of KlipForge and the safety of our users' media and systems seriously.
If you discover a security vulnerability or potential threat:
1. Do NOT open a public GitHub issue.
2. Send an email with reproduction steps and proof-of-concept to security@klipforge.org (or report via private GitHub Security Advisory).
3. We will respond within 48 hours to confirm receipt and coordinate a patch.

## Security Architecture Principles
- **Loopback Binding Only:** The web interface binds exclusively to `127.0.0.1` by default.
- **Path Traversal Protection:** All file paths are resolved and strictly validated against safe project root directories.
- **Untrusted Input Sanitization:** Video transcripts, audio metadata, and external URLs are treated as untrusted data to prevent prompt injection and command injection. Subprocess calls use argument vectors instead of shell execution strings.
