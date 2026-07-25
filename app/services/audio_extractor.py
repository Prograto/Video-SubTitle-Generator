"""
Audio extraction — pulls a 16 kHz mono WAV from the source video.
Exactly replicates the ffmpeg call from the notebook.
"""

import logging
import subprocess
from pathlib import Path

logger = logging.getLogger(__name__)


def extract_audio(video_path: str, audio_path: str) -> str:
    """
    Extract mono 16 kHz WAV from video_path → audio_path.
    Uses ffmpeg subprocess for compatibility across ffmpeg versions.
    Returns audio_path on success, raises RuntimeError on failure.
    """
    cmd = [
        "ffmpeg", "-y",
        "-i", video_path,
        "-vn",              # no video
        "-ac", "1",         # mono
        "-ar", "16000",     # 16 kHz — required by Whisper
        "-acodec", "pcm_s16le",
        audio_path,
    ]

    logger.info(f"Extracting audio: {Path(video_path).name} → {Path(audio_path).name}")

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=600,        # 10 min max
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"ffmpeg audio extraction failed:\n{result.stderr[-2000:]}"
        )

    if not Path(audio_path).exists():
        raise RuntimeError("ffmpeg ran without error but audio file was not created")

    size_mb = Path(audio_path).stat().st_size / (1024 * 1024)
    logger.info(f"Audio extracted successfully ({size_mb:.1f} MB)")
    return audio_path


def get_video_info(video_path: str) -> dict:
    """Return basic video metadata via ffprobe."""
    cmd = [
        "ffprobe",
        "-v", "quiet",
        "-print_format", "json",
        "-show_streams",
        "-show_format",
        video_path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if result.returncode != 0:
        return {}
    import json
    try:
        return json.loads(result.stdout)
    except Exception:
        return {}
