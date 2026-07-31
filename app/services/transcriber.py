"""
Transcription service — wraps faster-whisper with lazy model loading.
Replicates the exact WhisperModel parameters from the notebook.
"""

import logging
import threading
import re
from pathlib import Path
from typing import List, Dict, Callable, Optional


def _split_segments_by_sentence(segments: List[Dict]) -> List[Dict]:
    """
    Split long transcription segments into smaller, sentence-level or phrase-level
    chunks so they appear sequentially and match the subject's speaking timing.
    """
    new_segments = []
    for seg in segments:
        text = seg["text"].strip()
        start = seg["start"]
        end = seg["end"]
        duration = end - start
        meta = {
            "confidence": seg.get("confidence"),
            "avg_logprob": seg.get("avg_logprob"),
            "no_speech_prob": seg.get("no_speech_prob"),
            "compression_ratio": seg.get("compression_ratio"),
        }

        if not text or duration <= 1.5:
            new_segments.append(seg)
            continue

        # Split on sentence endings: . ? ! or Telugu । (danda)
        parts = re.split(r'([.!?।]+)', text)
        sentences = []
        i = 0
        while i < len(parts):
            s = parts[i].strip()
            if i + 1 < len(parts):
                s += parts[i+1]
                i += 1
            if s:
                sentences.append(s)
            i += 1

        # Fallback to splitting by commas if no sentence endings and it is long
        if len(sentences) <= 1:
            words = text.split()
            if len(words) > 6 or duration > 4.0:
                parts = re.split(r'([,，;；]+)', text)
                commas = []
                i = 0
                while i < len(parts):
                    s = parts[i].strip()
                    if i + 1 < len(parts):
                        s += parts[i+1]
                        i += 1
                    if s:
                        commas.append(s)
                    i += 1
                sentences = commas

        # If a single sentence/clause is still too long, split by word count
        final_chunks = []
        for sentence in sentences:
            words = sentence.split()
            if len(words) > 6:
                chunk_words = []
                for w in words:
                    chunk_words.append(w)
                    if len(chunk_words) >= 5:
                        final_chunks.append(" ".join(chunk_words))
                        chunk_words = []
                if chunk_words:
                    final_chunks.append(" ".join(chunk_words))
            else:
                final_chunks.append(sentence)

        if len(final_chunks) <= 1:
            new_segments.append(seg)
        else:
            word_list = seg.get("words", [])
            if word_list:
                word_idx = 0
                for chunk in final_chunks:
                    chunk_words = chunk.split()
                    if not chunk_words:
                        continue
                    first_word_time = start
                    last_word_time = end
                    
                    if word_idx < len(word_list):
                        first_word_time = word_list[word_idx]["start"]
                    
                    matched_count = 0
                    while word_idx < len(word_list) and matched_count < len(chunk_words):
                        last_word_time = word_list[word_idx]["end"]
                        word_idx += 1
                        matched_count += 1
                    
                    chunk_text = chunk.strip()
                    if chunk_text:
                        new_segments.append({
                            "start": round(first_word_time, 3),
                            "end":   round(last_word_time, 3),
                            "text":  chunk_text,
                            **meta,
                        })
                continue

            total_chars = sum(len(c) for c in final_chunks)
            current_start = start
            for chunk in final_chunks:
                chunk_len = len(chunk)
                if total_chars > 0:
                    chunk_dur = duration * (chunk_len / total_chars)
                else:
                    chunk_dur = duration / len(final_chunks)

                chunk_end = current_start + chunk_dur
                chunk_text = chunk.strip()
                if chunk_text:
                    new_segments.append({
                        "start": round(current_start, 3),
                        "end":   round(chunk_end, 3),
                        "text":  chunk_text,
                        **meta,
                    })
                current_start = chunk_end

    return new_segments


def _assign_speaker_turns(segments: List[Dict], gap_threshold: float = 1.2) -> List[Dict]:
    """
    Heuristic speaker separation:
    start a new speaker turn after longer pauses or clearly separated phrases.
    This is not true diarization, but it improves readability for dialogue-heavy clips.
    """
    if not segments:
        return segments

    speaker_ids = ["Speaker 1", "Speaker 2"]
    speaker_index = 0
    previous_end = None
    for seg in segments:
        if previous_end is None:
            seg["speaker"] = speaker_ids[speaker_index]
        else:
            gap = seg["start"] - previous_end
            if gap >= gap_threshold:
                speaker_index = 1 - speaker_index
            seg["speaker"] = speaker_ids[speaker_index]
        previous_end = seg["end"]
    return segments


def _segment_confidence(avg_logprob: float, no_speech_prob: float, compression_ratio: float) -> int:
    """
    Convert Whisper quality signals into a simple 0-100 confidence score.
    This is heuristic, but it helps surface difficult clips to the UI.
    """
    score = 72.0
    score += max(-2.5, min(0.0, avg_logprob)) * 18.0
    score -= max(0.0, min(1.0, no_speech_prob)) * 15.0
    if compression_ratio > settings.WHISPER_COMPRESSION_RATIO_THRESHOLD:
        score -= (compression_ratio - settings.WHISPER_COMPRESSION_RATIO_THRESHOLD) * 18.0
    return max(0, min(100, int(round(score))))


def _segment_from_result(seg) -> Dict:
    avg_logprob = getattr(seg, "avg_logprob", 0.0)
    no_speech_prob = getattr(seg, "no_speech_prob", 0.0)
    compression_ratio = getattr(seg, "compression_ratio", 0.0)
    words = [
        {
            "word": w.word,
            "start": w.start,
            "end": w.end,
        }
        for w in seg.words
    ] if getattr(seg, "words", None) else []
    return {
        "start": seg.start,
        "end": seg.end,
        "text": seg.text.strip(),
        "avg_logprob": avg_logprob,
        "no_speech_prob": no_speech_prob,
        "compression_ratio": compression_ratio,
        "confidence": _segment_confidence(avg_logprob, no_speech_prob, compression_ratio),
        "words": words,
    }


def _transcribe_clip(
    model,
    audio_path: str,
    start: float,
    end: float,
    whisper_lang: Optional[str],
    multilingual: bool,
) -> List[Dict]:
    clip_start = max(0.0, start - 0.35)
    clip_end = max(clip_start + 0.5, end + 0.35)
    segments_gen, _ = model.transcribe(
        audio_path,
        language=whisper_lang,
        beam_size=settings.WHISPER_BEAM_SIZE,
        best_of=settings.WHISPER_BEST_OF,
        vad_filter=False,
        condition_on_previous_text=False,
        temperature=settings.WHISPER_TEMPERATURES,
        word_timestamps=settings.WHISPER_WORD_TIMESTAMPS,
        chunk_length=min(settings.WHISPER_CHUNK_LENGTH, max(10, int(clip_end - clip_start) + 2)),
        compression_ratio_threshold=settings.WHISPER_COMPRESSION_RATIO_THRESHOLD,
        log_prob_threshold=settings.WHISPER_LOG_PROB_THRESHOLD,
        no_speech_threshold=settings.WHISPER_NO_SPEECH_THRESHOLD,
        multilingual=multilingual,
        clip_timestamps=[{"start": clip_start, "end": clip_end}],
    )
    return [_segment_from_result(seg) for seg in segments_gen]


from app.core.config import settings, WHISPER_LANG_MAP, MODELS_DIR

logger = logging.getLogger(__name__)

# Module-level model cache — loaded once, reused across requests
_model = None
_model_lock = threading.Lock()


def _resolve_whisper_model() -> str:
    if settings.WHISPER_MODEL_PATH:
        explicit = Path(settings.WHISPER_MODEL_PATH)
        if explicit.exists():
            return str(explicit)

    local_dir = MODELS_DIR / settings.WHISPER_MODEL
    if local_dir.exists():
        return str(local_dir)

    return settings.WHISPER_MODEL


def _get_model():
    global _model
    if _model is not None:
        return _model

    with _model_lock:
        if _model is not None:
            return _model

        logger.info(
            f"Loading Whisper model '{_resolve_whisper_model()}' "
            f"on {settings.WHISPER_DEVICE} ({settings.WHISPER_COMPUTE_TYPE})…"
        )
        if settings.HF_TOKEN:
            try:
                from huggingface_hub import login
                login(token=settings.HF_TOKEN)
                logger.info("Logged into Hugging Face Hub successfully.")
            except Exception as e:
                logger.warning(f"Failed to log into Hugging Face Hub: {e}")

        from faster_whisper import WhisperModel

        try:
            _model = WhisperModel(
                _resolve_whisper_model(),
                device=settings.WHISPER_DEVICE,
                compute_type=settings.WHISPER_COMPUTE_TYPE,
            )

        except Exception as e:
            logger.warning(
                f"Failed to load Whisper on {settings.WHISPER_DEVICE} ({settings.WHISPER_COMPUTE_TYPE}): {e}. "
                "Falling back to CPU (int8)..."
            )
            _model = WhisperModel(
                _resolve_whisper_model(),
                device="cpu",
                compute_type="int8",
            )
        logger.info("Whisper model loaded ✓")
    return _model


def transcribe(
    audio_path: str,
    speech_lang: str,
    progress_callback: Optional[Callable[[int, str], None]] = None,
) -> List[Dict]:
    """
    Transcribe audio_path and return a list of segments:
        [{"start": float, "end": float, "text": str}, ...]

    speech_lang: "Telugu" | "English" | "Auto"
    progress_callback(pct, message): called periodically with 0-100 progress
    """
    auto_language = speech_lang == "Auto"
    whisper_lang = None if auto_language else WHISPER_LANG_MAP.get(speech_lang, "te")
    model = _get_model()

    if progress_callback:
        progress_callback(5, "Transcription started…")

    logger.info(f"Transcribing {audio_path} (lang={whisper_lang})")

    vad_params = {
        "threshold": settings.WHISPER_VAD_THRESHOLD,
        "min_silence_duration_ms": settings.WHISPER_VAD_MIN_SILENCE_DURATION_MS,
        "speech_pad_ms": settings.WHISPER_VAD_SPEECH_PAD_MS,
    }

    segments_gen, info = model.transcribe(
        audio_path,
        language=whisper_lang,
        beam_size=settings.WHISPER_BEAM_SIZE,
        best_of=settings.WHISPER_BEST_OF,
        vad_filter=settings.WHISPER_VAD_FILTER,
        vad_parameters=vad_params,
        condition_on_previous_text=False if auto_language else settings.WHISPER_CONDITION_ON_PREVIOUS_TEXT,
        temperature=settings.WHISPER_TEMPERATURES,
        word_timestamps=settings.WHISPER_WORD_TIMESTAMPS,
        chunk_length=max(12, settings.WHISPER_CHUNK_LENGTH if not auto_language else 12),
        compression_ratio_threshold=settings.WHISPER_COMPRESSION_RATIO_THRESHOLD,
        log_prob_threshold=settings.WHISPER_LOG_PROB_THRESHOLD,
        no_speech_threshold=settings.WHISPER_NO_SPEECH_THRESHOLD,
        multilingual=auto_language,
    )






    # Materialise the generator — faster-whisper streams lazily
    segments = []
    total_duration = info.duration if info.duration else 1  # avoid /0

    logger.info(f"Detected language: {info.language} (probability {info.language_probability:.2f})")
    logger.info(f"Audio Duration: {total_duration:.3f}s")

    for seg in segments_gen:
        logger.info(f"Raw Segment from Whisper: [{seg.start:.3f} --> {seg.end:.3f}] - '{seg.text}'")
        segments.append(_segment_from_result(seg))
        if progress_callback:
            pct = min(int((seg.end / total_duration) * 80) + 5, 85)
            progress_callback(pct, f"Transcribing… {seg.end:.1f}s / {total_duration:.1f}s")

    logger.info(f"Transcription complete: {len(segments)} segments")

    if segments:
        print("\n" + "="*50)
        print("--- LAST SEGMENT ---")
        print(f"Start: {segments[-1]['start']:.3f}s")
        print(f"End: {segments[-1]['end']:.3f}s")
        print(f"Text: {segments[-1]['text']}")
        print(f"Whisper total duration: {total_duration:.3f}s")
        print("="*50 + "\n")


    # Print raw text to console/terminal for debugging as requested
    raw_text = "\n".join(seg["text"] for seg in segments)
    print("\n" + "="*50)
    print("--- RAW TEXT FROM WHISPER (DEBUG CONSOLE) ---")
    print(raw_text)
    print("="*50 + "\n")

    # Retry weak segments on smaller clips so sudden voice/tone changes are handled better.
    repaired = []
    for seg in segments:
        if seg.get("confidence", 100) < 60 and (seg["end"] - seg["start"]) >= 1.2:
            refined = _transcribe_clip(
                model,
                audio_path,
                seg["start"],
                seg["end"],
                whisper_lang,
                auto_language,
            )
            if refined and sum(item["confidence"] for item in refined) >= seg["confidence"]:
                repaired.extend(refined)
                continue
        repaired.append(seg)

    # Split long segments into sentence-level timings for better caption pacing
    segments = _split_segments_by_sentence(repaired)
    segments = _assign_speaker_turns(segments)


    if progress_callback:
        progress_callback(85, f"Transcription done — {len(segments)} segments")

    return segments
