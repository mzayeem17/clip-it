"""FastAPI Local Web Studio backend for KlipForge."""
from __future__ import annotations
import os
import sys
import uuid
from pathlib import Path
from typing import Dict, Any, Optional, List
from fastapi import FastAPI, HTTPException, BackgroundTasks, UploadFile, File
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Add src to path
src_dir = Path(__file__).resolve().parents[2]
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

from video_engine.media.probe import probe_media, find_binary
from video_engine.transcription.transcriber import Transcriber
from video_engine.intelligence.clip_selector import ClipSelector
from video_engine.captions.presets import PRESETS, get_preset
from video_engine.captions.ass_builder import ASSBuilder
from video_engine.rendering.renderer import VideoRenderer
from video_engine.quality.validator import QualityValidator
from video_engine.projects.manager import ProjectManager
from video_engine.schemas.models import (
    EditDecisionList,
    LayoutConfig,
    SocialMetadata,
    CandidateClip,
)

app = FastAPI(title="KlipForge Local Studio", version="1.0.0")

# Security: Restrict CORS strictly to local origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:8765", "http://localhost:8765", "http://127.0.0.1:5173", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

JOBS: Dict[str, Dict[str, Any]] = {}
TRANSCRIPTS: Dict[str, Any] = {}
PROJECT_MANAGER = ProjectManager()


class InspectRequest(BaseModel):
    file_path: str


class TranscribeRequest(BaseModel):
    file_path: str
    model_size: str = "base"
    language: Optional[str] = None


class ClipSelectRequest(BaseModel):
    file_path: str
    max_clips: int = 5
    min_duration: float = 20.0
    max_duration: float = 65.0
    topic_focus: Optional[str] = None


class RenderRequest(BaseModel):
    project_id: str = "default_project"
    clip_id: str = "clip_001"
    source_media_path: str
    start_time: float
    end_time: float
    preset_name: str = "bold_creator"
    layout_type: str = "blurred_bg"
    client_name: str = "default"


@app.get("/api/health")
def get_health():
    return {
        "status": "healthy",
        "app": "KlipForge Studio",
        "version": "1.0.0",
        "engine": "FFmpeg 7.0 + faster-whisper CTranslate2",
    }


@app.get("/api/presets")
def list_presets():
    return [p.model_dump() for p in PRESETS.values()]


@app.post("/api/media/inspect")
def inspect_media_endpoint(req: InspectRequest):
    if not os.path.exists(req.file_path):
        raise HTTPException(status_code=404, detail="Media file not found")
    info = probe_media(req.file_path)
    return info.model_dump()


@app.post("/api/transcribe")
def transcribe_endpoint(req: TranscribeRequest):
    if not os.path.exists(req.file_path):
        raise HTTPException(status_code=404, detail="File not found")
    transcriber = Transcriber(model_size=req.model_size)
    res = transcriber.transcribe(req.file_path, language=req.language)
    TRANSCRIPTS[req.file_path] = res
    return {
        "file_path": req.file_path,
        "language": res.language,
        "duration": res.duration,
        "segments_count": len(res.segments),
        "full_text": res.full_text,
    }


@app.post("/api/clips/select")
def select_clips_endpoint(req: ClipSelectRequest):
    if req.file_path not in TRANSCRIPTS:
        transcriber = Transcriber()
        TRANSCRIPTS[req.file_path] = transcriber.transcribe(req.file_path)
    t = TRANSCRIPTS[req.file_path]
    selector = ClipSelector(mode="heuristic")
    clips = selector.select_clips(
        transcript=t,
        max_clips=req.max_clips,
        min_duration=req.min_duration,
        max_duration=req.max_duration,
        topic_focus=req.topic_focus,
    )
    return [c.model_dump() for c in clips]


def _background_render_task(job_id: str, req: RenderRequest):
    try:
        JOBS[job_id]["status"] = "rendering"
        JOBS[job_id]["progress"] = 0.1

        proj_dir = PROJECT_MANAGER.get_project_dir(req.project_id, req.client_name)
        out_file = str(proj_dir / "exports" / f"{req.clip_id}_captioned.mp4")
        clean_file = str(proj_dir / "exports" / f"{req.clip_id}_clean.mp4")
        ass_file = str(proj_dir / "exports" / f"{req.clip_id}.ass")

        preset = get_preset(req.preset_name)
        layout = LayoutConfig(type=req.layout_type, target_width=1080, target_height=1920)

        # Generate subtitles if transcript exists
        if req.source_media_path in TRANSCRIPTS:
            t = TRANSCRIPTS[req.source_media_path]
            builder = ASSBuilder(preset=preset)
            builder.build_ass(t, req.start_time, req.end_time, ass_file)

        edl = EditDecisionList(
            project_id=req.project_id,
            clip_id=req.clip_id,
            source_media_path=req.source_media_path,
            start_time=req.start_time,
            end_time=req.end_time,
            output_width=1080,
            output_height=1920,
            layout=layout,
            caption_preset=preset,
            normalize_audio=True,
        )

        renderer = VideoRenderer()
        rendered_path = renderer.render(edl, out_file, ass_subtitle_path=ass_file if os.path.exists(ass_file) else None)
        renderer.render(edl, clean_file, ass_subtitle_path=None)

        validator = QualityValidator()
        report = validator.validate(rendered_path, expected_edl=edl)

        # Package deliverables
        zip_pkg = PROJECT_MANAGER.generate_delivery_package(
            project_id=req.project_id,
            clip_id=req.clip_id,
            captioned_video_path=rendered_path,
            clean_video_path=clean_file,
            validation_report=report,
            client_name=req.client_name,
        )

        JOBS[job_id]["status"] = "completed"
        JOBS[job_id]["progress"] = 1.0
        JOBS[job_id]["output_file"] = rendered_path
        JOBS[job_id]["delivery_zip"] = zip_pkg
        JOBS[job_id]["validation"] = report.model_dump()

    except Exception as e:
        JOBS[job_id]["status"] = "failed"
        JOBS[job_id]["error"] = str(e)


@app.post("/api/render")
def trigger_render_endpoint(req: RenderRequest, bg_tasks: BackgroundTasks):
    job_id = f"job_{uuid.uuid4().hex[:8]}"
    JOBS[job_id] = {
        "job_id": job_id,
        "status": "queued",
        "progress": 0.0,
        "clip_id": req.clip_id,
        "project_id": req.project_id,
    }
    bg_tasks.add_task(_background_render_task, job_id, req)
    return {"job_id": job_id, "status": "queued"}


@app.get("/api/jobs/{job_id}")
def get_job_status(job_id: str):
    if job_id not in JOBS:
        raise HTTPException(status_code=404, detail="Job not found")
    return JOBS[job_id]


@app.get("/api/deliverables/download/{client_name}/{project_id}/{clip_id}")
def download_package(client_name: str, project_id: str, clip_id: str):
    proj_dir = PROJECT_MANAGER.get_project_dir(project_id, client_name)
    zip_path = proj_dir / "deliverables" / f"{clip_id}_package.zip"
    if not zip_path.exists():
        raise HTTPException(status_code=404, detail="Delivery package not ready")
    return FileResponse(zip_path, media_type="application/zip", filename=f"{clip_id}_delivery_package.zip")


# Web Studio Single-Page Application (HTML + Tailwind + React UI)
@app.get("/", response_class=HTMLResponse)
def index_page():
    html_content = """<!DOCTYPE html>
<html lang="en" class="dark">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>KlipForge — AI Video Repurposing Studio</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <script>
    tailwind.config = {
      darkMode: 'class',
      theme: {
        extend: {
          colors: {
            brand: { 500: '#6366F1', 600: '#4F46E5', 700: '#4338CA' },
            accent: { 500: '#F59E0B' },
            dark: { 900: '#0B0F17', 800: '#111827', 700: '#1F2937', 600: '#374151' }
          }
        }
      }
    }
  </script>
  <style>
    body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #0B0F17; color: #F3F4F6; }
    .glass-panel { background: rgba(17, 24, 39, 0.85); backdrop-filter: blur(12px); border: 1px solid rgba(55, 65, 81, 0.5); }
  </style>
</head>
<body class="min-h-screen flex flex-col">
  <!-- Header -->
  <header class="border-b border-gray-800 bg-dark-900/90 sticky top-0 z-50 px-6 py-4 flex items-center justify-between">
    <div class="flex items-center space-x-3">
      <div class="w-10 h-10 rounded-xl bg-gradient-to-tr from-brand-600 to-accent-500 flex items-center justify-center font-black text-white text-xl shadow-lg shadow-brand-500/20">
        KF
      </div>
      <div>
        <h1 class="font-bold text-lg leading-tight tracking-tight text-white flex items-center gap-2">
          KlipForge <span class="text-xs bg-brand-500/20 text-brand-400 px-2 py-0.5 rounded-full border border-brand-500/30">V1.0 LOCAL</span>
        </h1>
        <p class="text-xs text-gray-400">Open-Source AI Video Repurposing Toolkit</p>
      </div>
    </div>
    <div class="flex items-center space-x-4">
      <div class="flex items-center gap-2 text-xs bg-emerald-500/10 text-emerald-400 px-3 py-1.5 rounded-full border border-emerald-500/20">
        <span class="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
        <span>Local Engine Ready</span>
      </div>
      <button class="text-xs bg-gray-800 hover:bg-gray-700 px-3 py-1.5 rounded-lg border border-gray-700 font-medium transition">Settings</button>
    </div>
  </header>

  <!-- Main Workspace -->
  <main class="flex-1 max-w-7xl w-full mx-auto p-6 grid grid-cols-1 lg:grid-cols-12 gap-6">
    <!-- Left Column: Source & Analysis -->
    <div class="lg:col-span-5 space-y-6">
      <!-- Media Ingestion -->
      <div class="glass-panel rounded-2xl p-6">
        <h2 class="text-sm font-semibold uppercase tracking-wider text-gray-400 mb-4 flex items-center gap-2">
          <span>1. Source Video Ingestion</span>
        </h2>
        <div class="space-y-4">
          <div>
            <label class="block text-xs font-medium text-gray-300 mb-1">Local Media File Path</label>
            <input id="sourcePath" type="text" class="w-full bg-dark-800 border border-gray-700 rounded-xl px-4 py-2.5 text-sm text-white focus:outline-none focus:border-brand-500" value="/Users/zayeem/Documents/Antigravity/gta6_shorts_automation/discard/neon_viral_cut_24s.mp4" placeholder="/path/to/video.mp4">
          </div>
          <div class="flex gap-3">
            <button onclick="inspectMedia()" class="flex-1 bg-gray-800 hover:bg-gray-700 border border-gray-700 text-sm font-medium py-2.5 rounded-xl transition">Inspect Media</button>
            <button onclick="startTranscription()" class="flex-1 bg-brand-600 hover:bg-brand-500 text-white text-sm font-semibold py-2.5 rounded-xl shadow-lg shadow-brand-600/30 transition">Transcribe Speech</button>
          </div>
        </div>
        <div id="mediaDetails" class="mt-4 p-3 bg-dark-800/60 rounded-xl text-xs text-gray-300 space-y-1 hidden"></div>
      </div>

      <!-- Candidate Moments -->
      <div class="glass-panel rounded-2xl p-6">
        <div class="flex items-center justify-between mb-4">
          <h2 class="text-sm font-semibold uppercase tracking-wider text-gray-400">2. AI Candidate Moments</h2>
          <button onclick="selectClips()" class="text-xs text-brand-400 hover:text-brand-300 font-medium">Re-analyze</button>
        </div>
        <div id="clipsList" class="space-y-3">
          <div class="text-xs text-gray-500 py-6 text-center">Transcribe media to discover high-retention candidate clips.</div>
        </div>
      </div>
    </div>

    <!-- Right Column: Clip Editor & Export -->
    <div class="lg:col-span-7 space-y-6">
      <div class="glass-panel rounded-2xl p-6">
        <h2 class="text-sm font-semibold uppercase tracking-wider text-gray-400 mb-4">3. Short-Form Studio & Styling</h2>
        
        <!-- Video Preview Container (9:16 aspect ratio box) -->
        <div class="flex justify-center bg-black/50 rounded-2xl p-6 border border-gray-800">
          <div class="relative w-[270px] h-[480px] bg-dark-900 rounded-xl overflow-hidden border border-gray-700 shadow-2xl flex flex-col justify-end p-4">
            <div class="absolute inset-0 flex items-center justify-center text-gray-600 text-xs">
              <span id="previewPlaceholder">9:16 Vertical Preview</span>
            </div>
            <!-- Live Caption Preview -->
            <div id="captionPreviewBox" class="relative z-10 text-center pb-6">
              <div id="captionPreviewText" class="font-black text-xl text-white tracking-wide leading-tight drop-shadow-[0_4px_4px_rgba(0,0,0,0.9)] uppercase">
                VIRAL <span class="text-yellow-400">SHORT-FORM</span> CAPTIONS
              </div>
            </div>
          </div>
        </div>

        <!-- Preset & Layout Controls -->
        <div class="grid grid-cols-2 gap-4 mt-6">
          <div>
            <label class="block text-xs font-medium text-gray-300 mb-1">Caption Typography Preset</label>
            <select id="presetSelect" onchange="updatePreviewStyle()" class="w-full bg-dark-800 border border-gray-700 rounded-xl px-3 py-2 text-sm text-white focus:outline-none focus:border-brand-500">
              <option value="bold_creator">Bold Creator (Cyber Gold)</option>
              <option value="minimal_cinematic">Minimal Cinematic (Sky Blue)</option>
              <option value="professional_business">Professional Business (Indigo)</option>
              <option value="karaoke">Karaoke (Emerald Green)</option>
              <option value="high_contrast">High Contrast (Neon Lime)</option>
              <option value="luxury_editorial">Luxury Editorial (Warm Amber)</option>
              <option value="modern_podcast">Modern Podcast (Vivid Orange)</option>
              <option value="cyberpunk_neon">Cyberpunk Neon (Pink/Cyan)</option>
            </select>
          </div>
          <div>
            <label class="block text-xs font-medium text-gray-300 mb-1">Vertical Layout Framing</label>
            <select id="layoutSelect" class="w-full bg-dark-800 border border-gray-700 rounded-xl px-3 py-2 text-sm text-white focus:outline-none focus:border-brand-500">
              <option value="blurred_bg">Blurred Background 9:16</option>
              <option value="single_speaker">Active Speaker Face Crop</option>
              <option value="split_screen">Split Screen (2-Speaker)</option>
            </select>
          </div>
        </div>

        <!-- Render & Export Actions -->
        <div class="mt-6 pt-6 border-t border-gray-800 flex items-center justify-between">
          <div>
            <div id="renderStatusText" class="text-xs text-gray-400">Ready to export.</div>
          </div>
          <button onclick="startRender()" class="bg-gradient-to-r from-brand-600 to-accent-500 hover:from-brand-500 hover:to-accent-400 text-white font-bold text-sm px-6 py-3 rounded-xl shadow-lg shadow-brand-500/25 transition">
            Export 9:16 Vertical Short
          </button>
        </div>
      </div>
    </div>
  </main>

  <script>
    async function inspectMedia() {
      const path = document.getElementById('sourcePath').value;
      const res = await fetch('/api/media/inspect', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({file_path: path})
      });
      const data = await res.json();
      const div = document.getElementById('mediaDetails');
      div.classList.remove('hidden');
      div.innerHTML = `<strong>Resolution:</strong> ${data.width}x${data.height} (${data.aspect_ratio}) | <strong>Duration:</strong> ${data.duration}s | <strong>Codec:</strong> ${data.video_codec}`;
    }

    async function startTranscription() {
      const path = document.getElementById('sourcePath').value;
      const btn = event.target;
      btn.innerText = "Transcribing...";
      const res = await fetch('/api/transcribe', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({file_path: path})
      });
      const data = await res.json();
      btn.innerText = "Transcribe Speech";
      selectClips();
    }

    async function selectClips() {
      const path = document.getElementById('sourcePath').value;
      const res = await fetch('/api/clips/select', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({file_path: path, max_clips: 3, min_duration: 10, max_duration: 25})
      });
      const clips = await res.json();
      const list = document.getElementById('clipsList');
      list.innerHTML = "";
      clips.forEach((c, idx) => {
        list.innerHTML += `
          <div class="p-4 bg-dark-800 rounded-xl border border-gray-700/60 hover:border-brand-500/50 cursor-pointer transition">
            <div class="flex justify-between items-center mb-1">
              <span class="font-bold text-sm text-white">${c.title}</span>
              <span class="text-xs font-semibold px-2 py-0.5 rounded-full bg-accent-500/20 text-accent-400">Score: ${c.score}</span>
            </div>
            <p class="text-xs text-gray-400 mb-2">${c.summary.substring(0, 110)}...</p>
            <div class="flex justify-between items-center text-[11px] text-gray-500">
              <span>${c.start.toFixed(1)}s - ${c.end.toFixed(1)}s (${c.duration.toFixed(1)}s)</span>
              <span class="text-brand-400 font-medium">Hook: ${c.hook_strength}/100</span>
            </div>
          </div>
        `;
      });
    }

    function updatePreviewStyle() {
      const preset = document.getElementById('presetSelect').value;
      const text = document.getElementById('captionPreviewText');
      if (preset === 'minimal_cinematic') {
        text.innerHTML = 'VIRAL <span class="text-sky-400">SHORT-FORM</span> CAPTIONS';
      } else if (preset === 'professional_business') {
        text.innerHTML = 'VIRAL <span class="text-indigo-400">SHORT-FORM</span> CAPTIONS';
      } else if (preset === 'karaoke') {
        text.innerHTML = 'VIRAL <span class="text-emerald-400">SHORT-FORM</span> CAPTIONS';
      } else if (preset === 'high_contrast') {
        text.innerHTML = 'VIRAL <span class="text-lime-400">SHORT-FORM</span> CAPTIONS';
      } else {
        text.innerHTML = 'VIRAL <span class="text-yellow-400">SHORT-FORM</span> CAPTIONS';
      }
    }

    async function startRender() {
      const path = document.getElementById('sourcePath').value;
      const preset = document.getElementById('presetSelect').value;
      const layout = document.getElementById('layoutSelect').value;
      const statusText = document.getElementById('renderStatusText');
      statusText.innerText = "Queuing render job...";

      const res = await fetch('/api/render', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          source_media_path: path,
          start_time: 0.0,
          end_time: 20.0,
          preset_name: preset,
          layout_type: layout
        })
      });
      const data = await res.json();
      statusText.innerText = `Rendering in background (Job: ${data.job_id})...`;

      const pollInterval = setInterval(async () => {
        const jRes = await fetch(`/api/jobs/${data.job_id}`);
        const job = await jRes.json();
        if (job.status === 'completed') {
          clearInterval(pollInterval);
          statusText.innerHTML = `✅ Render complete! <a href="/api/deliverables/download/default/default_project/clip_001" class="text-accent-400 underline font-bold ml-2">Download Client ZIP Package</a>`;
        } else if (job.status === 'failed') {
          clearInterval(pollInterval);
          statusText.innerText = `❌ Render failed: ${job.error}`;
        }
      }, 1500);
    }
  </script>
</body>
</html>
"""
    return HTMLResponse(content=html_content)


def start_server(host: str = "127.0.0.1", port: int = 8765):
    """Launch local FastAPI server with uvicorn."""
    import uvicorn
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    start_server()
