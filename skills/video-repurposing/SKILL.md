---
name: video-repurposing
description: Universal AI video repurposing and short-form content production toolkit. Convert authorized long-form media into viral 9:16 Shorts, Reels, and TikTok clips with kinetic captions, smart reframing, and professional client delivery packaging.
---

# Video Repurposing Skill

This skill teaches coding agents how to autonomously discover, plan, and produce high-retention short-form video assets from authorized long-form media using the local KlipForge engine.

## Quick Workflow Guide
1. **Inspect Media:** Call `inspect_media(file_path)` to verify dimensions, duration, and audio presence.
2. **Transcribe Speech:** Call `start_transcription(file_path)` to generate word-level timestamps.
3. **Discover Candidate Moments:** Call `get_candidate_clips(file_path, min_duration=20, max_duration=60)`.
4. **Select or Refine Edit Boundaries:** Choose the strongest hook segment or refine `start_time` and `end_time` based on user guidance.
5. **Choose Caption Style:** Select from presets: `bold_creator`, `minimal_cinematic`, `professional_business`, `karaoke`, `high_contrast`, `modern_podcast`.
6. **Render Short-Form Video:** Call `start_render(source_media_path, start_time, end_time, output_path, preset_name)`.
7. **Package Deliverables:** Call `export_delivery_package(...)` to produce client-ready captioned MP4, clean MP4, SRT, and ZIP archive.

## Key Rules & Guidelines
- **Always preserve original source media:** All operations are non-destructive.
- **Respect safe-zones:** Keep captions within 140–180px from bottom to prevent platform UI overlay clipping.
- **Never fabricate transcript text:** Work strictly with the actual speech detected in the media.
- For tool details and schemas, consult `references/tools.md` and `references/presets.md`.
