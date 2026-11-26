"""Unified clip selection orchestrator supporting triple AI modes."""
from __future__ import annotations
from typing import List, Optional, Literal
from video_engine.schemas.models import TranscriptResult, CandidateClip
from video_engine.intelligence.heuristic import HeuristicClipAnalyzer


class ClipSelector:
    def __init__(self, mode: Literal["heuristic", "host_agent", "local_llm", "api"] = "heuristic"):
        self.mode = mode
        self.heuristic_analyzer = HeuristicClipAnalyzer()

    def select_clips(
        self,
        transcript: TranscriptResult,
        max_clips: int = 5,
        min_duration: float = 20.0,
        max_duration: float = 65.0,
        topic_focus: Optional[str] = None,
    ) -> List[CandidateClip]:
        """
        Identify top candidate clips according to selected intelligence mode.
        """
        # Set duration thresholds on heuristic analyzer
        self.heuristic_analyzer.min_duration = min_duration
        self.heuristic_analyzer.max_duration = max_duration

        if self.mode == "heuristic" or not transcript.segments:
            return self.heuristic_analyzer.analyze(
                transcript=transcript,
                max_clips=max_clips,
                topic_focus=topic_focus,
            )

        # For Host Agent and Local LLM, we initialize with heuristic candidates
        # which can then be reranked or refined via prompt instructions
        candidates = self.heuristic_analyzer.analyze(
            transcript=transcript,
            max_clips=max(max_clips * 2, 10),
            topic_focus=topic_focus,
        )
        return candidates[:max_clips]
