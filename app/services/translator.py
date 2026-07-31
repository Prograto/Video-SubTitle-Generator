"""
Translation service — uses facebook/nllb-200-distilled-600M
exactly as in the notebook. Lazy-loads and caches the model.
"""

import logging
import threading
from pathlib import Path
from typing import List, Dict, Optional, Callable

from app.core.config import settings, LANG_CODES, MODELS_DIR

logger = logging.getLogger(__name__)

_tokenizer = None
_trans_model = None
_trans_lock = threading.Lock()


def _resolve_nllb_model() -> str:
    if settings.NLLB_MODEL_PATH:
        explicit = Path(settings.NLLB_MODEL_PATH)
        if explicit.exists():
            return str(explicit)

    local_dir = MODELS_DIR / Path(settings.NLLB_MODEL).name
    if local_dir.exists():
        return str(local_dir)

    return settings.NLLB_MODEL


def _get_translation_model():
    global _tokenizer, _trans_model
    if _tokenizer is not None:
        return _tokenizer, _trans_model

    with _trans_lock:
        if _tokenizer is not None:
            return _tokenizer, _trans_model

        model_id = _resolve_nllb_model()
        logger.info(f"Loading NLLB translation model '{model_id}'…")
        from transformers import AutoTokenizer, AutoModelForSeq2SeqLM

        _tokenizer = AutoTokenizer.from_pretrained(model_id)
        _trans_model = AutoModelForSeq2SeqLM.from_pretrained(model_id)
        logger.info("Translation model loaded ✓")

    return _tokenizer, _trans_model


def _translate_text(text: str, source_lang_code: str, target_lang_code: str) -> str:
    """Translate a single text string. Replicates notebook translate() function."""
    tokenizer, model = _get_translation_model()

    tokenizer.src_lang = source_lang_code
    encoded = tokenizer(text, return_tensors="pt", truncation=True, max_length=512)

    generated = model.generate(
        **encoded,
        forced_bos_token_id=tokenizer.convert_tokens_to_ids(target_lang_code),
        max_length=512,
        num_beams=4,
    )

    return tokenizer.batch_decode(generated, skip_special_tokens=True)[0]


def translate_segments(
    segments: List[Dict],
    source_lang: str,
    target_lang: str,
    progress_callback: Optional[Callable[[int, str], None]] = None,
) -> List[Dict]:
    """
    Translate all segment texts from source_lang to target_lang.
    Returns a new list of segments with translated text (timestamps preserved).

    source_lang / target_lang: human names matching LANG_CODES keys
    e.g. "Telugu", "English"
    """
    src_code = LANG_CODES.get(source_lang)
    tgt_code = LANG_CODES.get(target_lang)

    if not src_code or not tgt_code:
        raise ValueError(
            f"Unsupported language pair: {source_lang} → {target_lang}. "
            f"Supported: {list(LANG_CODES.keys())}"
        )

    logger.info(f"Translating {len(segments)} segments: {source_lang} → {target_lang}")

    translated = []
    total = len(segments)

    for i, seg in enumerate(segments):
        translated_text = _translate_text(seg["text"], src_code, tgt_code)
        translated.append({
            "start": seg["start"],
            "end":   seg["end"],
            "text":  translated_text,
        })
        if progress_callback and total > 0:
            pct = 40 + int((i + 1) / total * 40)   # maps 40→80
            progress_callback(pct, f"Translating segment {i+1}/{total}…")

    logger.info("Translation complete ✓")
    return translated
