"""Pydantic v2 domain schemas for Clip-It."""
from __future__ import annotations
from typing import List, Optional, Dict, Any, Literal
from pydantic import BaseModel, Field


class WordTiming(BaseModel):
    word: str
    start: float
    end: float
    score: float = 1.0


class TranscriptSegment(BaseModel):
    id: int
    start: float
    end: float
    text: str
    words: List[WordTiming] = Field(default_factory=list)
    speaker: Optional[str] = None
    confidence: float = 1.0


class TranscriptResult(BaseModel):
    language: str = "en"
    duration: float = 0.0
    segments: List[TranscriptSegment] = Field(default_factory=list)
    full_text: str = ""


class MediaInfo(BaseModel):
    file_path: str
    duration: float
    width: int
    height: int
    fps: float
    video_codec: str
    audio_codec: Optional[str] = None
    audio_sample_rate: Optional[int] = None
    audio_channels: Optional[int] = None
    bitrate: Optional[int] = None
    size_bytes: int = 0
    aspect_ratio: str = "16:9"


class CandidateClip(BaseModel):
    clip_id: str
    start: float
    end: float
    duration: float
    title: str
    summary: str
    score: float = 0.0
    hook_strength: float = 0.0
    coherence: float = 0.0
    rationale: str = ""
    transcript_excerpt: str = ""
    suggested_tags: List[str] = Field(default_factory=list)


class CaptionPreset(BaseModel):
    name: str = "Bold Creator"
    font_name: str = "Arial"
    font_size: int = 42
    primary_color: str = "#FFFFFF"      # In ASS hex format or RGB
    highlight_color: str = "#FFD700"    # Active word highlight color (Gold)
    outline_color: str = "#000000"      # Stroke outline
    shadow_color: str = "#000000"       # Drop shadow
    outline_width: int = 4
    shadow_depth: int = 2
    bold: bool = True
    italic: bool = False
    uppercase: bool = True
    alignment: int = 2                 # 2 = Bottom center, 5 = Mid center, 8 = Top center
    vertical_margin: int = 140          # Pixels from bottom
    max_words_per_line: int = 4
    animation_type: Literal["karaoke", "pop", "highlight", "static"] = "highlight"


class BrandKit(BaseModel):
    brand_name: str = "Default"
    primary_color: str = "#6366F1"
    secondary_color: str = "#F59E0B"
    font_family: str = "Inter"
    logo_path: Optional[str] = None
    watermark_enabled: bool = False
    watermark_opacity: float = 0.8
    intro_bumper_path: Optional[str] = None
    outro_bumper_path: Optional[str] = None
    cta_text: Optional[str] = None


class CropWindow(BaseModel):
    x: int
    y: int
    width: int
    height: int


class FramingInterval(BaseModel):
    start_time: float
    end_time: float
    framing: Literal["speaker_zoom", "presentation_fit", "split_screen"] = "speaker_zoom"
    crop_window: Optional[CropWindow] = None
    confidence: float = 1.0
    detected_type: str = "speaker"  # "speaker" or "presentation"


class LayoutConfig(BaseModel):
    type: Literal["single_speaker", "split_screen", "stacked", "blurred_bg", "fit", "smart_dynamic"] = "smart_dynamic"
    target_width: int = 1080
    target_height: int = 1920
    crop_window: Optional[CropWindow] = None
    blur_strength: int = 25
    intervals: List[FramingInterval] = Field(default_factory=list)


class EditDecisionList(BaseModel):
    version: str = "1.0.0"
    project_id: str
    clip_id: str
    source_media_path: str
    start_time: float
    end_time: float
    output_width: int = 1080
    output_height: int = 1920
    layout: LayoutConfig = Field(default_factory=LayoutConfig)
    caption_preset: CaptionPreset = Field(default_factory=CaptionPreset)
    brand_kit: Optional[BrandKit] = None
    normalize_audio: bool = True
    target_lufs: float = -14.0
    background_music_path: Optional[str] = None
    music_volume: float = 0.15
    audio_ducking: bool = True
    title: str = "Untitled Short"
    export_filename: str = "short.mp4"


class SocialMetadata(BaseModel):
    title: str
    hooks: List[str] = Field(default_factory=list)
    description: str = ""
    hashtags: List[str] = Field(default_factory=list)
    call_to_action: str = ""
    platform_notes: Dict[str, str] = Field(default_factory=dict)


class ValidationReport(BaseModel):
    passed: bool = True
    video_valid: bool = True
    audio_valid: bool = True
    duration_actual: float = 0.0
    duration_expected: float = 0.0
    duration_difference: float = 0.0
    width: int = 0
    height: int = 0
    codec: str = ""
    has_audio: bool = True
    black_frames_detected: int = 0
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
