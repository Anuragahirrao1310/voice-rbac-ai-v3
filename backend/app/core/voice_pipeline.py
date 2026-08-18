import os
import tempfile

from app.speaker.recognizer import SpeakerRecognizer
from app.speech.stt import SpeechToText
from app.core.ai_pipeline import AIPipeline
from app.data.company import CompanyData
from app.speech.tts import TextToSpeech


class VoicePipeline:

    def __init__(self):
        print("Initializing Voice Pipeline...")

        self.speaker_recognizer = SpeakerRecognizer()
        self.stt = SpeechToText()
        self.ai_pipeline = AIPipeline()
        self.company_data = CompanyData()
        self.tts = TextToSpeech()

        print("Voice Pipeline ready.")

    def process(self, audio_path):

        # -----------------------------------------
        # 1. Speaker authentication
        # -----------------------------------------

        recognition = self.speaker_recognizer.identify(
            audio_path
        )

        if not recognition["authenticated"]:
            return {
                "success": False,
                "authenticated": False,
                "authorized": False,
                "reason": "Speaker not authenticated",
                "similarity": recognition["similarity"],
            }

        profile = recognition["profile"]

        employee_id = profile["employee_id"]

        # -----------------------------------------
        # 2. Speech to text
        # -----------------------------------------

        text = self.stt.transcribe(
            audio_path
        )

        if not text:
            return {
                "success": False,
                "authenticated": True,
                "authorized": False,
                "employee_id": employee_id,
                "name": profile["name"],
                "role": profile["role"],
                "similarity": recognition["similarity"],
                "reason": "Could not understand the voice command",
            }

        # -----------------------------------------
        # 3. AI + resource detection + RBAC
        # -----------------------------------------

        result = self.ai_pipeline.process(
            employee_id=employee_id,
            user_text=text,
            company_data=self.company_data,
        )

        # -----------------------------------------
        # 4. Add speaker information
        # -----------------------------------------

        result.update(
            {
                "authenticated": True,
                "employee_id": employee_id,
                "name": profile["name"],
                "role": profile["role"],
                "similarity": recognition["similarity"],
                "question": text,
            }
        )

        # -----------------------------------------
        # 5. Handle AI / RBAC failure safely
        # -----------------------------------------

        if not result.get("success"):
            result["audio_response"] = None
            return result

        # -----------------------------------------
        # 6. Generate voice response
        # -----------------------------------------

        response_text = result.get("response")

        if not response_text:
            result["success"] = False
            result["audio_response"] = None
            result["reason"] = "AI did not generate a response"
            return result

        audio_response = self.tts.synthesize(
            response_text
        )

        result["audio_response"] = audio_response

        return result


def process_voice_file(audio_path):

    pipeline = VoicePipeline()

    return pipeline.process(audio_path)