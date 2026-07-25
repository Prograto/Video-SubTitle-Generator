"""
Application configuration — all tuneable values in one place.
Override any setting via environment variables.
"""

import os
from pathlib import Path
from pydantic_settings import BaseSettings


BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    # ── Directories ─────────────────────────────────────────────
    UPLOAD_DIR: str = str(BASE_DIR / "uploads")
    OUTPUT_DIR: str = str(BASE_DIR / "outputs")
    TEMP_DIR: str = str(BASE_DIR / "temp")
    LOG_FILE: str = str(BASE_DIR / "logs" / "app.log")

    # ── Whisper ──────────────────────────────────────────────────
    WHISPER_MODEL: str = "large-v3-turbo"   # best quality; use "medium" to reduce VRAM
    WHISPER_DEVICE: str = "cuda"             # "cpu" for CPU-only machines
    WHISPER_COMPUTE_TYPE: str = "float16"    # "int8" for CPU / low-VRAM
    WHISPER_BEAM_SIZE: int = 5
    WHISPER_BEST_OF: int = 5
    WHISPER_CONDITION_ON_PREVIOUS_TEXT: bool = False
    WHISPER_VAD_FILTER: bool = True
    WHISPER_VAD_THRESHOLD: float = 0.5
    WHISPER_VAD_MIN_SILENCE_DURATION_MS: int = 1000
    WHISPER_VAD_SPEECH_PAD_MS: int = 400
    WHISPER_CHUNK_LENGTH: int = 20
    WHISPER_COMPRESSION_RATIO_THRESHOLD: float = 2.4
    WHISPER_LOG_PROB_THRESHOLD: float = -1.0
    WHISPER_NO_SPEECH_THRESHOLD: float = 0.6
    WHISPER_WORD_TIMESTAMPS: bool = True
    WHISPER_HALLUCINATION_SILENCE_THRESHOLD: float = 2.0
    WHISPER_TEMPERATURES: list[float] = [0.0, 0.2, 0.4]







    # ── Translation (NLLB) ───────────────────────────────────────
    NLLB_MODEL: str = "facebook/nllb-200-distilled-600M"

    # ── HuggingFace Hub ──────────────────────────────────────────
    HF_TOKEN: str = ""


    # ── Gemini (optional ASR proofreading) ───────────────────────
    # Set GOOGLE_API_KEY env-var to enable Gemini proofreading
    GOOGLE_API_KEY: str = ""

    # ── File limits ──────────────────────────────────────────────
    MAX_UPLOAD_SIZE_MB: int = 2000          # 2 GB
    ALLOWED_VIDEO_EXTENSIONS: list = [
        ".mp4", ".mkv", ".avi", ".mov", ".webm", ".flv", ".m4v", ".ts",
    ]

    # ── Subtitle styling ────────────────────────────────────────
    FONT_SIZE: int = 24
    FONT_COLOR: str = "white"
    FONT_OUTLINE_COLOR: str = "black"
    FONT_OUTLINE_WIDTH: int = 2
    FONT_BOX: int = 1
    FONT_BOX_COLOR: str = "0x00000080"     # semi-transparent black

    # ── Misc ────────────────────────────────────────────────────
    MAX_CONCURRENT_JOBS: int = 2
    JOB_TIMEOUT_SECONDS: int = 7200        # 2 hours

    class Config:
        env_file = ".env"


settings = Settings()

# Language codes
LANG_CODES = {
    "English": "eng_Latn",
    "Telugu":  "tel_Telu",
    "Hindi":   "hin_Deva",
    "Tamil":   "tam_Taml",
    "Kannada": "kan_Knda",
}

WHISPER_LANG_MAP = {
    "Telugu":  "te",
    "English": "en",
}

CAPTION_MODES = {
    "te_to_en": {
        "label":       "Telugu Speech → English Captions",
        "speech_lang": "Telugu",
        "output_lang": "English",
        "needs_translation": True,
    },
    "te_to_te": {
        "label":       "Telugu Speech → Telugu Captions",
        "speech_lang": "Telugu",
        "output_lang": "Telugu",
        "needs_translation": False,
    },
    "en_to_en": {
        "label":       "English Speech → English Captions",
        "speech_lang": "English",
        "output_lang": "English",
        "needs_translation": False,
    },
    "en_to_te": {
        "label":       "English Speech → Telugu Captions",
        "speech_lang": "English",
        "output_lang": "Telugu",
        "needs_translation": True,
    },
    "te_to_romanized": {
        "label":       "Telugu Speech → Telugu English Captions",
        "speech_lang": "Telugu",
        "output_lang": "Telugu English",
        "needs_translation": False,
        "is_romanized": True,
    },
    "auto_mixed": {
        "label":       "Auto / Mixed Speech → Captions",
        "speech_lang": "Auto",
        "output_lang": "Auto",
        "needs_translation": False,
        "auto_language": True,
    },
}

# Curated, renderer-safe caption treatments.  These are deliberately whitelisted
# rather than accepting raw FFmpeg/ASS values from the browser.
CAPTION_STYLES = {
    "classic": {"label": "Classic", "description": "Clean white captions with a cinematic outline", "primary": "FFFFFF", "outline": "000000", "back": "000000", "outline_width": 2, "box": False},
    "studio": {"label": "Studio", "description": "Refined captions in a soft glass panel", "primary": "FFFFFF", "outline": "101828", "back": "101828", "outline_width": 0, "box": True},
    "creator": {"label": "Creator", "description": "High-contrast social captions with a highlight", "primary": "FFFFFF", "outline": "111111", "back": "111111", "outline_width": 3, "box": False},
    "neon": {"label": "Neon", "description": "Electric colour for energetic content", "primary": "6EE7FF", "outline": "08121C", "back": "08121C", "outline_width": 3, "box": False},
    "minimal": {"label": "Minimal", "description": "Quiet, editorial captions with no heavy treatment", "primary": "FFFFFF", "outline": "101010", "back": "101010", "outline_width": 1, "box": False},
}

CAPTION_ANIMATIONS = {
    "fade": {"label": "Soft Fade", "description": "A subtle professional dissolve"},
    "pop": {"label": "Pop In", "description": "A crisp scale-in for short-form video"},
    "rise": {"label": "Rise", "description": "Captions glide gently into place"},
    "none": {"label": "None", "description": "Static captions, ideal for long-form"},
}

CAPTION_FONTS = {
    "Inter": {"label": "Inter", "family": "Inter"},
    "Montserrat": {"label": "Montserrat", "family": "Montserrat"},
    "Poppins": {"label": "Poppins", "family": "Poppins"},
    "Noto Sans": {"label": "Noto Sans", "family": "Noto Sans"},
    "Noto Sans Telugu": {"label": "Noto Sans Telugu", "family": "Noto Sans Telugu"},
}

CAPTION_SIZES = {
    "small": {"label": "Small", "scale": 0.82},
    "medium": {"label": "Medium", "scale": 1.0},
    "large": {"label": "Large", "scale": 1.22},
    "xlarge": {"label": "Extra Large", "scale": 1.45},
}
