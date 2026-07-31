"""
Processing pipeline — orchestrates all services for one captioning job.
Runs in a background thread so FastAPI stays responsive.
"""

import os
import logging
import threading
import traceback
from pathlib import Path

from app.core.config import settings, CAPTION_MODES
from app.core.task_manager import task_manager, JobStatus
from app.services.audio_extractor import extract_audio
from app.services.transcriber import transcribe
from app.services.subtitle_writer import write_both
from app.services.video_renderer import burn_subtitles
from app.services.proofreader import (
    proofread_telugu,
    romanize_telugu,
    proofread_english,
    translate_via_gemini,
)

logger = logging.getLogger(__name__)


def _summarize_quality(segments: list[dict]) -> dict:
    confidences = [
        seg.get("confidence")
        for seg in segments
        if isinstance(seg.get("confidence"), (int, float))
    ]
    low_confidence = [
        seg
        for seg in segments
        if isinstance(seg.get("confidence"), (int, float)) and seg["confidence"] < 60
    ]
    if confidences:
        avg_confidence = round(sum(confidences) / len(confidences), 1)
        min_confidence = min(confidences)
    else:
        avg_confidence = None
        min_confidence = None
    return {
        "average_confidence": avg_confidence,
        "lowest_confidence": min_confidence,
        "low_confidence_segments": len(low_confidence),
        "has_warning": bool(low_confidence),
    }


def process_video(job_id: str, video_path: str, caption_mode: str, appearance: dict | None = None):
    """
    Full pipeline:
      1. Extract audio (WAV 16 kHz mono)
      2. Transcribe with Whisper
      3. [Optional] Gemini proofreading (Telugu only)
      4. [Optional] Translate with NLLB-200
      5. Write SRT + VTT
      6. Burn subtitles into video
      7. Mark job complete
    """

    def progress(pct: int, msg: str):
        task_manager.set_status(job_id, _current_status[0], msg, pct)
        logger.info(f"[{job_id}] {pct}% — {msg}")

    _current_status = [JobStatus.QUEUED]

    try:
        mode = CAPTION_MODES[caption_mode]
        speech_lang   = mode["speech_lang"]
        output_lang   = mode["output_lang"]
        needs_translation = mode["needs_translation"]
        is_romanized  = mode.get("is_romanized", False)

        # Output directory for this job
        job_dir = Path(settings.OUTPUT_DIR) / job_id
        job_dir.mkdir(parents=True, exist_ok=True)

        audio_path  = str(job_dir / "audio.wav")
        base_path   = str(job_dir / "captions")
        out_video   = str(job_dir / "output_captioned.mp4")

        # ── Step 1: Extract audio ────────────────────────────────
        _current_status[0] = JobStatus.EXTRACTING
        task_manager.set_status(
            job_id, JobStatus.EXTRACTING, "Extracting audio from video…", 5
        )
        extract_audio(video_path, audio_path)

        # ── Step 2: Transcribe ───────────────────────────────────
        _current_status[0] = JobStatus.TRANSCRIBING
        task_manager.set_status(
            job_id, JobStatus.TRANSCRIBING, "Transcribing speech…", 10
        )
        segments = transcribe(
            audio_path,
            speech_lang,
            progress_callback=progress,
        )

        if not segments:
            raise ValueError("No speech detected in the uploaded video.")

        # ── Step 3: Proofread ──────────────────
        gemini_allowed = bool(settings.GOOGLE_API_KEY) and not settings.SKIP_GEMINI_ON_RENDER

        if speech_lang == "Telugu" and gemini_allowed:
            _current_status[0] = JobStatus.CORRECTING
            task_manager.set_status(
                job_id, JobStatus.CORRECTING, "Proofreading Telugu transcription…", 30
            )
            segments = proofread_telugu(segments)
        elif speech_lang == "English" and gemini_allowed:
            _current_status[0] = JobStatus.CORRECTING
            task_manager.set_status(
                job_id, JobStatus.CORRECTING, "Proofreading English transcription…", 30
            )
            segments = proofread_english(segments)

        # ── Step 3.5: Romanize if needed ──────────────────────────
        if is_romanized:
            _current_status[0] = JobStatus.CORRECTING
            task_manager.set_status(
                job_id, JobStatus.CORRECTING, "Romanizing Telugu script to English characters…", 35
            )
            segments = romanize_telugu(segments)

        # ── Step 4: Translate if needed ──────────────────────────
        if needs_translation and gemini_allowed:
            _current_status[0] = JobStatus.TRANSLATING
            task_manager.set_status(
                job_id, JobStatus.TRANSLATING,
                f"Translating {speech_lang} → {output_lang}…", 40
            )
            segments = translate_via_gemini(
                segments,
                source_lang=speech_lang,
                target_lang=output_lang,
            )
            progress(80, "Translation complete")
        elif needs_translation:
            progress(88, "Skipping translation on this deployment")
        else:
            progress(88, "Skipping translation (same language)")

        # ── Step 5: Write subtitles ──────────────────────────────
        task_manager.set_status(
            job_id, JobStatus.RENDERING, "Writing subtitle files…", 90
        )
        srt_path, vtt_path = write_both(segments, base_path)

        # ── Step 6: Burn subtitles into video ────────────────────
        task_manager.set_status(
            job_id, JobStatus.RENDERING, "Burning subtitles into video…", 92
        )
        burn_subtitles(video_path, srt_path, out_video, appearance=appearance)

        # ── Step 7: Complete ─────────────────────────────────────
        # Return paths relative to OUTPUT_DIR for URL construction
        rel = lambda p: str(Path(p).relative_to(settings.OUTPUT_DIR))
        quality_summary = _summarize_quality(segments)

        task_manager.complete_job(
            job_id=job_id,
            srt_path=rel(srt_path),
            vtt_path=rel(vtt_path),
            video_path=rel(out_video),
            preview_segments=segments[:50],
            quality_summary=quality_summary,
        )
        logger.info(f"[{job_id}] ✅ Job completed successfully")

    except Exception as exc:
        err = traceback.format_exc()
        logger.error(f"[{job_id}] ❌ Pipeline error:\n{err}")
        task_manager.fail_job(job_id, str(exc))

    finally:
        # Keep audio.wav for debugging as requested
        logger.info(f"[{job_id}] Keeping audio.wav for debugging in outputs folder")



def _cleanup(job_id: str):
    """Remove intermediate audio file after processing."""
    audio = Path(settings.OUTPUT_DIR) / job_id / "audio.wav"
    if audio.exists():
        try:
            audio.unlink()
            logger.debug(f"Cleaned up {audio}")
        except Exception:
            pass


def start_pipeline(job_id: str, video_path: str, caption_mode: str, appearance: dict | None = None):
    """Launch pipeline in a daemon background thread."""
    t = threading.Thread(
        target=process_video,
        args=(job_id, video_path, caption_mode, appearance),
        daemon=True,
        name=f"pipeline-{job_id[:8]}",
    )
    t.start()
    logger.info(f"Pipeline thread started for job {job_id}")
    return t


def rerender_from_segments(job_id: str, segments: list[dict]):
    """
    Rebuild subtitle files and the burned-in video from user-edited segments.
    Keeps the original style settings that were used for the job.
    """
    job = task_manager.get_job(job_id)
    if not job:
        raise ValueError("Job not found")

    job_dir = Path(settings.OUTPUT_DIR) / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    base_path = str(job_dir / "captions")
    out_video = str(job_dir / "output_captioned.mp4")
    source_video = Path(settings.UPLOAD_DIR) / job_id / job.filename

    appearance = job.appearance or {
        "style": "classic",
        "animation": "fade",
        "font": "Inter",
        "size": "medium",
    }

    task_manager.set_status(
        job_id,
        JobStatus.RENDERING,
        "Re-rendering edited captions…",
        95,
    )
    srt_path, vtt_path = write_both(segments, base_path)
    burn_subtitles(str(source_video), srt_path, out_video, appearance=appearance)
    rel = lambda p: str(Path(p).relative_to(settings.OUTPUT_DIR))
    task_manager.complete_job(
        job_id=job_id,
        srt_path=rel(srt_path),
        vtt_path=rel(vtt_path),
        video_path=rel(out_video),
        preview_segments=segments[:50],
        quality_summary=job.quality_summary,
    )
