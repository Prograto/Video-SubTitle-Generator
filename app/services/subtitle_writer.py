"""
Subtitle writer — generates SRT and WebVTT files from segment lists.
Replicates the notebook's format_timestamp() and SRT writing logic.
"""

import logging
from pathlib import Path
from typing import List, Dict

logger = logging.getLogger(__name__)


def _fmt_srt(seconds: float) -> str:
    """Exactly matches the notebook's format_timestamp() function."""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds - int(seconds)) * 1000)
    return f"{hours:02}:{minutes:02}:{secs:02},{millis:03}"


def _fmt_vtt(seconds: float) -> str:
    """WebVTT format — same as SRT but dot instead of comma for ms."""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds - int(seconds)) * 1000)
    return f"{hours:02}:{minutes:02}:{secs:02}.{millis:03}"


def _caption_text(seg: Dict) -> str:
    text = seg["text"].strip()
    speaker = seg.get("speaker")
    if speaker:
        return f"{speaker}: {text}"
    return text


def write_srt(segments: List[Dict], output_path: str) -> str:
    """Write segments to SRT file. Returns output_path."""
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        for i, seg in enumerate(segments, start=1):
            f.write(f"{i}\n")
            f.write(f"{_fmt_srt(seg['start'])} --> {_fmt_srt(seg['end'])}\n")
            f.write(f"{_caption_text(seg)}\n\n")
    logger.info(f"SRT written: {output_path} ({len(segments)} entries)")
    return output_path


def write_vtt(segments: List[Dict], output_path: str) -> str:
    """Write segments to WebVTT file. Returns output_path."""
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("WEBVTT\n\n")
        for i, seg in enumerate(segments, start=1):
            f.write(f"{i}\n")
            f.write(f"{_fmt_vtt(seg['start'])} --> {_fmt_vtt(seg['end'])}\n")
            f.write(f"{_caption_text(seg)}\n\n")
    logger.info(f"VTT written: {output_path} ({len(segments)} entries)")
    return output_path


def write_both(segments: List[Dict], base_path: str):
    """
    Write both SRT and VTT from the same segments.
    base_path: full path without extension, e.g. /outputs/<job_id>/captions
    Returns (srt_path, vtt_path).
    """
    srt = write_srt(segments, base_path + ".srt")
    vtt = write_vtt(segments, base_path + ".vtt")
    return srt, vtt
