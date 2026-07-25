"""
In-memory task manager — tracks job state, progress and results.
For multi-process deployments, swap this for Redis-backed storage.
"""

import uuid
import time
import threading
from enum import Enum
from typing import Optional, Dict, Any
from dataclasses import dataclass, field


class JobStatus(str, Enum):
    QUEUED       = "queued"
    EXTRACTING   = "extracting_audio"
    TRANSCRIBING = "transcribing"
    CORRECTING   = "correcting"
    TRANSLATING  = "translating"
    RENDERING    = "rendering_video"
    COMPLETED    = "completed"
    FAILED       = "failed"


@dataclass
class Job:
    id: str
    filename: str
    caption_mode: str
    appearance: Optional[dict] = None
    status: JobStatus = JobStatus.QUEUED
    progress: int = 0                       # 0-100
    message: str = "Job queued"
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    error: Optional[str] = None

    # Result paths (relative to OUTPUT_DIR)
    srt_path: Optional[str] = None
    vtt_path: Optional[str] = None
    video_path: Optional[str] = None

    # Segments preview (list of dicts with start/end/text)
    preview_segments: list = field(default_factory=list)
    quality_summary: Optional[dict] = None


class TaskManager:
    def __init__(self):
        self._jobs: Dict[str, Job] = {}
        self._lock = threading.Lock()

    def create_job(self, filename: str, caption_mode: str, appearance: Optional[dict] = None) -> str:
        job_id = str(uuid.uuid4())
        with self._lock:
            self._jobs[job_id] = Job(
                id=job_id,
                filename=filename,
                caption_mode=caption_mode,
                appearance=appearance,
            )
        return job_id

    def get_job(self, job_id: str) -> Optional[Job]:
        with self._lock:
            return self._jobs.get(job_id)

    def update_job(self, job_id: str, **kwargs):
        with self._lock:
            job = self._jobs.get(job_id)
            if job:
                for key, value in kwargs.items():
                    if hasattr(job, key):
                        setattr(job, key, value)
                job.updated_at = time.time()

    def set_status(self, job_id: str, status: JobStatus, message: str, progress: int):
        self.update_job(
            job_id,
            status=status,
            message=message,
            progress=progress,
        )

    def complete_job(
        self,
        job_id: str,
        srt_path: str,
        vtt_path: str,
        video_path: str,
        preview_segments: list,
        quality_summary: Optional[dict] = None,
    ):
        self.update_job(
            job_id,
            status=JobStatus.COMPLETED,
            progress=100,
            message="Processing complete",
            srt_path=srt_path,
            vtt_path=vtt_path,
            video_path=video_path,
            preview_segments=preview_segments,
            quality_summary=quality_summary,
        )

    def fail_job(self, job_id: str, error: str):
        self.update_job(
            job_id,
            status=JobStatus.FAILED,
            message="Processing failed",
            error=error,
        )

    def list_jobs(self) -> list:
        with self._lock:
            return list(self._jobs.values())

    def job_to_dict(self, job_id: str) -> Optional[Dict[str, Any]]:
        job = self.get_job(job_id)
        if not job:
            return None
        return {
            "id": job.id,
            "filename": job.filename,
            "caption_mode": job.caption_mode,
            "appearance": job.appearance,
            "status": job.status,
            "progress": job.progress,
            "message": job.message,
            "created_at": job.created_at,
            "updated_at": job.updated_at,
            "error": job.error,
            "srt_path": job.srt_path,
            "vtt_path": job.vtt_path,
            "video_path": job.video_path,
            "preview_segments": job.preview_segments[:30],  # cap for response size
            "quality_summary": job.quality_summary,
        }


# Singleton
task_manager = TaskManager()
