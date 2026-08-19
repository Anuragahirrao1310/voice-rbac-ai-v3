from faster_whisper import WhisperModel


class SpeechToText:

    def __init__(self, model_size="base"):
        print("Loading Whisper model...")

        self.model = WhisperModel(
            model_size,
            device="cpu",
            compute_type="int8",
        )

        print("Whisper model loaded.")

    def transcribe(self, audio_file):

        segments, info = self.model.transcribe(
            audio_file,
            language="en",
            beam_size=5,
        )

        text = " ".join(
            segment.text.strip()
            for segment in segments
        )

        return text.strip()