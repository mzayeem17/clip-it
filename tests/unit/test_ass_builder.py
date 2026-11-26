"""Unit tests for ASS caption builder and preset styling."""
import unittest
import os
from video_engine.schemas.models import (
    TranscriptResult,
    TranscriptSegment,
    WordTiming,
)
from video_engine.captions.presets import get_preset
from video_engine.captions.ass_builder import ASSBuilder, hex_to_ass_color, format_ass_timestamp


class TestASSBuilder(unittest.TestCase):
    def test_hex_to_ass_color(self):
        # White #FFFFFF -> &H00FFFFFF&
        self.assertEqual(hex_to_ass_color("#FFFFFF"), "&H00FFFFFF&")
        # Gold #FFD700 -> &H0000D7FF& (BGR order)
        self.assertEqual(hex_to_ass_color("#FFD700"), "&H0000D7FF&")

    def test_timestamp_formatting(self):
        self.assertEqual(format_ass_timestamp(0.0), "0:00:00.00")
        self.assertEqual(format_ass_timestamp(65.432), "0:01:05.43")
        self.assertEqual(format_ass_timestamp(3661.05), "1:01:01.05")

    def test_ass_generation(self):
        preset = get_preset("bold_creator")
        builder = ASSBuilder(preset=preset)
        
        t = TranscriptResult(
            language="en",
            duration=10.0,
            segments=[
                TranscriptSegment(
                    id=1,
                    start=1.0,
                    end=4.0,
                    text="This is a test transcript.",
                    words=[
                        WordTiming(word="This", start=1.0, end=1.5, score=1.0),
                        WordTiming(word="is", start=1.5, end=2.0, score=1.0),
                        WordTiming(word="a", start=2.0, end=2.5, score=1.0),
                        WordTiming(word="test", start=2.5, end=3.5, score=1.0),
                    ]
                )
            ]
        )

        out_ass = "/tmp/test_captions.ass"
        builder.build_ass(t, clip_start=0.0, clip_end=5.0, output_ass_path=out_ass)
        
        self.assertTrue(os.path.exists(out_ass))
        with open(out_ass, "r", encoding="utf-8") as f:
            content = f.read()
        self.assertIn("[Script Info]", content)
        self.assertIn("PlayResX: 1080", content)
        self.assertIn("Dialogue:", content)


if __name__ == "__main__":
    unittest.main()
