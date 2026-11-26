"""Performance benchmarks for media probing, transcription, and FFmpeg rendering."""
import time
import os
import sys
from pathlib import Path

# Add src to path
src_dir = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(src_dir))

from video_engine.media.probe import probe_media
from video_engine.transcription.transcriber import Transcriber
from video_engine.rendering.renderer import VideoRenderer
from video_engine.schemas.models import EditDecisionList, LayoutConfig


def run_benchmarks(sample_video: str):
    print("=" * 60)
    print("KLIPFORGE REPRODUCIBLE PERFORMANCE BENCHMARKS")
    print("=" * 60)

    # 1. Probe Benchmark
    t0 = time.perf_counter()
    info = probe_media(sample_video)
    probe_elapsed = (time.perf_counter() - t0) * 1000
    print(f"1. Media Probe Time:        {probe_elapsed:.2f} ms")

    # 2. Transcription Benchmark
    t0 = time.perf_counter()
    transcriber = Transcriber(model_size="base")
    t_res = transcriber.transcribe(sample_video)
    transcribe_elapsed = time.perf_counter() - t0
    realtime_factor = t_res.duration / transcribe_elapsed if transcribe_elapsed > 0 else 0
    print(f"2. Speech Transcription:    {transcribe_elapsed:.2f} s for {t_res.duration:.2f}s audio ({realtime_factor:.1f}x Realtime)")

    # 3. Render Benchmark
    edl = EditDecisionList(
        project_id="benchmark",
        clip_id="bench_01",
        source_media_path=sample_video,
        start_time=0.0,
        end_time=min(10.0, info.duration),
        output_width=1080,
        output_height=1920,
        layout=LayoutConfig(type="blurred_bg"),
    )
    renderer = VideoRenderer()
    out_file = "/tmp/bench_render.mp4"
    t0 = time.perf_counter()
    renderer.render(edl, out_file)
    render_elapsed = time.perf_counter() - t0
    render_fps = (edl.end_time - edl.start_time) * 30.0 / render_elapsed if render_elapsed > 0 else 0
    print(f"3. 1080x1920 9:16 Render:   {render_elapsed:.2f} s for {edl.end_time - edl.start_time:.1f}s clip (~{render_fps:.1f} FPS)")
    print(f"   Video Encoder Used:      {renderer.encoder}")

    print("=" * 60)
    print("BENCHMARKS COMPLETE.")
    print("=" * 60)


if __name__ == "__main__":
    test_file = sys.argv[1] if len(sys.argv) > 1 else "./sample.mp4"
    if os.path.exists(test_file):
        run_benchmarks(test_file)
    else:
        print(f"Benchmark file not found: {test_file}. Provide path to a video file: python run_benchmarks.py <file.mp4>")
