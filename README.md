# 🎬 Video Captioner — Automatic Subtitle Generator

Production-ready FastAPI application for automatic video captioning with multi-language support.
Built from the Colab notebook workflow using **Whisper large-v3-turbo** + **NLLB-200** translation.

---

## Features

| Feature | Details |
|---|---|
| **4 caption modes** | Telugu↔English in both directions |
| **ASR engine** | faster-whisper `large-v3-turbo`, VAD filtering, beam=10 |
| **Translation** | `facebook/nllb-200-distilled-600M` neural MT |
| **Optional proofreading** | Gemini proofreading for Telugu ASR errors |
| **Output formats** | SRT · VTT · burned-in MP4 |
| **Video quality** | H.264 CRF 18, audio stream copied unchanged |
| **Modern UI** | Dark-theme drag-and-drop interface with live progress |
| **REST API** | Full OpenAPI docs at `/api/docs` |

---

## Architecture

```
video_captioner/
├── app/
│   ├── main.py                  # FastAPI app, middleware, routing
│   ├── core/
│   │   ├── config.py            # All settings (env-var overrideable)
│   │   └── task_manager.py      # In-memory job tracker
│   ├── api/
│   │   ├── video_routes.py      # POST /upload, GET /download
│   │   └── status_routes.py     # GET /jobs/{id}
│   └── services/
│       ├── pipeline.py          # Orchestrates all steps in background thread
│       ├── audio_extractor.py   # ffmpeg → 16 kHz mono WAV
│       ├── transcriber.py       # faster-whisper (lazy model cache)
│       ├── proofreader.py       # Gemini Telugu correction (optional)
│       ├── translator.py        # NLLB-200 (lazy model cache)
│       ├── subtitle_writer.py   # SRT + VTT writer
│       └── video_renderer.py    # ffmpeg subtitle burn-in
├── static/
│   ├── css/style.css
│   └── js/app.js
├── templates/index.html
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── run.py
```

---

## Quick Start

### Option A — Local (GPU recommended)

```bash
# 1. Clone / unzip the project
cd video_captioner

# 2. Create virtual environment
python -m venv venv && source venv/bin/activate

# 3. Install system dependency
# Ubuntu/Debian:
sudo apt install ffmpeg

# 4. Install Python deps
pip install -r requirements.txt

# 5. Configure (optional)
cp .env.example .env
# Edit .env to set GOOGLE_API_KEY etc.

# 6. Run
python run.py
# → http://localhost:8000
```

### Option B — Docker (with NVIDIA GPU)

```bash
cp .env.example .env
# Fill in GOOGLE_API_KEY if desired
docker-compose up --build
# → http://localhost:8000
```

### CPU-Only Mode

Edit `.env`:
```
WHISPER_DEVICE=cpu
WHISPER_COMPUTE_TYPE=int8
WHISPER_MODEL=medium        # smaller model for speed
```
> ⚠️ CPU mode is significantly slower. A 5-minute video may take 10–20 min on CPU.

---

## Caption Modes

| Mode ID | Speech | Captions |
|---------|--------|----------|
| `te_to_en` | Telugu | English |
| `te_to_te` | Telugu | Telugu  |
| `en_to_en` | English | English |
| `en_to_te` | English | Telugu  |

---

## API Reference

### Upload & process a video
```
POST /api/v1/upload
Content-Type: multipart/form-data

Fields:
  file         — video file (MP4, MKV, AVI, MOV, WEBM, up to 2 GB)
  caption_mode — one of: te_to_en | te_to_te | en_to_en | en_to_te

Response:
  {
    "job_id": "uuid",
    "status": "queued",
    "filename": "...",
    "caption_mode": "te_to_en",
    "size_mb": 42.3
  }
```

### Poll job status
```
GET /api/v1/jobs/{job_id}

Response:
  {
    "id": "uuid",
    "status": "transcribing",          # queued|extracting_audio|transcribing|correcting|translating|rendering_video|completed|failed
    "progress": 45,                     # 0-100
    "message": "Transcribing...",
    "srt_path": null,                   # set when completed
    "vtt_path": null,
    "video_path": null,
    "preview_segments": [...],
    "error": null
  }
```

### Download outputs
```
GET /api/v1/download/{job_id}/video    → MP4 with burned-in captions
GET /api/v1/download/{job_id}/srt     → SRT subtitle file
GET /api/v1/download/{job_id}/vtt     → WebVTT subtitle file
```

### Interactive docs
```
http://localhost:8000/api/docs         (Swagger UI)
http://localhost:8000/api/redoc        (ReDoc)
```

---

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `WHISPER_MODEL` | `large-v3-turbo` | Whisper model size |
| `WHISPER_DEVICE` | `cuda` | `cuda` or `cpu` |
| `WHISPER_COMPUTE_TYPE` | `float16` | `float16`, `int8`, `float32` |
| `NLLB_MODEL` | `facebook/nllb-200-distilled-600M` | Translation model |
| `GOOGLE_API_KEY` | _(empty)_ | Gemini API key for proofreading |
| `MAX_UPLOAD_SIZE_MB` | `2000` | Maximum video upload size |
| `MAX_CONCURRENT_JOBS` | `2` | Concurrent processing jobs |
| `JOB_TIMEOUT_SECONDS` | `7200` | Per-job timeout (2 hours) |

---

## Notebook → Production Mapping

| Notebook cell | Production component |
|---|---|
| `ffmpeg audio extraction` | `services/audio_extractor.py` |
| `WhisperModel(large-v3-turbo, cuda, float16)` | `services/transcriber.py` |
| `model.transcribe(beam_size=10, best_of=10, vad_filter=True)` | `services/transcriber.py` |
| `format_timestamp()` + SRT writing | `services/subtitle_writer.py` |
| Gemini Telugu proofreading prompt | `services/proofreader.py` |
| `facebook/nllb-200-distilled-600M` translation | `services/translator.py` |
| `translate()` function with NLLB | `services/translator.py` |
| Video output (ffmpeg) | `services/video_renderer.py` |

---

## Notes

- **Models are lazy-loaded** on the first request and cached in memory for subsequent jobs.
- The **Gemini proofreading step** only runs for Telugu speech and only if `GOOGLE_API_KEY` is set.
- Intermediate audio files are auto-deleted after processing. Only the final MP4, SRT, and VTT are retained.
- For production multi-process deployment, swap `task_manager.py`'s in-memory store for Redis.
