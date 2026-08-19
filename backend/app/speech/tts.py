import os
import time
import wave

from piper import PiperVoice


class TextToSpeech:

    def __init__(
        self,
        model_path="en_US-lessac-medium.onnx",
    ):
        start = time.perf_counter()

        self.model_path = os.path.abspath(model_path)

        if not os.path.exists(self.model_path):
            raise FileNotFoundError(
                f"Piper model not found: {self.model_path}"
            )

        print("")
        print("=" * 60)
        print("PIPER TTS INITIALIZATION")
        print("=" * 60)

        print(
            f"[TTS] Loading model: "
            f"{self.model_path}"
        )

        # =====================================================
        # LOAD PIPER MODEL ONCE
        # =====================================================

        self.voice = PiperVoice.load(
            self.model_path
        )

        load_time = (
            time.perf_counter() - start
        )

        print(
            f"[PERF] Piper model load: "
            f"{load_time:.2f}s"
        )

        print(
            "[TTS] Piper model loaded and ready."
        )

        print("=" * 60)

    def synthesize(
        self,
        text,
        output_path=None,
    ):

        total_start = time.perf_counter()

        print("")
        print("=" * 60)
        print("PIPER TTS")
        print("=" * 60)

        # =====================================================
        # 1. INPUT VALIDATION
        # =====================================================

        input_start = time.perf_counter()

        if not text or not text.strip():
            raise ValueError(
                "Text cannot be empty."
            )

        text = text.strip()

        input_time = (
            time.perf_counter()
            - input_start
        )

        print(
            f"[PERF] TTS input preparation: "
            f"{input_time:.4f}s"
        )

        print(
            f"[TTS] Text length: "
            f"{len(text)} characters"
        )

        # =====================================================
        # 2. OUTPUT PATH
        # =====================================================

        path_start = time.perf_counter()

        if output_path is None:
            output_path = os.path.join(
                os.path.dirname(
                    self.model_path
                ),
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

        # =====================================================
        # 3. PIPER SYNTHESIS
        # =====================================================

        synthesis_start = time.perf_counter()

        try:

            with wave.open(
                output_path,
                "wb",
            ) as wav_file:

                self.voice.synthesize_wav(
                    text,
                    wav_file,
                )

        except Exception as exc:

            synthesis_time = (
                time.perf_counter()
                - synthesis_start
            )

            print(
                f"[PERF] Piper synthesis: "
                f"{synthesis_time:.2f}s"
            )

            print(
                "[TTS] Synthesis error:",
                type(exc).__name__,
            )

            print(
                "[TTS] Error details:",
                str(exc),
            )

            raise RuntimeError(
                f"Piper TTS synthesis failed: "
                f"{exc}"
            ) from exc

        synthesis_time = (
            time.perf_counter()
            - synthesis_start
        )

        print(
            f"[PERF] Piper synthesis: "
            f"{synthesis_time:.2f}s"
        )

        # =====================================================
        # 4. VERIFY OUTPUT
        # =====================================================

        file_start = time.perf_counter()

        if not os.path.exists(output_path):
            raise RuntimeError(
                "Piper completed but the WAV "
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

        # =====================================================
        # 5. TOTAL PERFORMANCE
        # =====================================================

        total_time = (
            time.perf_counter()
            - total_start
        )

        print("")
        print("=" * 60)
        print("PIPER TTS PERFORMANCE")
        print("=" * 60)

        print(
            f"Input preparation : "
            f"{input_time:.4f}s"
        )

        print(
            f"Output path       : "
            f"{path_time:.4f}s"
        )

        print(
            f"Piper synthesis   : "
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