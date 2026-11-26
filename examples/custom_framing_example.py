"""Render custom 9:16 full-screen mobile short with Romanized Hinglish kinetic subtitles."""
from __future__ import annotations
import os
import sys
from pathlib import Path

src_dir = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(src_dir))

from video_engine.schemas.models import (
    TranscriptResult,
    TranscriptSegment,
    WordTiming,
    EditDecisionList,
    LayoutConfig,
    CropWindow,
    SocialMetadata,
)
from video_engine.captions.presets import get_preset
from video_engine.captions.ass_builder import ASSBuilder
from video_engine.rendering.renderer import VideoRenderer
from video_engine.quality.validator import QualityValidator
from video_engine.projects.manager import ProjectManager


def create_custom_short(source_video: str, start_time: float = 0.0, end_time: float = 30.0):
    """Example of creating a 9:16 vertical short with kinetic captions and mobile full-screen zoom."""
    base_dir = Path(__file__).resolve().parents[1]
    if not os.path.exists(source_video):
        print(f"Source video not found: {source_video}. Provide path: python custom_framing_example.py <video.mp4>")
        return

    clip_duration = end_time - start_time
    out_dir = base_dir / "exports"
    out_dir.mkdir(parents=True, exist_ok=True)

    # Romanized Hinglish transcript segments with timing relative to 0.0
    raw_segments = [
        (0.0, 4.8, "Supreme Court ko ek technical committee baithani padi"),
        (4.8, 9.2, "Modi sarkar ne cooperation dene se mana kar diya"),
        (9.2, 13.0, "Court ne phatkaar to lagayi lekin maamla aage nahi badh paaya"),
        (13.0, 18.5, "Sach kabhi saamne nahi aaya ki sarkar kin kin ke upar"),
        (18.5, 23.0, "yeh phone tapping aur snooping kar rahi thi"),
        (23.0, 27.0, "To hamara saara data chahe phone par ho ya laptop par"),
        (27.0, 31.5, "Sab sarkar ke nishaane par hai yeh baat ab chhupi nahi hai!"),
    ]

    segments = []
    for idx, (s_start, s_end, text) in enumerate(raw_segments):
        words_list = text.split()
        dur_per_word = (s_end - s_start) / len(words_list)
        words = []
        for w_idx, w in enumerate(words_list):
            w_st = s_start + (w_idx * dur_per_word)
            w_en = w_st + dur_per_word
            words.append(WordTiming(word=w, start=w_st, end=w_en, score=1.0))
        segments.append(TranscriptSegment(
            id=idx + 1,
            start=s_start,
            end=s_end,
            text=text,
            words=words,
        ))

    transcript = TranscriptResult(
        language="hi-Latn",
        duration=clip_duration,
        segments=segments,
        full_text=" ".join(s[2] for s in raw_segments),
    )

    # 1. Generate kinetic ASS subtitles
    preset = get_preset("bold_creator")
    ass_path = str(base_dir / "exports" / "pegasus_fullscreen_hinglish.ass")
    builder = ASSBuilder(preset=preset)
    builder.build_ass(transcript, clip_start=0.0, clip_end=clip_duration, output_ass_path=ass_path)
    print(f"✅ Generated ASS captions: {ass_path}")

    # 2. Configure 100% Full-Screen 9:16 Mobile Layout
    # Crop 608x1080 centered at x=656, y=0 and scale to 1080x1920
    layout = LayoutConfig(
        type="single_speaker",
        target_width=1080,
        target_height=1920,
        crop_window=CropWindow(x=656, y=0, width=608, height=1080),
    )

    edl = EditDecisionList(
        project_id="pegasus_mobile",
        clip_id="clip_fullscreen_hinglish",
        source_media_path=source_video,
        start_time=start_time,
        end_time=end_time,
        output_width=1080,
        output_height=1920,
        layout=layout,
        caption_preset=preset,
        normalize_audio=True,
        title="Aapka Data Kitna Safe Hai?",
    )

    # 3. Render MP4
    renderer = VideoRenderer()
    output_mp4 = str(base_dir / "exports" / "pegasus_fullscreen_hinglish.mp4")
    print("🎬 Rendering full-screen 9:16 mobile short with hardware acceleration...")
    renderer.render(edl, output_mp4, ass_subtitle_path=ass_path)
    print(f"✅ Rendered output: {output_mp4}")

    # 4. Quality Validation
    validator = QualityValidator()
    report = validator.validate(output_mp4, expected_edl=edl)
    print(f"✅ Validation: Passed={report.passed}, {report.width}x{report.height}, {report.duration_actual:.2f}s")

    # 5. Package Delivery
    pm = ProjectManager()
    pm.create_project(project_id="pegasus_mobile", client_name="default")
    social = SocialMetadata(
        title="Aapka Data Kitna Safe Hai? Surveillance Reality",
        hooks=[
            "Kya aapka phone secretly aapki baatein sun raha hai?",
            "Digital privacy ka sabse bada sach jo koi nahi batata",
            "Aapka saara personal data ab nishaane par hai!",
        ],
        description="Supreme Court ki technical committee aur surveillance snooping ki poori kahani. Kya aapka data safe hai?",
        hashtags=["#digitalprivacy", "#surveillance", "#techshorts", "#viralshorts", "#dataprotection", "#trending"],
        call_to_action="Follow for more daily tech awareness and privacy updates!",
    )

    zip_pkg = pm.generate_delivery_package(
        project_id="pegasus_mobile",
        clip_id="clip_fullscreen_hinglish",
        captioned_video_path=output_mp4,
        social_metadata=social,
        validation_report=report,
        client_name="default",
    )
    print(f"📦 Client Delivery Package ZIP: {zip_pkg}")
    return output_mp4, zip_pkg


if __name__ == "__main__":
    src_file = sys.argv[1] if len(sys.argv) > 1 else "./sample.mp4"
    st = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
    et = float(sys.argv[3]) if len(sys.argv) > 3 else 30.0
    create_custom_short(src_file, st, et)
