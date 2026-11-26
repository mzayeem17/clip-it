"""Unit tests for heuristic viral clip ranking."""
import unittest
from video_engine.schemas.models import TranscriptResult, TranscriptSegment
from video_engine.intelligence.heuristic import HeuristicClipAnalyzer


class TestHeuristic(unittest.TestCase):
    def test_hook_scoring(self):
        analyzer = HeuristicClipAnalyzer(min_duration=5.0, max_duration=20.0, target_duration=10.0)
        
        t = TranscriptResult(
            language="en",
            duration=30.0,
            segments=[
                TranscriptSegment(id=1, start=0.0, end=3.0, text="Here is the number one secret to building wealth."),
                TranscriptSegment(id=2, start=3.0, end=7.0, text="Most people never learn this until it is too late."),
                TranscriptSegment(id=3, start=7.0, end=12.0, text="You have to invest in yourself every single day."),
                TranscriptSegment(id=4, start=12.0, end=15.0, text="And that makes all the difference in the world."),
            ]
        )

        clips = analyzer.analyze(t, max_clips=2)
        self.assertGreater(len(clips), 0)
        top_clip = clips[0]
        self.assertGreater(top_clip.score, 65.0)
        self.assertIn("secret", top_clip.transcript_excerpt.lower())


if __name__ == "__main__":
    unittest.main()
