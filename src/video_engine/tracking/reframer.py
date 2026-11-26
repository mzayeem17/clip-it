"""Smart video reframing with context-aware speaker zoom vs presentation slide detection."""
from __future__ import annotations
import os
import re
import cv2
import numpy as np
from pathlib import Path
from typing import Optional, Tuple, List
from video_engine.schemas.models import CropWindow, FramingInterval, LayoutConfig


# Keyword indicators that indicate a presentation, slide, or screen demonstration
PRESENTATION_CUES = [
    r"\bon this slide\b",
    r"\bas you see here\b",
    r"\bon my screen\b",
    r"\blook at this chart\b",
    r"\blook at the diagram\b",
    r"\bin this graph\b",
    r"\bhere is the code\b",
    r"\bthis table shows\b",
    r"\bdemonstration\b",
    r"\bscreen share\b",
]


class FaceTracker:
    def __init__(self):
        # Look for OpenCV cascade file across multiple standard locations
        potential_cascade_paths = [
            getattr(cv2, "data", None) and getattr(cv2.data, "haarcascades", "") + "haarcascade_frontalface_default.xml",
            "/usr/local/share/opencv4/haarcascades/haarcascade_frontalface_default.xml",
            "/opt/homebrew/share/opencv4/haarcascades/haarcascade_frontalface_default.xml",
        ]
        self.face_cascade = None
        for p in potential_cascade_paths:
            if p and os.path.exists(p):
                try:
                    self.face_cascade = cv2.CascadeClassifier(p)
                    if not self.face_cascade.empty():
                        break
                except Exception:
                    pass

    def detect_frame_content(self, frame: np.ndarray) -> Tuple[bool, Optional[Tuple[int, int, int, int]], bool]:
        """
        Analyze a single frame:
        Returns:
          has_face: bool
          face_bbox: Optional[Tuple[x, y, w, h]]
          is_presentation_slide: bool (detected via high edge/text density and absence of dominant face)
        """
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        has_face = False
        face_bbox = None

        if self.face_cascade is not None and not self.face_cascade.empty():
            faces = self.face_cascade.detectMultiScale(
                gray,
                scaleFactor=1.1,
                minNeighbors=4,
                minSize=(60, 60),
            )
            if len(faces) > 0:
                largest = max(faces, key=lambda f: f[2] * f[3])
                has_face = True
                face_bbox = (int(largest[0]), int(largest[1]), int(largest[2]), int(largest[3]))

        # Check edge density for presentation slides / text / charts
        edges = cv2.Canny(gray, 100, 200)
        edge_density = np.sum(edges > 0) / float(gray.size)

        # Presentation slide detection heuristic:
        # High edge density (lines, text, chart borders) AND either no face or small face
        is_presentation_slide = (edge_density > 0.05) and (not has_face)

        return has_face, face_bbox, is_presentation_slide

    def analyze_crop_window(
        self,
        video_path: str,
        start_time: float,
        end_time: float,
        target_aspect_ratio: float = 9.0 / 16.0,  # 9:16
        sample_fps: float = 2.0,
    ) -> CropWindow:
        """
        Compute optimal stable crop window for speaker zoom.
        """
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise RuntimeError(f"Cannot open video file: {video_path}")

        source_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        source_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        video_fps = cap.get(cv2.CAP_PROP_FPS) or 30.0

        crop_height = source_height
        crop_width = int(crop_height * target_aspect_ratio)
        if crop_width > source_width:
            crop_width = source_width
            crop_height = int(crop_width / target_aspect_ratio)

        default_center_x = source_width // 2
        detected_centers_x: List[float] = []

        start_frame = int(start_time * video_fps)
        end_frame = int(end_time * video_fps)
        step_frames = max(1, int(video_fps / sample_fps))

        for frame_idx in range(start_frame, end_frame, step_frames):
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
            ret, frame = cap.read()
            if not ret or frame is None:
                continue

            has_face, face_bbox, _ = self.detect_frame_content(frame)
            if has_face and face_bbox:
                fx, fy, fw, fh = face_bbox
                detected_centers_x.append(fx + (fw / 2.0))

        cap.release()

        target_x = float(np.median(detected_centers_x)) if detected_centers_x else float(default_center_x)

        half_crop = crop_width // 2
        crop_x = int(target_x - half_crop)
        crop_x = max(0, min(crop_x, source_width - crop_width))
        crop_y = max(0, (source_height - crop_height) // 2)

        return CropWindow(
            x=crop_x,
            y=crop_y,
            width=crop_width,
            height=crop_height,
        )

    def generate_smart_dynamic_framing(
        self,
        video_path: str,
        start_time: float,
        end_time: float,
        target_aspect_ratio: float = 9.0 / 16.0,
        sample_interval: float = 1.0,  # Sample every 1.0s
    ) -> List[FramingInterval]:
        """
        Analyze clip timeline and generate dynamic framing intervals:
        - When a speaker is on screen -> 'speaker_zoom' (full-screen 9:16 crop)
        - When a presentation slide/graphic is on screen -> 'presentation_fit' (full presentation preserved with blurred bg)
        """
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            # Fallback to single speaker zoom if video cannot be opened
            cw = CropWindow(x=656, y=0, width=608, height=1080)
            return [FramingInterval(
                start_time=start_time,
                end_time=end_time,
                framing="speaker_zoom",
                crop_window=cw,
            )]

        source_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        source_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        video_fps = cap.get(cv2.CAP_PROP_FPS) or 24.0

        speaker_crop = self.analyze_crop_window(
            video_path, start_time, end_time, target_aspect_ratio=target_aspect_ratio
        )

        samples = []
        curr_t = start_time
        while curr_t < end_time:
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(curr_t * video_fps))
            ret, frame = cap.read()
            if ret and frame is not None:
                has_face, _, is_pres = self.detect_frame_content(frame)
                framing_type = "presentation_fit" if is_pres or (not has_face) else "speaker_zoom"
                samples.append((curr_t, framing_type))
            else:
                samples.append((curr_t, "speaker_zoom"))
            curr_t += sample_interval

        cap.release()

        if not samples:
            return [FramingInterval(
                start_time=start_time,
                end_time=end_time,
                framing="speaker_zoom",
                crop_window=speaker_crop,
            )]

        # Merge consecutive intervals
        intervals: List[FramingInterval] = []
        current_type = samples[0][1]
        interval_start = start_time

        for i in range(1, len(samples)):
            t, ftype = samples[i]
            if ftype != current_type:
                # Close current interval
                intervals.append(FramingInterval(
                    start_time=interval_start,
                    end_time=t,
                    framing=current_type,
                    crop_window=speaker_crop if current_type == "speaker_zoom" else None,
                    detected_type="presentation" if current_type == "presentation_fit" else "speaker",
                ))
                interval_start = t
                current_type = ftype

        # Append final interval
        intervals.append(FramingInterval(
            start_time=interval_start,
            end_time=end_time,
            framing=current_type,
            crop_window=speaker_crop if current_type == "speaker_zoom" else None,
            detected_type="presentation" if current_type == "presentation_fit" else "speaker",
        ))

        return intervals

    @staticmethod
    def check_transcript_presentation_cues(text: str) -> bool:
        """Check if speech contains phrases indicating a presentation or chart on screen."""
        text_lower = text.lower()
        for cue in PRESENTATION_CUES:
            if re.search(cue, text_lower):
                return True
        return False
