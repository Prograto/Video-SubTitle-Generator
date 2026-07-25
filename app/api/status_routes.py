"""
Job status routes.
GET  /api/v1/jobs/{job_id}   — poll job status
GET  /api/v1/jobs            — list all jobs (admin)
"""

import logging
from fastapi import APIRouter, HTTPException
from app.core.task_manager import task_manager

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/jobs/{job_id}")
async def get_job_status(job_id: str):
    """Poll status of a processing job."""
    data = task_manager.job_to_dict(job_id)
    if not data:
        raise HTTPException(status_code=404, detail="Job not found")
    return data


@router.get("/jobs")
async def list_jobs():
    """List all jobs (admin endpoint)."""
    jobs = task_manager.list_jobs()
    return {
        "total": len(jobs),
        "jobs": [
            {
                "id":           j.id,
                "filename":     j.filename,
                "caption_mode": j.caption_mode,
                "status":       j.status,
                "progress":     j.progress,
                "created_at":   j.created_at,
            }
            for j in jobs
        ],
    }
