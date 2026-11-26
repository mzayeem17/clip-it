# Privacy Policy & Data Sovereignty

KlipForge is built on the principle of absolute privacy and local data sovereignty.

## 1. Zero Cloud Telemetry
- KlipForge does not collect, log, or transmit usage metrics, telemetry, or user behavior by default.
- There are no third-party tracking cookies or external analytics scripts.

## 2. Local-First Processing
- Video files, audio streams, and generated transcripts remain on your local device.
- All speech-to-text transcription (via faster-whisper) and facial tracking (via OpenCV) run locally on your CPU or GPU.

## 3. Third-Party AI Services
- No media, transcripts, or metadata are transmitted to external AI providers (such as OpenAI, Anthropic, or Google) unless you explicitly configure an API key and authorize the action.
- When using Mode A (Host Agent) or Mode B (Local LLM / Heuristics), 100% of processing remains on your machine.
