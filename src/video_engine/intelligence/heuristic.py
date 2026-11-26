"""Deterministic heuristic scoring engine for identifying viral short-form candidate clips."""
from __future__ import annotations
import re
from typing import List, Dict, Any, Optional
from video_engine.schemas.models import TranscriptResult, TranscriptSegment, CandidateClip

# High-retention opening hooks & curiosity triggers
HOOK_SIGNALS = [
    r"\bhow to\b",
    r"\bthe secret\b",
    r"\bthe truth is\b",
    r"\bwhy you should\b",
    r"\bnever do this\b",
    r"\bstop doing\b",
    r"\bthe biggest mistake\b",
    r"\bnumber one\b",
    r"\bhere is why\b",
    r"\bimagine if\b",
    r"\bwhat if\b",
    r"\bmost people don't know\b",
    r"\bif you want to\b",
    r"\bthe problem with\b",
    r"\bthis changed everything\b",
    r"\byou won't believe\b",
    r"\bthe real reason\b",
    r"\bkey takeaway\b",
]

# Topic & insight marker signals
INSIGHT_SIGNALS = [
    r"\bfor example\b",
    r"\bbecause\b",
    r"\bthe reason why\b",
    r"\bfirst step\b",
    r"\bsecond step\b",
    r"\binstead of\b",
    r"\bstrategy\b",
    r"\bframework\b",
    r"\btactics\b",
    r"\bresult\b",
    r"\blesson\b",
    r"\blearned\b",
]


class HeuristicClipAnalyzer:
    def __init__(
        self,
        min_duration: float = 20.0,
        max_duration: float = 65.0,
        target_duration: float = 45.0,
    ):
        self.min_duration = min_duration
        self.max_duration = max_duration
        self.target_duration = target_duration

    def analyze(
        self,
        transcript: TranscriptResult,
        max_clips: int = 5,
        topic_focus: Optional[str] = None,
    ) -> List[CandidateClip]:
        """
        Analyze transcript segments deterministically and return ranked candidate clips.
        """
        segments = transcript.segments
        if not segments:
            return []

        # Find candidate windows
        candidates: List[Dict[str, Any]] = []
        n = len(segments)

        for i in range(n):
            start_seg = segments[i]
            start_time = start_seg.start
            accumulated_text = []

            for j in range(i, n):
                end_seg = segments[j]
                duration = end_seg.end - start_time
                accumulated_text.append(end_seg.text)

                if duration < self.min_duration:
                    continue
                if duration > self.max_duration:
                    break

                text_block = " ".join(accumulated_text)
                
                # Check sentence termination at end
                ends_cleanly = bool(re.search(r"[.!?]$", text_block.strip()))
                if not ends_cleanly and duration < (self.max_duration - 5.0):
                    # Prefer stopping at natural sentence boundary
                    continue

                # Score the candidate window
                hook_score = self._compute_hook_score(start_seg.text)
                insight_score = self._compute_insight_score(text_block)
                duration_score = 1.0 - abs(duration - self.target_duration) / self.max_duration
                pacing_score = self._compute_pacing_score(text_block, duration)

                topic_bonus = 0.0
                if topic_focus and topic_focus.lower() in text_block.lower():
                    topic_bonus = 0.35

                total_score = (
                    (hook_score * 0.35) +
                    (insight_score * 0.25) +
                    (duration_score * 0.20) +
                    (pacing_score * 0.20) +
                    topic_bonus
                ) * 100.0

                total_score = min(100.0, max(10.0, total_score))

                candidates.append({
                    "start": start_time,
                    "end": end_seg.end,
                    "duration": round(duration, 2),
                    "score": round(total_score, 1),
                    "hook_strength": round(hook_score * 100, 1),
                    "coherence": round(pacing_score * 100, 1),
                    "text": text_block,
                    "start_text": start_seg.text,
                    "end_text": end_seg.text,
                })

        # Deduplicate overlapping candidates using Non-Maximum Suppression (NMS)
        candidates.sort(key=lambda x: x["score"], reverse=True)
        selected: List[CandidateClip] = []
        clip_counter = 1

        for cand in candidates:
            # Check overlap with already selected
            overlap = False
            for sel in selected:
                # Compute intersection
                inter_start = max(cand["start"], sel.start)
                inter_end = min(cand["end"], sel.end)
                if inter_end > inter_start:
                    inter_dur = inter_end - inter_start
                    if inter_dur > (0.35 * min(cand["duration"], sel.duration)):
                        overlap = True
                        break

            if not overlap:
                title = self._generate_title(cand["text"])
                summary = cand["text"][:160] + "..." if len(cand["text"]) > 160 else cand["text"]
                rationale = (
                    f"Strong opening hook ({cand['hook_strength']}/100) with "
                    f"{cand['duration']}s optimal duration and clean narrative closure."
                )
                tags = self._generate_tags(cand["text"])

                selected.append(CandidateClip(
                    clip_id=f"clip_{clip_counter:03d}",
                    start=cand["start"],
                    end=cand["end"],
                    duration=cand["duration"],
                    title=title,
                    summary=summary,
                    score=cand["score"],
                    hook_strength=cand["hook_strength"],
                    coherence=cand["coherence"],
                    rationale=rationale,
                    transcript_excerpt=cand["text"],
                    suggested_tags=tags,
                ))
                clip_counter += 1
                if len(selected) >= max_clips:
                    break

        return selected

    def _compute_hook_score(self, first_sentence: str) -> float:
        score = 0.2
        text_lower = first_sentence.lower()
        for pattern in HOOK_SIGNALS:
            if re.search(pattern, text_lower):
                score += 0.45
                break
        if "?" in first_sentence:
            score += 0.25
        if re.search(r"\b\d+\b", text_lower):
            score += 0.15
        return min(1.0, score)

    def _compute_insight_score(self, text: str) -> float:
        score = 0.3
        text_lower = text.lower()
        matches = sum(1 for pattern in INSIGHT_SIGNALS if re.search(pattern, text_lower))
        score += min(0.6, matches * 0.15)
        return min(1.0, score)

    def _compute_pacing_score(self, text: str, duration: float) -> float:
        word_count = len(text.split())
        if duration <= 0:
            return 0.5
        wpm = (word_count / duration) * 60.0
        # Optimal speaking rate for short-form is ~130 to 180 words per minute
        if 130 <= wpm <= 180:
            return 1.0
        elif 100 <= wpm < 130 or 180 < wpm <= 210:
            return 0.8
        else:
            return 0.5

    def _generate_title(self, text: str) -> str:
        # Extract first key sentence or clause
        words = text.split()
        if len(words) <= 7:
            return text.strip()
        first_part = " ".join(words[:7])
        # Clean punctuation
        first_part = re.sub(r"[,;:.!?]+$", "", first_part)
        return f"{first_part.title()}..."

    def _generate_tags(self, text: str) -> List[str]:
        words = [w.lower() for w in re.findall(r"\b[A-Za-z]{4,}\b", text)]
        common_stops = {"this", "that", "with", "have", "from", "they", "will", "would", "about", "there", "their", "what"}
        meaningful = [w for w in words if w not in common_stops]
        freq = {}
        for w in meaningful:
            freq[w] = freq.get(w, 0) + 1
        sorted_words = sorted(freq.items(), key=lambda x: x[1], reverse=True)
        return [f"#{item[0]}" for item in sorted_words[:5]]
