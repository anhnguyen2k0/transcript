from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
from urllib.parse import urlparse

from services.youtube import download_audio
from services.audio import download_audio_url
from services.whisper import transcribe_audio

import tempfile
import logging
import uuid
import requests

app = FastAPI()

# ==============================
# CORS
# ==============================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==============================
# REQUEST MODELS
# ==============================

class TranscribeRequest(BaseModel):
    url: str


class TranscribeAudioRequest(BaseModel):
    url: str
    title: Optional[str] = None


# ==============================
# TRANSCRIBE YOUTUBE
# ==============================

@app.post("/transcribe")
def transcribe(body: TranscribeRequest):

    parsed = urlparse(body.url)

    if (
        parsed.scheme != "https"
        or parsed.hostname not in [
            "youtube.com",
            "www.youtube.com",
            "m.youtube.com",
            "youtu.be"
        ]
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid YouTube URL"
        )

    try:

        with tempfile.TemporaryDirectory() as folder:

            video = download_audio(body.url, folder)

            sentences = transcribe_audio(
                video["audio_path"]
            )

            return {
                "success": True,
                "video_id": video["video_id"],
                "title": video["title"],
                "duration": video["duration"],
                "language": "en",
                "sentences": sentences
            }

    except Exception:

        logging.exception("Transcription failed")

        raise HTTPException(
            status_code=500,
            detail="Transcription failed"
        )


# ==============================
# TRANSCRIBE AUDIO URL
# ==============================

@app.post("/transcribe-audio")
def transcribe_audio_api(body: TranscribeAudioRequest):

    try:

        with tempfile.TemporaryDirectory() as folder:

            print(
                "[Audio] Start downloading...",
                flush=True
            )

            audio = download_audio_url(
                body.url,
                folder
            )

            print(
                "[Audio] Download completed",
                flush=True
            )

            sentences = transcribe_audio(
                audio["audio_path"]
            )

            duration = max(
                (
                    item["end_ms"]
                    for item in sentences
                ),
                default=0
            ) / 1000

            print(
                f"[Audio] Completed: {len(sentences)} sentences",
                flush=True
            )

            return {
                "success": True,
                "id": str(uuid.uuid4()),
                "type": "audio",
                "audio_url": body.url,
                "title": body.title or audio["title"],
                "duration": duration,
                "language": "en",
                "sentences": sentences
            }

    except ValueError as e:

        logging.warning("Invalid audio: %s", e)

        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except requests.RequestException:

        logging.exception("Audio download failed")

        raise HTTPException(
            status_code=502,
            detail="Failed to download audio"
        )

    except Exception:

        logging.exception("Audio transcription failed")

        raise HTTPException(
            status_code=500,
            detail="Audio transcription failed"
        )