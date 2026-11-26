"""Advanced SubStation Alpha (ASS) subtitle generator with word-level kinetic animations."""
from __future__ import annotations
import math
from pathlib import Path
from typing import List, Optional
from video_engine.schemas.models import TranscriptResult, CaptionPreset, WordTiming


def hex_to_ass_color(hex_str: str, alpha: int = 0) -> str:
    """
    Convert '#RRGGBB' to ASS color format '&HAABBGGRR'.
    Note that ASS uses BGR order.
    """
    cleaned = hex_str.strip().lstrip("#")
    if len(cleaned) == 6:
        r, g, b = cleaned[0:2], cleaned[2:4], cleaned[4:6]
    elif len(cleaned) == 3:
        r, g, b = cleaned[0]*2, cleaned[1]*2, cleaned[2]*2
    else:
        r, g, b = "FF", "FF", "FF"
    a_hex = f"{alpha:02X}"
    return f"&H{a_hex}{b}{g}{r}&"


def format_ass_timestamp(seconds: float) -> str:
    """Format seconds into ASS timestamp 'H:MM:SS.cc' (centiseconds)."""
    if seconds < 0:
        seconds = 0.0
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    centis = int(round((seconds - math.floor(seconds)) * 100))
    if centis >= 100:
        centis = 99
    return f"{hours}:{minutes:02d}:{secs:02d}.{centis:02d}"


class ASSBuilder:
    def __init__(self, preset: CaptionPreset, canvas_width: int = 1080, canvas_height: int = 1920):
        self.preset = preset
        self.canvas_width = canvas_width
        self.canvas_height = canvas_height

    def build_ass(
        self,
        transcript: TranscriptResult,
        clip_start: float,
        clip_end: float,
        output_ass_path: str,
    ) -> str:
        """
        Generate ASS file for the specific clip interval with offset timing relative to clip start.
        """
        target = Path(output_ass_path).resolve()
        target.parent.mkdir(parents=True, exist_ok=True)

        primary_color_ass = hex_to_ass_color(self.preset.primary_color)
        highlight_color_ass = hex_to_ass_color(self.preset.highlight_color)
        outline_color_ass = hex_to_ass_color(self.preset.outline_color)
        shadow_color_ass = hex_to_ass_color(self.preset.shadow_color, alpha=100)

        bold_val = -1 if self.preset.bold else 0
        italic_val = -1 if self.preset.italic else 0

        # Construct ASS Header
        lines = [
            "[Script Info]",
            "Title: KlipForge Kinetic Captions",
            "ScriptType: v4.00+",
            f"PlayResX: {self.canvas_width}",
            f"PlayResY: {self.canvas_height}",
            "WrapStyle: 0",
            "ScaledBorderAndShadow: yes",
            "",
            "[V4+ Styles]",
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
            "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
            "Alignment, MarginL, MarginR, MarginV, Encoding",
            f"Style: Default,{self.preset.font_name},{self.preset.font_size},{primary_color_ass},{highlight_color_ass},"
            f"{outline_color_ass},{shadow_color_ass},{bold_val},{italic_val},0,0,100,100,0,0,1,{self.preset.outline_width},"
            f"{self.preset.shadow_depth},{self.preset.alignment},40,40,{self.preset.vertical_margin},1",
            "",
            "[Events]",
            "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
        ]

        # Extract words that fall inside [clip_start, clip_end]
        clip_words: List[WordTiming] = []
        for seg in transcript.segments:
            if seg.end < clip_start or seg.start > clip_end:
                continue
            if seg.words:
                for w in seg.words:
                    if w.end >= clip_start and w.start <= clip_end:
                        # Normalize start and end
                        clamped_start = max(clip_start, w.start)
                        clamped_end = min(clip_end, w.end)
                        if clamped_end > clamped_start:
                            clip_words.append(WordTiming(
                                word=w.word,
                                start=clamped_start,
                                end=clamped_end,
                                score=w.score,
                            ))
            else:
                # If segment has no word timestamps, create estimate from segment text
                words_list = seg.text.strip().split()
                if words_list:
                    seg_dur = seg.end - seg.start
                    dur_per_word = seg_dur / len(words_list)
                    for idx, txt in enumerate(words_list):
                        w_start = seg.start + (idx * dur_per_word)
                        w_end = w_start + dur_per_word
                        if w_end >= clip_start and w_start <= clip_end:
                            clip_words.append(WordTiming(
                                word=txt,
                                start=max(clip_start, w_start),
                                end=min(clip_end, w_end),
                                score=1.0,
                            ))

        # Group words into chunks of max_words_per_line
        chunk_size = max(1, self.preset.max_words_per_line)
        for i in range(0, len(clip_words), chunk_size):
            chunk = clip_words[i : i + chunk_size]
            if not chunk:
                continue

            # In clip timeline, timestamps start at 0.0
            # For each word in the chunk, generate a dialogue line where that word is highlighted
            for active_idx, active_word in enumerate(chunk):
                # Start and end time relative to clip start
                rel_start = active_word.start - clip_start
                rel_end = active_word.end - clip_start

                if rel_end <= rel_start:
                    continue

                formatted_words = []
                for word_idx, w in enumerate(chunk):
                    w_text = w.word.upper() if self.preset.uppercase else w.word
                    if word_idx == active_idx and self.preset.animation_type in ["highlight", "pop", "karaoke"]:
                        # Highlight active word with highlight color tag
                        formatted_words.append(f"{{\\c{highlight_color_ass}}}{w_text}{{\\c{primary_color_ass}}}")
                    else:
                        formatted_words.append(w_text)

                line_text = " ".join(formatted_words)
                start_ts = format_ass_timestamp(rel_start)
                end_ts = format_ass_timestamp(rel_end)

                lines.append(f"Dialogue: 0,{start_ts},{end_ts},Default,,0,0,0,,{line_text}")

        with open(target, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")

        return str(target)
