"""Smart video reframing and face tracking using OpenCV."""
from __future__ import annotations
import os
from pathlib import Path
from typing import Optional, Tuple, List
import cv2
import numpy as np
from video_engine.schemas.models import CropWindow, MediaInfo


class FaceTracker:
    def __init__(self):
        # Load OpenCV Haar cascade for face detection
        cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        if not os.path.exists(cascade_path):
            raise FileNotFoundError(f"OpenCV cascade file not found: {cascade_path}")
        self.face_cascade = cv2.CascadeClassifier(cascade_path)

    def analyze_crop_window(
        self,
        video_path: str,
        start_time: float,
        end_time: float,
        target_aspect_ratio: float = 9.0 / 16.0,  # 9:16
        sample_fps: float = 2.0,
    ) -> CropWindow:
        """
        Sample frames across the selected segment, detect face positions,
        apply motion smoothing (EMA), and compute the optimal stable crop window.
        """
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise RuntimeError(f"Cannot open video file: {video_path}")

        source_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        source_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        video_fps = cap.get(cv2.CAP_PROP_FPS) or 30.0

        # Calculate crop dimensions to match target aspect ratio (9:16)
        # Maximize height to fit source height
        crop_height = source_height
        crop_width = int(crop_height * target_aspect_ratio)

        if crop_width > source_width:
            # If source is too narrow, constrain by width
            crop_width = source_width
            crop_height = int(crop_width / target_aspect_ratio)

        # Default center crop
        default_center_x = source_width // 2
        detected_centers_x: List[float] = []

        # Sample frames within [start_time, end_time]
        start_frame = int(start_time * video_fps)
        end_frame = int(end_time * video_fps)
        step_frames = max(1, int(video_fps / sample_fps))

        for frame_idx in range(start_frame, end_frame, step_frames):
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
            ret, frame = cap.read()
            if not ret or frame is None:
                continue

            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = self.face_cascade.detectMultiScale(
                gray,
                scaleFactor=1.1,
                minNeighbors=4,
                minSize=(60, 60),
            )

            if len(faces) > 0:
                # Pick largest face
                largest_face = max(faces, key=lambda f: f[2] * f[3])
                fx, fy, fw, fh = largest_face
                face_center_x = fx + (fw / 2.0)
                detected_centers_x.append(face_center_x)

        cap.release()

        # If faces detected, compute smoothed center
        if detected_centers_x:
            # Filter outliers using median or mean
            target_x = float(np.median(detected_centers_x))
        else:
            target_x = float(default_center_x)

        # Clamp crop_x so crop stays strictly inside frame bounds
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
