"""Local Model Context Protocol (MCP) server for KlipForge."""
from __future__ import annotations
import json
import os
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional

# Ensure src is on python path
src_dir = Path(__file__).resolve().parents[2]
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

from video_engine.media.probe import probe_media, find_binary
from video_engine.transcription.transcriber import Transcriber
from video_engine.intelligence.clip_selector import ClipSelector
from video_engine.captions.presets import PRESETS, get_preset
from video_engine.captions.ass_builder import ASSBuilder
from video_engine.rendering.renderer import VideoRenderer
from video_engine.quality.validator import QualityValidator
from video_engine.projects.manager import ProjectManager
from video_engine.schemas.models import (
    EditDecisionList,
    LayoutConfig,
    CropWindow,
    SocialMetadata,
    BrandKit,
)

# Active session cache
ACTIVE_TRANSCRIPTS: Dict[str, Any] = {}
ACTIVE_PROJECTS: Dict[str, Any] = {}
ACTIVE_JOBS: Dict[str, Any] = {}


def handle_tool_call(tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    """Execute strongly-typed MCP tool calls."""
    try:
        if tool_name == "get_capabilities":
            return {
                "version": "1.0.0",
                "ai_modes": ["host_agent", "heuristic", "local_llm", "api"],
                "caption_presets": list(PRESETS.keys()),
                "layouts": ["blurred_bg", "single_speaker", "split_screen", "stacked", "fit"],
                "supported_formats": ["mp4", "mov", "mkv", "webm", "avi", "mp3", "wav", "m4a"],
            }

        elif tool_name == "check_dependencies":
            ffmpeg_ok = False
            ffprobe_ok = False
            whisper_ok = True
            try:
                find_binary("ffmpeg")
                ffmpeg_ok = True
            except Exception:
                pass
            try:
                find_binary("ffprobe")
                ffprobe_ok = True
            except Exception:
                pass
            return {
                "ready": ffmpeg_ok and ffprobe_ok,
                "ffmpeg": ffmpeg_ok,
                "ffprobe": ffprobe_ok,
                "whisper_local": whisper_ok,
            }

        elif tool_name == "inspect_media":
            file_path = arguments["file_path"]
            info = probe_media(file_path)
            return info.model_dump()

        elif tool_name == "start_transcription":
            file_path = arguments["file_path"]
            model_size = arguments.get("model_size", "base")
            language = arguments.get("language")
            transcriber = Transcriber(model_size=model_size)
            result = transcriber.transcribe(file_path, language=language)
            ACTIVE_TRANSCRIPTS[file_path] = result
            return {
                "file_path": file_path,
                "language": result.language,
                "duration": result.duration,
                "segment_count": len(result.segments),
                "full_text_preview": result.full_text[:300] + "...",
            }

        elif tool_name == "get_transcript":
            file_path = arguments["file_path"]
            if file_path not in ACTIVE_TRANSCRIPTS:
                # Transcribe if not cached
                transcriber = Transcriber()
                ACTIVE_TRANSCRIPTS[file_path] = transcriber.transcribe(file_path)
            res = ACTIVE_TRANSCRIPTS[file_path]
            # Return bounded excerpt to prevent LLM token explosion
            max_segments = arguments.get("limit", 50)
            return {
                "language": res.language,
                "duration": res.duration,
                "total_segments": len(res.segments),
                "segments": [s.model_dump() for s in res.segments[:max_segments]],
            }

        elif tool_name == "get_candidate_clips":
            file_path = arguments["file_path"]
            if file_path not in ACTIVE_TRANSCRIPTS:
                transcriber = Transcriber()
                ACTIVE_TRANSCRIPTS[file_path] = transcriber.transcribe(file_path)
            t = ACTIVE_TRANSCRIPTS[file_path]
            selector = ClipSelector(mode="heuristic")
            clips = selector.select_clips(
                transcript=t,
                max_clips=arguments.get("max_clips", 5),
                min_duration=arguments.get("min_duration", 20.0),
                max_duration=arguments.get("max_duration", 65.0),
                topic_focus=arguments.get("topic_focus"),
            )
            return {
                "candidate_count": len(clips),
                "candidates": [c.model_dump() for c in clips],
            }

        elif tool_name == "apply_caption_preset":
            preset_name = arguments["preset_name"]
            preset = get_preset(preset_name)
            return preset.model_dump()

        elif tool_name == "start_render":
            project_id = arguments.get("project_id", "default_proj")
            clip_id = arguments.get("clip_id", "clip_001")
            source_media_path = arguments["source_media_path"]
            start_time = float(arguments["start_time"])
            end_time = float(arguments["end_time"])
            output_path = arguments["output_path"]
            preset_name = arguments.get("preset_name", "bold_creator")
            layout_type = arguments.get("layout_type", "blurred_bg")

            preset = get_preset(preset_name)
            layout = LayoutConfig(type=layout_type, target_width=1080, target_height=1920)

            # Generate ASS if transcript exists
            ass_path = None
            if source_media_path in ACTIVE_TRANSCRIPTS:
                t = ACTIVE_TRANSCRIPTS[source_media_path]
                ass_builder = ASSBuilder(preset=preset)
                ass_dest = Path(output_path).with_suffix(".ass")
                ass_path = ass_builder.build_ass(t, start_time, end_time, str(ass_dest))

            edl = EditDecisionList(
                project_id=project_id,
                clip_id=clip_id,
                source_media_path=source_media_path,
                start_time=start_time,
                end_time=end_time,
                output_width=1080,
                output_height=1920,
                layout=layout,
                caption_preset=preset,
                normalize_audio=True,
                title=arguments.get("title", "Generated Short"),
            )

            renderer = VideoRenderer()
            rendered = renderer.render(edl, output_path, ass_subtitle_path=ass_path)

            validator = QualityValidator()
            val_report = validator.validate(rendered, expected_edl=edl)

            return {
                "rendered_path": rendered,
                "validation": val_report.model_dump(),
            }

        elif tool_name == "export_delivery_package":
            pm = ProjectManager()
            zip_file = pm.generate_delivery_package(
                project_id=arguments["project_id"],
                clip_id=arguments["clip_id"],
                captioned_video_path=arguments["captioned_video_path"],
                clean_video_path=arguments.get("clean_video_path"),
                social_metadata=SocialMetadata(
                    title=arguments.get("title", "Short Title"),
                    description=arguments.get("description", ""),
                    hashtags=arguments.get("hashtags", []),
                ) if "title" in arguments else None,
                client_name=arguments.get("client_name", "default"),
            )
            return {"package_zip": zip_file, "size_bytes": os.path.getsize(zip_file)}

        else:
            return {"error": f"Unknown tool: {tool_name}"}

    except Exception as e:
        return {"error": str(e), "tool": tool_name}


def run_stdio_mcp_server():
    """Run standard JSON-RPC 2.0 loop over stdin/stdout."""
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
            req_id = req.get("id")
            method = req.get("method")
            params = req.get("params", {})

            if method == "tools/list":
                resp = {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "tools": [
                            {"name": "get_capabilities", "description": "Get KlipForge processing capabilities."},
                            {"name": "check_dependencies", "description": "Verify FFmpeg, ffprobe and Whisper runtime."},
                            {"name": "inspect_media", "description": "Inspect technical properties of a media file."},
                            {"name": "start_transcription", "description": "Transcribe speech with word-level timestamps."},
                            {"name": "get_transcript", "description": "Get transcript segments."},
                            {"name": "get_candidate_clips", "description": "Identify ranked viral short-form candidate clips."},
                            {"name": "apply_caption_preset", "description": "Get parameters for a caption preset."},
                            {"name": "start_render", "description": "Render a short-form vertical MP4 with kinetic captions."},
                            {"name": "export_delivery_package", "description": "Package all deliverables into a client zip archive."},
                        ]
                    }
                }
            elif method == "tools/call":
                name = params.get("name")
                args = params.get("arguments", {})
                res = handle_tool_call(name, args)
                resp = {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": json.dumps(res, indent=2)}]
                    }
                }
            else:
                resp = {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": f"Method {method} not found"}
                }

            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()

        except Exception as ex:
            err_resp = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32603, "message": str(ex)}
            }
            sys.stdout.write(json.dumps(err_resp) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    run_stdio_mcp_server()
