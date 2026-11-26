"""Project management, client workspaces, and agency delivery packaging."""
from __future__ import annotations
import json
import os
import shutil
import zipfile
from pathlib import Path
from typing import List, Dict, Any, Optional
from video_engine.schemas.models import (
    EditDecisionList,
    BrandKit,
    SocialMetadata,
    ValidationReport,
    CandidateClip,
)
from video_engine.media.probe import find_binary


class ProjectManager:
    def __init__(self, base_dir: Optional[str] = None):
        if base_dir:
            self.base_dir = Path(base_dir).resolve()
        else:
            self.base_dir = Path(__file__).resolve().parents[3] / "projects"
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def get_project_dir(self, project_id: str, client_name: str = "default") -> Path:
        p = self.base_dir / client_name / project_id
        p.mkdir(parents=True, exist_ok=True)
        return p

    def create_project(self, project_id: str, client_name: str = "default") -> Dict[str, Any]:
        proj_dir = self.get_project_dir(project_id, client_name)
        (proj_dir / "sources").mkdir(exist_ok=True)
        (proj_dir / "transcripts").mkdir(exist_ok=True)
        (proj_dir / "clips").mkdir(exist_ok=True)
        (proj_dir / "exports").mkdir(exist_ok=True)
        (proj_dir / "deliverables").mkdir(exist_ok=True)

        meta_file = proj_dir / "project.json"
        metadata = {
            "project_id": project_id,
            "client_name": client_name,
            "created_at": "2026-11-27T02:00:00Z",
            "status": "created",
        }
        with open(meta_file, "w", encoding="utf-8") as f:
            json.dump(metadata, f, indent=2)

        return metadata

    def save_edl(self, edl: EditDecisionList, client_name: str = "default") -> str:
        proj_dir = self.get_project_dir(edl.project_id, client_name)
        edl_file = proj_dir / "clips" / f"{edl.clip_id}.json"
        with open(edl_file, "w", encoding="utf-8") as f:
            f.write(edl.model_dump_json(indent=2))
        return str(edl_file)

    def generate_delivery_package(
        self,
        project_id: str,
        clip_id: str,
        captioned_video_path: str,
        clean_video_path: Optional[str] = None,
        srt_subtitles_path: Optional[str] = None,
        vtt_subtitles_path: Optional[str] = None,
        social_metadata: Optional[SocialMetadata] = None,
        validation_report: Optional[ValidationReport] = None,
        client_name: str = "default",
    ) -> str:
        """
        Organize all deliverables into a client-ready package directory and build a .zip archive.
        """
        proj_dir = self.get_project_dir(project_id, client_name)
        package_dir = proj_dir / "deliverables" / clip_id
        package_dir.mkdir(parents=True, exist_ok=True)

        # 1. Captioned MP4
        cap_dest = package_dir / f"{clip_id}_captioned.mp4"
        if os.path.exists(captioned_video_path):
            shutil.copy2(captioned_video_path, cap_dest)

        # 2. Clean (B-roll / uncaptioned) MP4 if available
        if clean_video_path and os.path.exists(clean_video_path):
            clean_dest = package_dir / f"{clip_id}_clean.mp4"
            shutil.copy2(clean_video_path, clean_dest)

        # 3. Subtitles (SRT & VTT)
        if srt_subtitles_path and os.path.exists(srt_subtitles_path):
            shutil.copy2(srt_subtitles_path, package_dir / f"{clip_id}.srt")
        if vtt_subtitles_path and os.path.exists(vtt_subtitles_path):
            shutil.copy2(vtt_subtitles_path, package_dir / f"{clip_id}.vtt")

        # 4. Social Metadata & Posting Copy
        if social_metadata:
            meta_path = package_dir / "social_copy.json"
            with open(meta_path, "w", encoding="utf-8") as f:
                f.write(social_metadata.model_dump_json(indent=2))

            # Also create human-readable text file
            txt_path = package_dir / "POSTING_INSTRUCTIONS.txt"
            with open(txt_path, "w", encoding="utf-8") as f:
                f.write(f"=== {social_metadata.title} ===\n\n")
                if social_metadata.hooks:
                    f.write("ALTERNATIVE HOOKS:\n")
                    for h in social_metadata.hooks:
                        f.write(f"- {h}\n")
                    f.write("\n")
                f.write(f"DESCRIPTION:\n{social_metadata.description}\n\n")
                f.write(f"HASHTAGS:\n{' '.join(social_metadata.hashtags)}\n\n")
                if social_metadata.call_to_action:
                    f.write(f"CALL TO ACTION:\n{social_metadata.call_to_action}\n")

        # 5. Quality Report
        if validation_report:
            val_path = package_dir / "quality_report.json"
            with open(val_path, "w", encoding="utf-8") as f:
                f.write(validation_report.model_dump_json(indent=2))

        # 6. Generate thumbnail frame from 1.5s mark of captioned video
        if cap_dest.exists():
            thumb_dest = package_dir / f"{clip_id}_thumbnail.jpg"
            ffmpeg = find_binary("ffmpeg")
            cmd = [
                ffmpeg,
                "-y",
                "-ss", "00:00:01.500",
                "-i", str(cap_dest),
                "-vframes", "1",
                "-q:v", "2",
                str(thumb_dest)
            ]
            try:
                import subprocess
                subprocess.run(cmd, capture_output=True, check=True)
            except Exception:
                pass

        # 7. Create ZIP archive
        zip_path = proj_dir / "deliverables" / f"{clip_id}_package.zip"
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zipf:
            for root, _, files in os.walk(package_dir):
                for file in files:
                    full_p = Path(root) / file
                    rel_p = full_p.relative_to(package_dir)
                    zipf.write(full_p, arcname=str(rel_p))

        return str(zip_path)
