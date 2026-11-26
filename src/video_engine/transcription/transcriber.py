"""Speech-to-text transcription engine using faster-whisper (CTranslate2)."""
from __future__ import annotations
import os
import platform
from pathlib import Path
from typing import Optional, Callable
from video_engine.schemas.models import TranscriptResult, TranscriptSegment, WordTiming
from video_engine.media.extractor import extract_audio_for_transcription


class Transcriber:
    def __init__(
        self,
        model_size: str = "base",
        device: Optional[str] = None,
        compute_type: Optional[str] = None,
    ):
        self.model_size = model_size
        self._model = None

        # Auto-detect optimal compute environment
        if device is None:
            if platform.system() == "Darwin" and platform.machine() == "arm64":
                # Apple Silicon CPU with ARM NEON acceleration
                self.device = "cpu"
                self.compute_type = compute_type or "int8"
            else:
                self.device = "cpu"
                self.compute_type = compute_type or "int8"
        else:
            self.device = device
            self.compute_type = compute_type or "default"

    def _get_model(self):
        if self._model is None:
            import glob
            from faster_whisper import WhisperModel
            
            # Check local huggingface cache first for offline instant loading
            model_path = self.model_size
            local_cache_pattern = os.path.expanduser(f"~/.cache/huggingface/hub/models--Systran--faster-whisper-{self.model_size}/snapshots/*")
            matched = glob.glob(local_cache_pattern)
            if matched and os.path.isdir(matched[0]):
                model_path = matched[0]

            self._model = WhisperModel(
                model_path,
                device=self.device,
                compute_type=self.compute_type,
            )
        return self._model

    def transcribe(
        self,
        audio_or_video_path: str,
        language: Optional[str] = None,
        task: str = "transcribe",  # "transcribe" (original language) or "translate" (translates to English)
        progress_callback: Optional[Callable[[float, str], None]] = None,
    ) -> TranscriptResult:
        """
        Transcribe audio/video file with word-level timestamps.
        """
        file_path = Path(audio_or_video_path).resolve()
        if not file_path.exists():
            raise FileNotFoundError(f"Input file not found: {audio_or_video_path}")

        # Check if input is video; if so, extract audio WAV first
        wav_file = file_path
        cleanup_wav = False
        if file_path.suffix.lower() in [".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v"]:
            if progress_callback:
                progress_callback(0.05, "Extracting audio track...")
            wav_file = Path(extract_audio_for_transcription(str(file_path)))
            cleanup_wav = True

        try:
            if progress_callback:
                progress_callback(0.15, f"Loading Whisper model ({self.model_size})...")

            model = self._get_model()

            if progress_callback:
                progress_callback(0.25, "Running speech recognition & alignment...")

            segments_generator, info = model.transcribe(
                str(wav_file),
                language=language,
                task=task,
                word_timestamps=True,
                vad_filter=True,
            )

            segments = []
            full_text_parts = []
            segment_id = 0

            for seg in segments_generator:
                segment_id += 1
                words = []
                if seg.words:
                    for w in seg.words:
                        words.append(WordTiming(
                            word=w.word.strip(),
                            start=round(w.start, 3),
                            end=round(w.end, 3),
                            score=round(w.probability, 3),
                        ))

                text = seg.text.strip()
                full_text_parts.append(text)
                segments.append(TranscriptSegment(
                    id=segment_id,
                    start=round(seg.start, 3),
                    end=round(seg.end, 3),
                    text=text,
                    words=words,
                    confidence=round(seg.avg_logprob, 3),
                ))

                if progress_callback and info.duration > 0:
                    prog = min(0.95, 0.25 + 0.70 * (seg.end / info.duration))
                    progress_callback(round(prog, 2), f"Transcribing {seg.end:.1f}s / {info.duration:.1f}s...")

            if progress_callback:
                progress_callback(1.0, "Transcription complete.")

            return TranscriptResult(
                language=info.language,
                duration=round(info.duration, 3),
                segments=segments,
                full_text=" ".join(full_text_parts),
            )

        finally:
            if cleanup_wav and wav_file.exists():
                try:
                    os.remove(wav_file)
                except OSError:
                    pass
