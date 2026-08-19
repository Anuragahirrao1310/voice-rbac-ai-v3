import os
import time
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq


# ============================================================
# LOAD PROJECT .ENV
# ============================================================

# stt.py
#   ↓
# app/
#   ↓
# backend/
#   ↓
# voice-rbac-ai-v3/
#   ↓
# .env

BASE_DIR = Path(__file__).resolve().parents[3]
ENV_FILE = BASE_DIR / ".env"

load_dotenv(ENV_FILE)


# ============================================================
# SPEECH TO TEXT
# ============================================================

class SpeechToText:

    def __init__(self):

        print("")
        print("=" * 60)
        print("GROQ SPEECH-TO-TEXT INITIALIZATION")
        print("=" * 60)

        # ----------------------------------------------------
        # Get API key from .env
        # ----------------------------------------------------

        api_key = os.getenv("GROQ_API_KEY")

        if not api_key:

            print("[STT] ERROR: GROQ_API_KEY not found")
            print(
                f"[STT] Looking for .env at: "
                f"{ENV_FILE}"
            )

            raise RuntimeError(
                "GROQ_API_KEY is not set in the .env file."
            )

        # ----------------------------------------------------
        # Create Groq client
        # ----------------------------------------------------

        self.client = Groq(
            api_key=api_key
        )

        # ----------------------------------------------------
        # Groq Whisper model
        # ----------------------------------------------------

        self.model = "whisper-large-v3-turbo"

        print(
            f"[STT] Model: {self.model}"
        )

        print(
            f"[STT] .env found: "
            f"{ENV_FILE.exists()}"
        )

        print(
            "[STT] Groq client initialized."
        )

        print("=" * 60)


    # ========================================================
    # TRANSCRIBE AUDIO
    # ========================================================

    def transcribe(self, audio_file):

        start = time.perf_counter()

        print("")
        print("=" * 60)
        print("GROQ SPEECH TO TEXT")
        print("=" * 60)

        # ----------------------------------------------------
        # Validate audio file
        # ----------------------------------------------------

        if not os.path.exists(audio_file):

            raise FileNotFoundError(
                f"Audio file not found: {audio_file}"
            )

        print(
            f"[STT] Audio file: {audio_file}"
        )

        # ----------------------------------------------------
        # Send audio to Groq Whisper
        # ----------------------------------------------------

        try:

            with open(
                audio_file,
                "rb"
            ) as file:

                transcription = (
                    self.client.audio.transcriptions.create(
                        file=file,
                        model=self.model,
                        language="en",
                    )
                )

            # ------------------------------------------------
            # Extract transcription
            # ------------------------------------------------

            text = transcription.text.strip()

        except Exception as exc:

            elapsed = (
                time.perf_counter()
                - start
            )

            print(
                f"[PERF] Groq STT: "
                f"{elapsed:.2f}s"
            )

            print(
                "[STT] Groq transcription error:",
                type(exc).__name__,
            )

            print(
                "[STT] Error details:",
                str(exc),
            )

            print("=" * 60)

            raise

        # ----------------------------------------------------
        # Performance
        # ----------------------------------------------------

        elapsed = (
            time.perf_counter()
            - start
        )

        print(
            f"[STT] Transcription: {text}"
        )

        print(
            f"[PERF] Groq STT: "
            f"{elapsed:.2f}s"
        )

        print("=" * 60)

        return text