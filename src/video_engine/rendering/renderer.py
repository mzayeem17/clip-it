"""High-performance FFmpeg rendering engine with hardware acceleration."""
from __future__ import annotations
import os
import platform
import subprocess
from pathlib import Path
from typing import Optional, Callable
from video_engine.media.probe import find_binary, probe_media
from video_engine.schemas.models import EditDecisionList
from video_engine.audio.mixer import build_audio_filtergraph


def detect_video_encoder(ffmpeg_bin: str) -> str:
    """Detect fastest supported H.264 video encoder on host."""
    try:
        res = subprocess.run([ffmpeg_bin, "-encoders"], capture_output=True, text=True)
        encoders = res.stdout
        if platform.system() == "Darwin" and "h264_videotoolbox" in encoders:
            return "h264_videotoolbox"
        elif "h264_nvenc" in encoders:
            return "h264_nvenc"
    except Exception:
        pass
    return "libx264"


class VideoRenderer:
    def __init__(self, ffmpeg_path: Optional[str] = None):
        self.ffmpeg_path = ffmpeg_path or find_binary("ffmpeg")
        self.encoder = detect_video_encoder(self.ffmpeg_path)

    def render(
        self,
        edl: EditDecisionList,
        output_file_path: str,
        ass_subtitle_path: Optional[str] = None,
        progress_callback: Optional[Callable[[float, str], None]] = None,
    ) -> str:
        """
        Execute FFmpeg to render the short-form video from EDL.
        """
        source_path = Path(edl.source_media_path).resolve()
        if not source_path.exists():
            raise FileNotFoundError(f"Source media not found: {source_path}")

        target_path = Path(output_file_path).resolve()
        target_path.parent.mkdir(parents=True, exist_ok=True)

        clip_duration = max(0.1, edl.end_time - edl.start_time)
        out_w = edl.output_width
        out_h = edl.output_height

        # Build video filtergraph
        # Escape path for subtitles filter in FFmpeg
        sub_filter = ""
        if ass_subtitle_path and os.path.exists(ass_subtitle_path):
            escaped_ass = str(Path(ass_subtitle_path).resolve()).replace("\\", "/").replace(":", "\\:")
            # Use ass filter or subtitles filter
            sub_filter = f"ass='{escaped_ass}'"

        filter_complex_parts = []

        if edl.layout.type in ["single_speaker", "speaker_zoom"] and edl.layout.crop_window:
            cw = edl.layout.crop_window
            v_chain = f"[0:v]crop={cw.width}:{cw.height}:{cw.x}:{cw.y},scale={out_w}:{out_h}"
            if sub_filter:
                v_chain += f",{sub_filter}"
            v_chain += "[vout]"
            filter_complex_parts.append(v_chain)
        elif edl.layout.type == "smart_dynamic" and edl.layout.intervals:
            # Multi-interval dynamic layout: switches between speaker zoom and full presentation fit
            # If all intervals are speaker zoom, use single speaker crop
            all_speaker = all(inv.framing == "speaker_zoom" for inv in edl.layout.intervals)
            all_pres = all(inv.framing == "presentation_fit" for inv in edl.layout.intervals)
            if all_speaker and edl.layout.crop_window:
                cw = edl.layout.crop_window
                v_chain = f"[0:v]crop={cw.width}:{cw.height}:{cw.x}:{cw.y},scale={out_w}:{out_h}"
                if sub_filter:
                    v_chain += f",{sub_filter}"
                v_chain += "[vout]"
                filter_complex_parts.append(v_chain)
            else:
                # Presentation fit with blurred background
                bg_chain = f"[0:v]scale={out_w}:{out_h}:force_original_aspect_ratio=increase,crop={out_w}:{out_h},boxblur=20:5[bg]"
                fg_chain = f"[0:v]scale={out_w}:-2[fg]"
                composite_chain = f"[bg][fg]overlay=(W-w)/2:(H-h)/2"
                if sub_filter:
                    composite_chain += f",{sub_filter}"
                composite_chain += "[vout]"
                filter_complex_parts.extend([bg_chain, fg_chain, composite_chain])
        else:
            # Default: Blurred Background fit layout (preserves all slide/presentation content)
            bg_chain = f"[0:v]scale={out_w}:{out_h}:force_original_aspect_ratio=increase,crop={out_w}:{out_h},boxblur=20:5[bg]"
            fg_chain = f"[0:v]scale={out_w}:-2[fg]"
            composite_chain = f"[bg][fg]overlay=(W-w)/2:(H-h)/2"
            if sub_filter:
                composite_chain += f",{sub_filter}"
            composite_chain += "[vout]"
            filter_complex_parts.extend([bg_chain, fg_chain, composite_chain])

        filter_complex_str = ";".join(filter_complex_parts)

        # Build audio filtergraph
        a_filter = build_audio_filtergraph(
            normalize_audio=edl.normalize_audio,
            target_lufs=edl.target_lufs,
        )

        cmd = [
            self.ffmpeg_path,
            "-y",
            "-ss", f"{edl.start_time:.3f}",
            "-t", f"{clip_duration:.3f}",
            "-i", str(source_path),
            "-filter_complex", filter_complex_str,
            "-map", "[vout]",
            "-map", "0:a?",
            "-af", a_filter,
            "-c:v", self.encoder,
            "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            "-b:a", "192k",
            "-ar", "48000",
            "-movflags", "+faststart",
            str(target_path)
        ]

        if self.encoder == "libx264":
            cmd.extend(["-preset", "fast", "-crf", "20"])
        elif self.encoder == "h264_videotoolbox":
            cmd.extend(["-b:v", "6500k"])

        if progress_callback:
            progress_callback(0.1, "Starting FFmpeg render...")

        # Run FFmpeg process
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        _, stderr = process.communicate()

        if process.returncode != 0:
            # If hardware encoder failed, retry with libx264 software encoder fallback
            if self.encoder != "libx264":
                self.encoder = "libx264"
                return self.render(edl, output_file_path, ass_subtitle_path, progress_callback)
            raise RuntimeError(f"FFmpeg rendering failed with exit code {process.returncode}:\n{stderr}")

        if progress_callback:
            progress_callback(1.0, "Rendering complete.")

        return str(target_path)
