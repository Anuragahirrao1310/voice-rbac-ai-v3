import os
import subprocess
import tempfile


class TextToSpeech:

    def __init__(
        self,
        model_path="en_US-lessac-medium.onnx",
    ):
        self.model_path = os.path.abspath(model_path)

        if not os.path.exists(self.model_path):
            raise FileNotFoundError(
                f"Piper model not found: {self.model_path}"
            )

    def synthesize(
        self,
        text,
        output_path=None,
    ):
        if not text or not text.strip():
            raise ValueError("Text cannot be empty")

        if output_path is None:
            output_path = os.path.join(
                tempfile.gettempdir(),
                "voice_rbac_response.wav",
            )

        command = [
            "piper",
            "--model",
            self.model_path,
            "--output_file",
            output_path,
        ]

        # Use UTF-8 for Piper input.
        process = subprocess.run(
            command,
            input=text.encode("utf-8"),
            capture_output=True,
            check=False,
        )

        if process.returncode != 0:
            stderr = process.stderr.decode(
                "utf-8",
                errors="replace",
            )

            raise RuntimeError(
                f"Piper TTS failed:\n{stderr}"
            )

        return output_path