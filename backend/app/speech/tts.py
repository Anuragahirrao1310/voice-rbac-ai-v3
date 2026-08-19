import os
import time
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq


# ============================================================
# LOAD PROJECT .ENV
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[3]
ENV_FILE = BASE_DIR / ".env"

load_dotenv(ENV_FILE)


# ============================================================
# GROQ TEXT TO SPEECH
# ============================================================

class TextToSpeech:

    def __init__(
        self,
        model="canopylabs/orpheus-v1-english",
        voice="troy",
    ):

        print("")
        print("=" * 60)
        print("GROQ TTS INITIALIZATION")
        print("=" * 60)

        # ----------------------------------------------------
        # API KEY
        # ----------------------------------------------------

        api_key = os.getenv("GROQ_API_KEY")

        if not api_key:
            raise RuntimeError(
                "GROQ_API_KEY is not set in the .env file."
            )

        # ----------------------------------------------------
        # Groq client
        # ----------------------------------------------------

        self.client = Groq(
            api_key=api_key
        )

        # ----------------------------------------------------
        # TTS configuration
        # ----------------------------------------------------

        self.model = model
        self.voice = voice

        print(
            f"[TTS] Model: {self.model}"
        )

        print(
            f"[TTS] Voice: {self.voice}"
        )

        print(
            f"[TTS] .env found: "
            f"{ENV_FILE.exists()}"
        )

        print(
            "[TTS] Groq TTS ready."
        )

        print("=" * 60)


    # ========================================================
    # SYNTHESIZE
    # ========================================================

    def synthesize(
        self,
        text,
        output_path=None,
    ):

        total_start = time.perf_counter()

        print("")
        print("=" * 60)
        print("GROQ TTS")
        print("=" * 60)

        # ----------------------------------------------------
        # Validate input
        # ----------------------------------------------------

        if not text or not text.strip():

            raise ValueError(
                "Text cannot be empty."
            )

        text = text.strip()

        print(
            f"[TTS] Text length: "
            f"{len(text)} characters"
        )

        # ----------------------------------------------------
        # Groq Orpheus currently accepts max 200 characters
        # per request according to the Groq documentation.
        # ----------------------------------------------------

        if len(text) > 200:

            print(
                "[TTS] Text exceeds 200 characters."
            )

            raise ValueError(
                "Groq Orpheus TTS supports a maximum "
                "of 200 characters per request."
            )

        # ----------------------------------------------------
        # Output path
        # ----------------------------------------------------

        path_start = time.perf_counter()

        if output_path is None:

            output_path = os.path.join(
                str(BASE_DIR),
                "voice_response.wav",
            )

        output_path = os.path.abspath(
            output_path
        )

        output_dir = os.path.dirname(
            output_path
        )

        if output_dir:

            os.makedirs(
                output_dir,
                exist_ok=True,
            )

        path_time = (
            time.perf_counter()
            - path_start
        )

        print(
            f"[PERF] TTS output path: "
            f"{path_time:.4f}s"
        )

        # ----------------------------------------------------
        # Groq TTS generation
        # ----------------------------------------------------

        synthesis_start = time.perf_counter()

        try:

            response = self.client.audio.speech.create(
                model=self.model,
                voice=self.voice,
                input=text,
                response_format="wav",
            )

            response.write_to_file(
                output_path
            )

        except Exception as exc:

            synthesis_time = (
                time.perf_counter()
                - synthesis_start
            )

            print(
                f"[PERF] Groq TTS: "
                f"{synthesis_time:.2f}s"
            )

            print(
                "[TTS] Groq TTS error:",
                type(exc).__name__,
            )

            print(
                "[TTS] Error details:",
                str(exc),
            )

            print("=" * 60)

            raise RuntimeError(
                f"Groq TTS synthesis failed: {exc}"
            ) from exc

        # ----------------------------------------------------
        # Synthesis timing
        # ----------------------------------------------------

        synthesis_time = (
            time.perf_counter()
            - synthesis_start
        )

        print(
            f"[PERF] Groq TTS synthesis: "
            f"{synthesis_time:.2f}s"
        )

        # ----------------------------------------------------
        # Verify output
        # ----------------------------------------------------

        file_start = time.perf_counter()

        if not os.path.exists(output_path):

            raise RuntimeError(
                "Groq TTS completed but the WAV "
                "file was not created."
            )

        file_size = os.path.getsize(
            output_path
        )

        file_time = (
            time.perf_counter()
            - file_start
        )

        print(
            f"[PERF] TTS output verification: "
            f"{file_time:.4f}s"
        )

        print(
            f"[TTS] Output size: "
            f"{file_size:,} bytes"
        )

        # ----------------------------------------------------
        # Total
        # ----------------------------------------------------

        total_time = (
            time.perf_counter()
            - total_start
        )

        print("")
        print("=" * 60)
        print("GROQ TTS PERFORMANCE")
        print("=" * 60)

        print(
            f"Output path       : "
            f"{path_time:.4f}s"
        )

        print(
            f"Groq synthesis    : "
            f"{synthesis_time:.2f}s"
        )

        print(
            f"File verification : "
            f"{file_time:.4f}s"
        )

        print("-" * 60)

        print(
            f"TTS TOTAL         : "
            f"{total_time:.2f}s"
        )

        print("=" * 60)

        return output_path