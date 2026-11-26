# License Compliance & Intellectual Property Audit

*Date: November 2026*  
*License Target: Apache License 2.0 for original project codebase*

---

## 1. Dependency License Audit

| Component | Upstream Project | License | Permitted for Commercial Use? | Redistribution & Linking Obligations |
|---|---|---|---|---|
| **Core Project Engine** | Video Repurposing Toolkit | Apache-2.0 | ✅ Yes | Grants copyright and patent licenses; requires NOTICE and attribution. |
| **FFmpeg Binary (Static)** | FFmpeg Project | LGPL v2.1+ / GPL v2+ (depending on build flags) | ✅ Yes (with compliance) | When built with `--enable-gpl` (for `libx264`, `libx265`), downstream distribution of binary is subject to GPL v2/v3. Our software invokes FFmpeg as an external subprocess (loosely coupled CLI), preserving Apache-2.0 for our Python/TS codebase under standard FSF separation principles. |
| **faster-whisper** | SYSTRAN / OpenAI | MIT License | ✅ Yes | Full commercial use allowed; keep copyright notices. |
| **CTranslate2** | SYSTRAN | MIT License | ✅ Yes | Full commercial use allowed. |
| **OpenCV Headless** | OpenCV team | Apache-2.0 | ✅ Yes | Full commercial use allowed. |
| **Pydantic** | Samuel Colvin / Pydantic Services | MIT License | ✅ Yes | Full commercial use allowed. |
| **FastAPI** | Sebastián Ramírez | MIT License | ✅ Yes | Full commercial use allowed. |
| **React / Vite / Tailwind** | Meta / Vite / Tailwind Labs | MIT License | ✅ Yes | Full commercial use allowed. |
| **Open-source Fonts** | Inter, Montserrat, Roboto, Bangers | SIL Open Font License 1.1 | ✅ Yes | Bundled fonts for ASS caption styling are 100% free for commercial and non-commercial video production. |

---

## 2. AI Model Weights Audit

- **Whisper Models (OpenAI / faster-whisper CTranslate2):**
  - Released by OpenAI under MIT License.
  - Model weights may be downloaded and run locally on user hardware for commercial content generation without licensing fees.
- **Local LLMs (Ollama / llama.cpp):**
  - Users supply or pull open-weight models (e.g. Llama 3, Mistral, Qwen, Gemma) governed by their respective community licenses.
  - Heuristic fallback mode uses zero neural model weights (100% deterministic code).

---

## 3. Intellectual Property & Commercial Safety Guidelines

1. **User Content Rights:** Users must possess authorization to edit source media. The software includes built-in provenance tracking and authorization metadata in all generated projects.
2. **No Proprietary Code Reused:** All code in this repository is written de novo or imported from audited permissive open-source libraries.
3. **No Unofficial Reverse Engineering:** No proprietary API reverse engineering or scraper exploits that violate platform computer fraud statutes.
