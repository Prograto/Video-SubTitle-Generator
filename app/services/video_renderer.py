"""
Video renderer — burns SRT subtitles into a video using ffmpeg subtitles filter.
Preserves original quality, frame rate, aspect ratio, and audio.
"""

import logging
import subprocess
import re
from pathlib import Path

from app.core.config import settings, CAPTION_STYLES, CAPTION_FONTS, CAPTION_SIZES

logger = logging.getLogger(__name__)


def burn_subtitles(
    video_path: str,
    srt_path: str,
    output_path: str,
    font_size: int = None,
    font_color: str = None,
    outline_color: str = None,
    outline_width: int = None,
    appearance: dict | None = None,
) -> str:
    """
    Burn subtitles into video using the ffmpeg subtitles filter.
    All video/audio streams are copied or re-encoded with minimal quality loss.

    Returns output_path on success, raises RuntimeError on failure.
    """
    font_size      = font_size      or settings.FONT_SIZE
    font_color     = font_color     or settings.FONT_COLOR
    outline_color  = outline_color  or settings.FONT_OUTLINE_COLOR

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    appearance = appearance or {}
    style = CAPTION_STYLES.get(appearance.get("style"), CAPTION_STYLES["classic"])
    font = CAPTION_FONTS.get(appearance.get("font"), CAPTION_FONTS["Inter"])["family"]
    size_scale = CAPTION_SIZES.get(appearance.get("size"), CAPTION_SIZES["medium"])["scale"]
    animation = appearance.get("animation", "fade")

    # ASS offers reliable styling and simple per-caption motion while retaining
    # the original SRT as a clean, downloadable subtitle file.
    ass_path = Path(output_path).with_suffix(".ass")
    _write_styled_ass(
        srt_path, ass_path, font, int(font_size * size_scale), style, animation,
        style["outline_width"] if outline_width is None else outline_width,
    )
    safe_ass = str(ass_path).replace("\\", "/").replace(":", "\\:")
    subtitle_filter = f"ass='{safe_ass}'"

    cmd = [
        "ffmpeg", "-y",
        "-i", video_path,
        "-vf", subtitle_filter,
        # Audio — copy stream unchanged
        "-c:a", "copy",
        # Video — H.264 high quality
        "-c:v", "libx264",
        "-crf", "18",           # visually lossless
        "-preset", "fast",
        # Keep original frame rate & aspect ratio
        "-vsync", "vfr",
        output_path,
    ]

    logger.info(f"Burning subtitles → {Path(output_path).name}")

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=settings.JOB_TIMEOUT_SECONDS,
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"ffmpeg subtitle burn failed:\n{result.stderr[-3000:]}"
        )

    if not Path(output_path).exists():
        raise RuntimeError("ffmpeg ran without error but output video was not created")

    size_mb = Path(output_path).stat().st_size / (1024 * 1024)
    logger.info(f"Video rendered: {output_path} ({size_mb:.1f} MB)")
    return output_path


def _ass_time(timestamp: str) -> str:
    hours, minutes, seconds = timestamp.replace(",", ".").split(":")
    return f"{int(hours)}:{int(minutes):02d}:{float(seconds):05.2f}"


def _ass_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}").replace("\n", "\\N")


def _animation_tag(animation: str) -> str:
    if animation == "pop":
        return r"{\fad(0,130)\fscx88\fscy88\t(0,160,\fscx100\fscy100)}"
    if animation == "rise":
        return r"{\move(960,1010,960,920)\fad(80,120)}"
    if animation == "fade":
        return r"{\fad(120,160)}"
    return ""


def _write_styled_ass(srt_path, ass_path, font, size, style, animation, outline):
    """Convert regular SRT entries into a styled, animated ASS render track."""
    raw = Path(srt_path).read_text(encoding="utf-8-sig")
    blocks = re.split(r"\r?\n\r?\n", raw.strip())
    events = []
    for block in blocks:
        lines = [line for line in block.splitlines() if line.strip()]
        if len(lines) < 3 or "-->" not in lines[1]:
            continue
        start, end = [value.strip() for value in lines[1].split("-->", 1)]
        text = _ass_escape("\n".join(lines[2:]))
        events.append(f"Dialogue: 0,{_ass_time(start)},{_ass_time(end)},Default,,0,0,0,,{_animation_tag(animation)}{text}")

    # ASS uses AABBGGRR colours and alpha 00=opaque, 70=semi-transparent.
    primary = f"&H00{style['primary'][4:6]}{style['primary'][2:4]}{style['primary'][:2]}"
    outline_colour = f"&H00{style['outline'][4:6]}{style['outline'][2:4]}{style['outline'][:2]}"
    back_alpha = "70" if style["box"] else "FF"
    back = f"&H{back_alpha}{style['back'][4:6]}{style['back'][2:4]}{style['back'][:2]}"
    border_style = 3 if style["box"] else 1
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Default,{font},{size},{primary},&H000000FF,{outline_colour},{back},-1,0,0,0,100,100,0,0,{border_style},{outline},1,2,110,110,58,1

[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
    Path(ass_path).write_text(header + "\n".join(events) + "\n", encoding="utf-8")
