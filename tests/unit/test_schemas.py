"""Unit tests for Pydantic v2 schemas and models."""
import unittest
from video_engine.schemas.models import (
    WordTiming,
    TranscriptSegment,
    TranscriptResult,
    MediaInfo,
    CandidateClip,
    CaptionPreset,
    EditDecisionList,
    LayoutConfig,
)


class TestSchemas(unittest.TestCase):
    def test_word_timing_model(self):
        w = WordTiming(word="hello", start=1.2, end=1.8, score=0.98)
        self.assertEqual(w.word, "hello")
        self.assertEqual(w.start, 1.2)
        self.assertEqual(w.end, 1.8)

    def test_transcript_result_serialization(self):
        t = TranscriptResult(
            language="en",
            duration=10.5,
            segments=[
                TranscriptSegment(
                    id=1,
                    start=0.0,
                    end=5.0,
                    text="First sentence.",
                    words=[WordTiming(word="First", start=0.0, end=1.0, score=0.9)],
                )
            ],
            full_text="First sentence.",
        )
        data = t.model_dump()
        self.assertEqual(data["language"], "en")
        self.assertEqual(len(data["segments"]), 1)

    def test_edl_defaults(self):
        edl = EditDecisionList(
            project_id="p1",
            clip_id="c1",
            source_media_path="video.mp4",
            start_time=0.0,
            end_time=30.0,
        )
        self.assertEqual(edl.output_width, 1080)
        self.assertEqual(edl.output_height, 1920)
        self.assertTrue(edl.normalize_audio)
        self.assertEqual(edl.target_lufs, -14.0)


if __name__ == "__main__":
    unittest.main()
