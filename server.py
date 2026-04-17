"""
MKV Converter — Local Standalone Server
Runs on http://localhost:8001 — open in any browser.
No external database needed. All data is in-memory.
"""
from fastapi import FastAPI, APIRouter, UploadFile, File, WebSocket, WebSocketDisconnect, BackgroundTasks
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.cors import CORSMiddleware
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional, Dict
import uuid
from datetime import datetime, timezone
import json
import asyncio
import subprocess
import re
import sys

ROOT_DIR = Path(__file__).parent
UPLOAD_DIR = ROOT_DIR / "uploads"
OUTPUT_DIR = ROOT_DIR / "outputs"
FRONTEND_DIR = ROOT_DIR / "frontend"
UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

app = FastAPI()
api_router = APIRouter(prefix="/api")

# In-memory job storage (no database needed for local use)
active_conversions: Dict[str, dict] = {}
websocket_connections: List[WebSocket] = []
main_loop = None

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# ---------- FFmpeg helpers ----------

QUALITY_PRESETS = {
    "low": {"crf": 28, "preset": "fast"},
    "medium": {"crf": 23, "preset": "medium"},
    "high": {"crf": 18, "preset": "slow"},
}

DURATION_REGEX = re.compile(r'Duration: (\d{2}):(\d{2}):(\d{2})\.(\d{2})')
TIME_REGEX = re.compile(r'time=(\d{2}):(\d{2}):(\d{2})\.(\d{2})')


def _parse_timecode(match) -> float:
    h, m, s, cs = map(int, match.groups())
    return h * 3600 + m * 60 + s + cs / 100


def _check_ffmpeg():
    """Check if FFmpeg is available on PATH."""
    try:
        subprocess.run(["ffmpeg", "-version"], capture_output=True, check=True)
        return True
    except (FileNotFoundError, subprocess.CalledProcessError):
        return False


def extract_media_info(file_path: str) -> dict:
    """Extract media information using ffprobe."""
    try:
        result = subprocess.run(
            ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", file_path],
            capture_output=True, text=True, check=True
        )
        probe = json.loads(result.stdout)
        video_info = next((s for s in probe['streams'] if s['codec_type'] == 'video'), None)
        audio_streams = [s for s in probe['streams'] if s['codec_type'] == 'audio']
        subtitle_streams = [s for s in probe['streams'] if s['codec_type'] == 'subtitle']

        audio_tracks = [
            {"index": i, "codec": s.get('codec_name', 'unknown'),
             "language": s.get('tags', {}).get('language', 'und'),
             "channels": s.get('channels', 2)}
            for i, s in enumerate(audio_streams)
        ]
        subtitle_tracks = [
            {"index": i, "codec": s.get('codec_name', 'unknown'),
             "language": s.get('tags', {}).get('language', 'und')}
            for i, s in enumerate(subtitle_streams)
        ]

        return {
            "duration": float(probe['format'].get('duration', 0)),
            "width": video_info.get('width') if video_info else None,
            "height": video_info.get('height') if video_info else None,
            "video_codec": video_info.get('codec_name') if video_info else None,
            "audio_codec": audio_streams[0].get('codec_name') if audio_streams else None,
            "audio_tracks": audio_tracks,
            "subtitle_tracks": subtitle_tracks,
            "format_name": probe['format'].get('format_name', ''),
            "file_size": int(probe['format'].get('size', 0))
        }
    except Exception as e:
        logger.error(f"Error extracting media info: {e}")
        return {"duration": None, "width": None, "height": None, "video_codec": None,
                "audio_codec": None, "audio_tracks": [], "subtitle_tracks": [],
                "format_name": "", "file_size": 0}


def run_async_from_thread(coro):
    if main_loop and main_loop.is_running():
        future = asyncio.run_coroutine_threadsafe(coro, main_loop)
        try:
            future.result(timeout=5)
        except Exception:
            pass


def _build_ffmpeg_cmd(input_path: str, output_path: str, settings: dict) -> list:
    preset = QUALITY_PRESETS.get(settings.get('quality', 'medium'), QUALITY_PRESETS['medium'])
    cmd = [
        'ffmpeg', '-i', input_path,
        '-c:v', 'libx264', '-crf', str(preset['crf']), '-preset', preset['preset'],
        '-c:a', 'aac', '-b:a', settings.get('bitrate', '192k'),
    ]
    if settings.get('audio_track', 0) > 0:
        cmd.extend(['-map', '0:v:0', '-map', f'0:a:{settings["audio_track"]}'])
    else:
        cmd.extend(['-map', '0:v:0', '-map', '0:a?'])
    if settings.get('include_subtitles', True):
        cmd.extend(['-c:s', 'copy'])
    else:
        cmd.extend(['-sn'])
    cmd.extend(['-y', output_path])
    return cmd


def convert_to_mkv(job_id: str, input_path: str, output_path: str, settings: dict):
    try:
        cmd = _build_ffmpeg_cmd(input_path, output_path, settings)
        logger.info(f"Starting conversion: {Path(input_path).name}")

        process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
        total_duration = None

        for line in process.stdout:
            if total_duration is None:
                m = DURATION_REGEX.search(line)
                if m:
                    total_duration = _parse_timecode(m)
            m = TIME_REGEX.search(line)
            if m and total_duration:
                progress = min(100, (_parse_timecode(m) / total_duration) * 100)
                if job_id in active_conversions:
                    active_conversions[job_id]['progress'] = progress
                    run_async_from_thread(broadcast_progress(job_id, progress))

        process.wait()

        if process.returncode == 0:
            active_conversions[job_id]['status'] = 'completed'
            active_conversions[job_id]['progress'] = 100
            active_conversions[job_id]['output_file'] = output_path
            run_async_from_thread(broadcast_progress(job_id, 100, 'completed'))
            logger.info(f"Conversion completed: {Path(input_path).name}")
        else:
            active_conversions[job_id]['status'] = 'failed'
            run_async_from_thread(broadcast_progress(job_id, 0, 'failed'))
            logger.error(f"Conversion failed: {Path(input_path).name}")

    except Exception as e:
        logger.error(f"Conversion error: {e}")
        if job_id in active_conversions:
            active_conversions[job_id]['status'] = 'failed'
            run_async_from_thread(broadcast_progress(job_id, 0, 'failed'))


async def broadcast_progress(job_id: str, progress: float, status: str = 'converting'):
    message = json.dumps({"job_id": job_id, "progress": progress, "status": status})
    for conn in websocket_connections:
        try:
            await conn.send_text(message)
        except Exception:
            pass


# ---------- API Routes ----------

@api_router.get("/")
async def root():
    return {"message": "MKV Converter API", "ffmpeg_available": _check_ffmpeg()}


@api_router.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    try:
        job_id = str(uuid.uuid4())
        file_path = UPLOAD_DIR / f"{job_id}_{file.filename}"

        with open(file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)

        media_info = extract_media_info(str(file_path))

        active_conversions[job_id] = {
            "filename": file.filename,
            "input_path": str(file_path),
            "status": "pending",
            "progress": 0,
            "media_info": media_info,
        }

        return {"job_id": job_id, "filename": file.filename, "media_info": media_info}
    except Exception as e:
        logger.error(f"Upload error: {e}")
        return {"error": str(e)}


@api_router.post("/convert/{job_id}")
async def start_conversion(job_id: str, settings: dict, background_tasks: BackgroundTasks):
    if job_id not in active_conversions:
        return {"error": "Job not found"}
    job = active_conversions[job_id]
    output_filename = Path(job['filename']).stem + ".mkv"
    output_path = str(OUTPUT_DIR / f"{job_id}_{output_filename}")

    active_conversions[job_id]['status'] = 'converting'
    active_conversions[job_id]['progress'] = 0
    active_conversions[job_id]['output_file'] = output_path

    background_tasks.add_task(convert_to_mkv, job_id, job['input_path'], output_path, settings)
    return {"success": True, "job_id": job_id, "status": "converting"}


@api_router.post("/retry/{job_id}")
async def retry_conversion(job_id: str, settings: dict, background_tasks: BackgroundTasks):
    if job_id not in active_conversions:
        return {"error": "Job not found"}
    job = active_conversions[job_id]
    if job['status'] != 'failed':
        return {"error": "Only failed jobs can be retried"}
    if not os.path.exists(job['input_path']):
        return {"error": "Source file no longer exists"}

    output_filename = Path(job['filename']).stem + ".mkv"
    output_path = str(OUTPUT_DIR / f"{job_id}_{output_filename}")
    if os.path.exists(output_path):
        os.remove(output_path)

    active_conversions[job_id]['status'] = 'converting'
    active_conversions[job_id]['progress'] = 0
    active_conversions[job_id]['output_file'] = output_path

    background_tasks.add_task(convert_to_mkv, job_id, job['input_path'], output_path, settings)
    return {"success": True, "job_id": job_id, "status": "converting"}


@api_router.delete("/jobs/{job_id}")
async def remove_job(job_id: str):
    if job_id in active_conversions:
        job = active_conversions[job_id]
        if job['status'] == 'converting':
            return {"error": "Cannot remove a converting job"}
        for key in ('input_path', 'output_file'):
            path = job.get(key)
            if path and os.path.exists(path):
                os.remove(path)
        del active_conversions[job_id]
    return {"success": True, "job_id": job_id}


@api_router.post("/convert-all")
async def convert_all(settings: dict, background_tasks: BackgroundTasks):
    started = []
    for job_id, job in active_conversions.items():
        if job['status'] == 'pending':
            output_filename = Path(job['filename']).stem + ".mkv"
            output_path = str(OUTPUT_DIR / f"{job_id}_{output_filename}")
            active_conversions[job_id]['status'] = 'queued'
            active_conversions[job_id]['output_file'] = output_path
            background_tasks.add_task(convert_to_mkv, job_id, job['input_path'], output_path, settings)
            started.append(job_id)
    return {"success": True, "started_jobs": started, "count": len(started)}


@api_router.get("/history")
async def get_history():
    jobs = []
    for job_id, job in active_conversions.items():
        jobs.append({
            "id": job_id,
            "filename": job['filename'],
            "status": job['status'],
            "progress": job.get('progress', 0),
            "media_info": job.get('media_info', {}),
        })
    return {"jobs": jobs}


@api_router.get("/status/{job_id}")
async def get_job_status(job_id: str):
    if job_id in active_conversions:
        job = active_conversions[job_id]
        return {"job_id": job_id, "status": job['status'], "progress": job['progress']}
    return {"error": "Job not found"}


@api_router.get("/download/{job_id}")
async def download_file(job_id: str):
    if job_id in active_conversions:
        job = active_conversions[job_id]
        if job['status'] == 'completed' and 'output_file' in job:
            output_path = job['output_file']
            if os.path.exists(output_path):
                original_stem = Path(job['filename']).stem
                return FileResponse(output_path, media_type='video/x-matroska',
                                    filename=f"{original_stem}.mkv")
    return {"error": "File not found or conversion not completed"}


@api_router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    websocket_connections.append(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        websocket_connections.remove(websocket)


# ---------- App Setup ----------

app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve built React frontend as static files
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR / "static")), name="static")

    @app.get("/{full_path:path}")
    async def serve_frontend(full_path: str):
        """Serve the React app for all non-API routes."""
        file_path = FRONTEND_DIR / full_path
        if file_path.exists() and file_path.is_file():
            return FileResponse(str(file_path))
        return FileResponse(str(FRONTEND_DIR / "index.html"))


@app.on_event("startup")
async def startup_event():
    global main_loop
    main_loop = asyncio.get_event_loop()
    if not _check_ffmpeg():
        logger.warning("=" * 60)
        logger.warning("  FFmpeg NOT FOUND! Please install FFmpeg first.")
        logger.warning("  See README.md for installation instructions.")
        logger.warning("=" * 60)
    else:
        logger.info("FFmpeg found. Ready to convert.")
    logger.info("Server running at http://localhost:8001")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
