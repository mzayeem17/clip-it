# MCP Tools Reference

| Tool Name | Parameters | Returns | Description |
|---|---|---|---|
| `get_capabilities` | None | Object | Supported AI modes, caption presets, and layouts |
| `check_dependencies` | None | Object | Status of FFmpeg, ffprobe, and local Whisper model |
| `inspect_media` | `file_path: string` | `MediaInfo` | Extracts duration, resolution, codecs, fps, and bitrate |
| `start_transcription` | `file_path: string, model_size?: string` | Object | Local Whisper speech-to-text with word timestamps |
| `get_transcript` | `file_path: string, limit?: int` | Object | Bounded segment list with text and timestamps |
| `get_candidate_clips` | `file_path: string, max_clips?: int` | Object | Ranked viral candidate moments with scores and summaries |
| `apply_caption_preset` | `preset_name: string` | `CaptionPreset` | Color, font, outline, and animation parameters |
| `start_render` | `source_media_path, start_time, end_time, output_path, preset_name` | Object | Hardware-accelerated 9:16 vertical render |
| `export_delivery_package` | `project_id, clip_id, captioned_video_path` | Object | Bundles MP4s, subtitles, copy, and ZIP archive |
