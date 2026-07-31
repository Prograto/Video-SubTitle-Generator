"""
Video processing API routes.
POST /api/v1/upload   — accepts a video file + caption_mode, returns job_id
GET  /api/v1/modes    — lists available caption modes
GET  /api/v1/download/{job_id}/{file_type} — download SRT / VTT / video
"""

import os
import shutil
import logging
import threading
from pathlib import Path

from fastapi import APIRouter, File, Form, UploadFile, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.core.config import (
    settings,
    CAPTION_MODES,
    CAPTION_STYLES,
    CAPTION_ANIMATIONS,
    CAPTION_IN_ANIMATIONS,
    CAPTION_OUT_ANIMATIONS,
    CAPTION_FONTS,
    CAPTION_SIZES,
)
from app.core.task_manager import task_manager, JobStatus
from app.services.pipeline import start_pipeline, rerender_from_segments

logger = logging.getLogger(__name__)
router = APIRouter()


class CaptionSegmentEdit(BaseModel):
    start: float = Field(ge=0)
    end: float = Field(ge=0)
    text: str


class CaptionEditRequest(BaseModel):
    segments: list[CaptionSegmentEdit]


@router.get("/modes")
async def list_modes():
    """Return available captioning modes."""
    return {
        "modes": [
            {"id": k, "label": v["label"]}
            for k, v in CAPTION_MODES.items()
        ]
    }


@router.get("/caption-options")
async def caption_options():
    """Return the curated appearance options available to the editor."""
    return {
        "styles": [{"id": key, **value} for key, value in CAPTION_STYLES.items()],
        "animations": [{"id": key, **value} for key, value in CAPTION_ANIMATIONS.items()],
        "in_animations": [{"id": key, **value} for key, value in CAPTION_IN_ANIMATIONS.items()],
        "out_animations": [{"id": key, **value} for key, value in CAPTION_OUT_ANIMATIONS.items()],
        "fonts": [{"id": key, **value} for key, value in CAPTION_FONTS.items()],
        "sizes": [{"id": key, **value} for key, value in CAPTION_SIZES.items()],
    }


@router.post("/upload")
async def upload_video(
    file: UploadFile = File(...),
    caption_mode: str = Form(...),
    caption_style: str = Form("classic"),
    caption_animation: str = Form("fade"),
    caption_in_animation: str = Form("fade"),
    caption_out_animation: str = Form("fade"),
    caption_font: str = Form("Inter"),
    caption_size: str = Form("medium"),
):
    """
    Accept a video upload and enqueue a captioning job.
    Returns {"job_id": "...", "status": "queued"}
    """
    # Validate extension
    ext = Path(file.filename).suffix.lower()
    if ext not in settings.ALLOWED_VIDEO_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. "
                   f"Allowed: {settings.ALLOWED_VIDEO_EXTENSIONS}",
        )

    # Validate caption mode
    if caption_mode not in CAPTION_MODES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid caption_mode '{caption_mode}'. "
                   f"Choose from: {list(CAPTION_MODES.keys())}",
        )

    choices = {
        "caption_style": (caption_style, CAPTION_STYLES),
        "caption_animation": (caption_animation, CAPTION_ANIMATIONS),
        "caption_in_animation": (caption_in_animation, CAPTION_IN_ANIMATIONS),
        "caption_out_animation": (caption_out_animation, CAPTION_OUT_ANIMATIONS),
        "caption_font": (caption_font, CAPTION_FONTS),
        "caption_size": (caption_size, CAPTION_SIZES),
    }
    for field, (value, options) in choices.items():
        if value not in options:
            raise HTTPException(status_code=400, detail=f"Invalid {field}")

    # Create job first (get job_id)
    # Start background processing
    appearance = {
        "style": caption_style,
        "animation": caption_animation,
        "in_animation": caption_in_animation,
        "out_animation": caption_out_animation,
        "font": caption_font,
        "size": caption_size,
    }
    job_id = task_manager.create_job(
        filename=file.filename,
        caption_mode=caption_mode,
        appearance=appearance,
    )

    # Save uploaded file to uploads/<job_id>/<original_name>
    upload_dir = Path(settings.UPLOAD_DIR) / job_id
    upload_dir.mkdir(parents=True, exist_ok=True)
    video_path = str(upload_dir / file.filename)

    try:
        with open(video_path, "wb") as out:
            chunk_size = 1024 * 1024  # 1 MB chunks
            while True:
                chunk = await file.read(chunk_size)
                if not chunk:
                    break
                out.write(chunk)
    except Exception as e:
        task_manager.fail_job(job_id, f"Upload failed: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to save upload: {e}")

    size_mb = Path(video_path).stat().st_size / (1024 * 1024)
    logger.info(
        f"Uploaded '{file.filename}' ({size_mb:.1f} MB) — job {job_id}, mode={caption_mode}"
    )

    start_pipeline(job_id, video_path, caption_mode, appearance)

    return {
        "job_id":       job_id,
        "status":       "queued",
        "filename":     file.filename,
        "caption_mode": caption_mode,
        "appearance": appearance,
        "size_mb":      round(size_mb, 2),
    }


@router.post("/jobs/{job_id}/captions")
async def edit_captions(job_id: str, payload: CaptionEditRequest):
    """
    Save edited captions, regenerate SRT/VTT and re-burn the video in the background.
    """
    job = task_manager.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job.status != JobStatus.COMPLETED:
        raise HTTPException(status_code=400, detail=f"Job must be completed before editing captions (status: {job.status})")
    if not payload.segments:
        raise HTTPException(status_code=400, detail="No caption segments provided")

    segments = [
        {"start": seg.start, "end": seg.end, "text": seg.text.strip()}
        for seg in payload.segments
        if seg.text.strip()
    ]
    if not segments:
        raise HTTPException(status_code=400, detail="All edited captions were empty")

    task_manager.set_status(job_id, JobStatus.RENDERING, "Saving edited captions…", 96)
    task_manager.update_job(job_id, preview_segments=segments[:50])

    def _worker():
        try:
            rerender_from_segments(job_id, segments)
        except Exception as exc:
            logger.exception("Failed to save edited captions for job %s", job_id)
            task_manager.fail_job(job_id, f"Failed to re-render edited captions: {exc}")

    threading.Thread(target=_worker, daemon=True, name=f"caption-edit-{job_id[:8]}").start()
    return {"job_id": job_id, "status": "rendering", "message": "Edited captions are being re-rendered"}


@router.get("/download/{job_id}/{file_type}")
async def download_file(job_id: str, file_type: str):
    """
    Download a generated file.
    file_type: "srt" | "vtt" | "video"
    """
    job = task_manager.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if job.status != "completed":
        raise HTTPException(status_code=400, detail=f"Job not complete (status: {job.status})")

    path_map = {
        "srt":   job.srt_path,
        "vtt":   job.vtt_path,
        "video": job.video_path,
    }

    rel_path = path_map.get(file_type)
    if not rel_path:
        raise HTTPException(status_code=400, detail=f"Unknown file_type '{file_type}'")

    abs_path = Path(settings.OUTPUT_DIR) / rel_path

    if not abs_path.exists():
        raise HTTPException(status_code=404, detail="Output file not found on disk")

    media_type_map = {
        "srt":   "text/plain; charset=utf-8",
        "vtt":   "text/vtt; charset=utf-8",
        "video": "video/mp4",
    }

    return FileResponse(
        path=str(abs_path),
        media_type=media_type_map[file_type],
        filename=abs_path.name,
    )
