"""Post-render quality and technical validation engine."""
from __future__ import annotations
import subprocess
from pathlib import Path
from typing import Optional
from video_engine.media.probe import probe_media, find_binary
from video_engine.schemas.models import ValidationReport, EditDecisionList


class QualityValidator:
    def __init__(self, ffmpeg_path: Optional[str] = None):
        self.ffmpeg_path = ffmpeg_path or find_binary("ffmpeg")

    def validate(
        self,
        rendered_video_path: str,
        expected_edl: Optional[EditDecisionList] = None,
        duration_tolerance: float = 0.5,
    ) -> ValidationReport:
        """
        Validate rendered short-form video container, streams, and quality.
        """
        path = Path(rendered_video_path).resolve()
        errors = []
        warnings = []

        if not path.exists() or path.stat().st_size == 0:
            return ValidationReport(
                passed=False,
                video_valid=False,
                audio_valid=False,
                errors=["Output file does not exist or has 0 bytes size."],
            )

        try:
            info = probe_media(str(path))
        except Exception as e:
            return ValidationReport(
                passed=False,
                video_valid=False,
                audio_valid=False,
                errors=[f"Failed to probe media: {str(e)}"],
            )

        video_valid = info.width > 0 and info.height > 0
        has_audio = info.audio_codec is not None
        audio_valid = has_audio

        if not video_valid:
            errors.append("Video stream missing or has invalid dimensions.")
        if not audio_valid:
            warnings.append("Audio stream not detected in rendered video.")

        # Check resolution matches 9:16 target (e.g. 1080x1920)
        if expected_edl:
            if info.width != expected_edl.output_width or info.height != expected_edl.output_height:
                warnings.append(
                    f"Dimensions ({info.width}x{info.height}) differ from expected "
                    f"({expected_edl.output_width}x{expected_edl.output_height})."
                )

            expected_duration = expected_edl.end_time - expected_edl.start_time
            duration_diff = abs(info.duration - expected_duration)
            if duration_diff > duration_tolerance:
                warnings.append(
                    f"Duration discrepancy: expected {expected_duration:.2f}s, got {info.duration:.2f}s "
                    f"(delta {duration_diff:.2f}s exceeds tolerance {duration_tolerance}s)."
                )
        else:
            expected_duration = info.duration
            duration_diff = 0.0

        # Run black frame detection test
        black_frames = self._detect_black_frames(str(path))
        if black_frames > 15:
            warnings.append(f"Detected {black_frames} black frames in output video.")

        passed = len(errors) == 0

        return ValidationReport(
            passed=passed,
            video_valid=video_valid,
            audio_valid=audio_valid,
            duration_actual=round(info.duration, 3),
            duration_expected=round(expected_duration, 3),
            duration_difference=round(duration_diff, 3),
            width=info.width,
            height=info.height,
            codec=info.video_codec,
            has_audio=has_audio,
            black_frames_detected=black_frames,
            errors=errors,
            warnings=warnings,
        )

    def _detect_black_frames(self, video_path: str) -> int:
        """Count black frames using FFmpeg blackdetect filter."""
        cmd = [
            self.ffmpeg_path,
            "-i", video_path,
            "-vf", "blackdetect=d=0.1:pix_th=0.10",
            "-f", "null",
            "-"
        ]
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            # Count black_start occurrences
            return res.stderr.count("black_start:")
        except Exception:
            return 0
