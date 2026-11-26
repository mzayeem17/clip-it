"""Clip-It Standalone CLI application."""
from __future__ import annotations
import argparse
import json
import os
import sys
from pathlib import Path

# Add src to path
src_dir = Path(__file__).resolve().parents[2]
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

from video_engine.media.probe import probe_media, find_binary
from video_engine.ingestion.downloader import download_media, is_valid_url
from video_engine.transcription.transcriber import Transcriber
from video_engine.intelligence.clip_selector import ClipSelector
from video_engine.captions.presets import PRESETS, get_preset
from video_engine.captions.ass_builder import ASSBuilder
from video_engine.rendering.renderer import VideoRenderer, detect_video_encoder
from video_engine.quality.validator import QualityValidator
from video_engine.projects.manager import ProjectManager
from video_engine.schemas.models import EditDecisionList, LayoutConfig, SocialMetadata


def resolve_source(source: str) -> str:
    """If source is an HTTP/HTTPS URL, download it first; otherwise return local path."""
    if is_valid_url(source):
        print(f"📥 Detected remote URL. Downloading via yt-dlp: {source}...")
        downloaded = download_media(source, output_dir="downloads")
        print(f"✅ Downloaded to: {downloaded}")
        return downloaded
    return source


def cmd_doctor(args):
    """Run diagnostic checks on system dependencies."""
    print("Clip-It Diagnostic Doctor:")
    print("=" * 40)
    
    ffmpeg_ok = False
    try:
        p = find_binary("ffmpeg")
        enc = detect_video_encoder(p)
        print(f"✅ FFmpeg:          Found ({p})")
        print(f"✅ Video Encoder:   {enc}")
        ffmpeg_ok = True
    except Exception as e:
        print(f"❌ FFmpeg:          Missing ({e})")

    try:
        p = find_binary("ffprobe")
        print(f"✅ FFprobe:         Found ({p})")
    except Exception as e:
        print(f"❌ FFprobe:         Missing ({e})")

    try:
        import faster_whisper
        print(f"✅ faster-whisper:  Installed (v{faster_whisper.__version__})")
    except Exception as e:
        print(f"❌ faster-whisper:  Failed ({e})")

    try:
        import cv2
        print(f"✅ OpenCV:          Installed (v{cv2.__version__})")
    except Exception as e:
        print(f"❌ OpenCV:          Failed ({e})")

    print("=" * 40)


def cmd_inspect(args):
    """Inspect media file."""
    src = resolve_source(args.source)
    info = probe_media(src)
    if args.json:
        print(info.model_dump_json(indent=2))
    else:
        print(f"Media File: {info.file_path}")
        print(f"Resolution: {info.width}x{info.height} ({info.aspect_ratio})")
        print(f"Duration:   {info.duration:.2f} seconds | FPS: {info.fps}")
        print(f"Video:      {info.video_codec} | Audio: {info.audio_codec or 'None'}")
        print(f"Bitrate:    {info.bitrate or 'N/A'} bps | Size: {info.size_bytes / (1024*1024):.2f} MB")


def cmd_transcribe(args):
    """Transcribe speech in media file."""
    src = resolve_source(args.source)
    transcriber = Transcriber(model_size=args.model_size)
    res = transcriber.transcribe(src, language=args.language)
    if args.json:
        print(res.model_dump_json(indent=2))
    else:
        print(f"Language: {res.language} | Duration: {res.duration:.2f}s | Segments: {len(res.segments)}")
        print("\nTranscript Excerpt:")
        print("-" * 40)
        print(res.full_text[:500] + ("..." if len(res.full_text) > 500 else ""))


def cmd_clips(args):
    """Identify candidate clips from media file."""
    src = resolve_source(args.source)
    transcriber = Transcriber()
    t = transcriber.transcribe(src)
    selector = ClipSelector(mode=args.mode)
    clips = selector.select_clips(
        transcript=t,
        max_clips=args.limit,
        min_duration=args.min_duration,
        max_duration=args.max_duration,
        topic_focus=args.topic,
    )
    if args.json:
        print(json.dumps([c.model_dump() for c in clips], indent=2))
    else:
        print(f"Found {len(clips)} candidate clip(s):\n")
        for c in clips:
            print(f"[{c.clip_id}] {c.title} (Score: {c.score}/100)")
            print(f"       Window:   {c.start:.1f}s - {c.end:.1f}s ({c.duration:.1f}s)")
            print(f"       Hook:     {c.hook_strength}/100 | Coherence: {c.coherence}/100")
            print(f"       Rationale:{c.rationale}")
            print(f"       Snippet:  \"{c.transcript_excerpt[:100]}...\"\n")


def cmd_render(args):
    """Render short-form video from parameters."""
    src = resolve_source(args.source)
    out_dir = Path(args.output).parent
    out_dir.mkdir(parents=True, exist_ok=True)

    preset = get_preset(args.style)
    layout = LayoutConfig(type=args.layout, target_width=1080, target_height=1920)

    # Subtitles
    ass_path = None
    if not args.no_captions:
        print(f"🎙️ Transcribing clip audio ({args.start:.1f}s to {args.end:.1f}s)...")
        clip_dur = args.end - args.start
        temp_wav = Path(args.output).with_suffix(".temp.wav")
        ffmpeg_bin = find_binary("ffmpeg")
        cmd_extract = [
            ffmpeg_bin, "-y",
            "-ss", f"{args.start:.3f}", "-t", f"{clip_dur:.3f}",
            "-i", str(src),
            "-vn", "-acodec", "pcm_s16le", "-ar", "16000", "-ac", "1",
            str(temp_wav)
        ]
        import subprocess
        subprocess.run(cmd_extract, check=True, capture_output=True)

        transcriber = Transcriber()
        task_type = getattr(args, "task", "transcribe")
        t = transcriber.transcribe(str(temp_wav), task=task_type)
        if temp_wav.exists():
            os.remove(temp_wav)

        builder = ASSBuilder(preset=preset)
        ass_path = str(Path(args.output).with_suffix(".ass"))
        builder.build_ass(t, clip_start=0.0, clip_end=clip_dur, output_ass_path=ass_path)
        print(f"✨ Kinetic ASS subtitles generated: {ass_path}")

    edl = EditDecisionList(
        project_id=args.project or "cli_proj",
        clip_id="clip_001",
        source_media_path=src,
        start_time=args.start,
        end_time=args.end,
        output_width=1080,
        output_height=1920,
        layout=layout,
        caption_preset=preset,
        normalize_audio=not args.no_audio_norm,
    )

    renderer = VideoRenderer()
    rendered = renderer.render(edl, args.output, ass_subtitle_path=ass_path)
    print(f"✅ Rendered output: {rendered}")

    validator = QualityValidator()
    report = validator.validate(rendered, expected_edl=edl)
    if report.passed:
        print(f"✅ Quality validation passed ({report.width}x{report.height}, {report.duration_actual:.2f}s)")
    else:
        print(f"⚠️ Validation warnings: {report.warnings}")


def cmd_serve(args):
    """Launch local visual web editor."""
    from video_engine.web.server import start_server
    print(f"Starting Clip-It Web Studio at http://{args.host}:{args.port}")
    start_server(host=args.host, port=args.port)


def main():
    parser = argparse.ArgumentParser(
        prog="clip-it",
        description="Clip-It: World-class open-source AI video repurposing toolkit",
    )
    subparsers = parser.add_subparsers(dest="subcommand", help="Available subcommands")

    # Doctor
    p_doc = subparsers.add_parser("doctor", help="Check dependencies and hardware encoders")
    p_doc.set_defaults(func=cmd_doctor)

    # Inspect
    p_insp = subparsers.add_parser("inspect", help="Inspect technical metadata of a media file")
    p_insp.add_argument("source", help="Path to video or audio file")
    p_insp.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    p_insp.set_defaults(func=cmd_inspect)

    # Transcribe
    p_tr = subparsers.add_parser("transcribe", help="Transcribe speech with word timestamps")
    p_tr.add_argument("source", help="Path to video or audio file")
    p_tr.add_argument("--model-size", default="base", help="Whisper model size (base, small, medium)")
    p_tr.add_argument("--language", default=None, help="Spoken language code (e.g. en, es, hi)")
    p_tr.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    p_tr.set_defaults(func=cmd_transcribe)

    # Clips
    p_cl = subparsers.add_parser("clips", help="Find high-retention candidate clips")
    p_cl.add_argument("source", help="Path to media file")
    p_cl.add_argument("--limit", type=int, default=5, help="Maximum clips to return")
    p_cl.add_argument("--min-duration", type=float, default=20.0, help="Min clip duration")
    p_cl.add_argument("--max-duration", type=float, default=65.0, help="Max clip duration")
    p_cl.add_argument("--topic", default=None, help="Topic filter")
    p_cl.add_argument("--mode", default="heuristic", choices=["heuristic", "host_agent", "local_llm"])
    p_cl.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    p_cl.set_defaults(func=cmd_clips)

    # Render
    p_rnd = subparsers.add_parser("render", help="Render 9:16 vertical short-form video")
    p_rnd.add_argument("--source", required=True, help="Source video file path")
    p_rnd.add_argument("--start", type=float, required=True, help="Start time in seconds")
    p_rnd.add_argument("--end", type=float, required=True, help="End time in seconds")
    p_rnd.add_argument("--output", required=True, help="Output MP4 file path")
    p_rnd.add_argument("--style", default="bold_creator", help="Caption preset name")
    p_rnd.add_argument("--layout", default="blurred_bg", choices=["blurred_bg", "single_speaker", "split_screen"])
    p_rnd.add_argument("--no-captions", action="store_true", help="Render clean uncaptioned video")
    p_rnd.add_argument("--no-audio-norm", action="store_true", help="Skip EBU R128 audio normalization")
    p_rnd.add_argument("--task", default="transcribe", choices=["transcribe", "translate"], help="Transcription mode ('transcribe' for original or 'translate' for English translation)")
    p_rnd.add_argument("--project", default=None, help="Project ID")
    p_rnd.set_defaults(func=cmd_render)

    # Serve
    p_srv = subparsers.add_parser("serve", help="Launch local visual web editor studio")
    p_srv.add_argument("--host", default="127.0.0.1", help="Host interface (default: 127.0.0.1)")
    p_srv.add_argument("--port", type=int, default=8765, help="Port (default: 8765)")
    p_srv.set_defaults(func=cmd_serve)

    args = parser.parse_args()
    if hasattr(args, "func"):
        args.func(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
