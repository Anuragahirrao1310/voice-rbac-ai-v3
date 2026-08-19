import time

from app.speaker.recognizer import SpeakerRecognizer
from app.speech.stt import SpeechToText
from app.core.ai_pipeline import AIPipeline
from app.data.company import CompanyData
from app.speech.tts import TextToSpeech

from app.database.repositories import log_audit_event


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

        # =====================================================
        # TOTAL PERFORMANCE TIMER
        # =====================================================

        total_start = time.perf_counter()

        print("")
        print("=" * 60)
        print("V3 VOICE PIPELINE")
        print("=" * 60)

        # =====================================================
        # 1. SPEAKER AUTHENTICATION
        # =====================================================

        auth_start = time.perf_counter()

        try:

            recognition = self.speaker_recognizer.identify(
                audio_path
            )

        except FileNotFoundError:

            print(
                "[PERF] Speaker authentication: "
                f"{time.perf_counter() - auth_start:.2f}s"
            )

            log_audit_event(
                event="VOICE_AUTH_FAILED",
                details=(
                    "Audio file was not found during "
                    "speaker authentication"
                ),
            )

            return {
                "success": False,
                "authenticated": False,
                "authorized": False,
                "reason": (
                    "Audio file could not be found. "
                    "Please try again."
                ),
                "similarity": None,
                "audio_response": None,
            }

        except ValueError as error:

            print(
                "[PERF] Speaker authentication: "
                f"{time.perf_counter() - auth_start:.2f}s"
            )

            log_audit_event(
                event="VOICE_AUTH_FAILED",
                details=(
                    "Invalid audio for speaker authentication; "
                    f"error={type(error).__name__}"
                ),
            )

            return {
                "success": False,
                "authenticated": False,
                "authorized": False,
                "reason": (
                    "The audio format could not be processed. "
                    "Please try speaking again."
                ),
                "similarity": None,
                "audio_response": None,
            }

        except Exception as error:

            print(
                "Speaker authentication error:",
                type(error).__name__,
            )

            print(
                "[PERF] Speaker authentication: "
                f"{time.perf_counter() - auth_start:.2f}s"
            )

            log_audit_event(
                event="VOICE_AUTH_ERROR",
                details=(
                    "Unexpected speaker authentication error; "
                    f"error={type(error).__name__}"
                ),
            )

            return {
                "success": False,
                "authenticated": False,
                "authorized": False,
                "reason": (
                    "I couldn't verify your voice right now. "
                    "Please try again."
                ),
                "similarity": None,
                "audio_response": None,
            }

        auth_time = time.perf_counter() - auth_start

        print(
            f"[PERF] Speaker authentication: "
            f"{auth_time:.2f}s"
        )

        # =====================================================
        # 1A. SPEAKER NOT AUTHENTICATED
        # =====================================================

        if not recognition.get("authenticated"):

            similarity = recognition.get(
                "similarity"
            )

            log_audit_event(
                event="VOICE_AUTH_FAILED",
                details=(
                    f"similarity={similarity}"
                ),
            )

            total_time = (
                time.perf_counter() - total_start
            )

            print(
                f"[PERF] TOTAL: {total_time:.2f}s"
            )
            print("=" * 60)

            return {
                "success": False,
                "authenticated": False,
                "authorized": False,
                "reason": "Speaker not authenticated",
                "similarity": similarity,
                "audio_response": None,
            }

        # =====================================================
        # 1B. VALIDATED PROFILE
        # =====================================================

        profile = recognition.get(
            "profile"
        )

        if not profile:

            log_audit_event(
                event="VOICE_AUTH_ERROR",
                details=(
                    "Speaker authenticated but no employee "
                    "profile was returned"
                ),
            )

            return {
                "success": False,
                "authenticated": False,
                "authorized": False,
                "reason": (
                    "Your voice was recognized, but your "
                    "employee profile could not be loaded."
                ),
                "similarity": recognition.get(
                    "similarity"
                ),
                "audio_response": None,
            }

        employee_id = profile.get(
            "employee_id"
        )

        if not employee_id:

            log_audit_event(
                event="VOICE_AUTH_ERROR",
                details=(
                    "Authenticated speaker has no employee ID"
                ),
            )

            return {
                "success": False,
                "authenticated": False,
                "authorized": False,
                "reason": (
                    "Your employee identity could not "
                    "be verified."
                ),
                "similarity": recognition.get(
                    "similarity"
                ),
                "audio_response": None,
            }

        # =====================================================
        # AUTHENTICATION SUCCESS
        # =====================================================

        log_audit_event(
            employee_id=employee_id,
            event="VOICE_AUTHENTICATED",
            details=(
                f"similarity="
                f"{recognition.get('similarity')}"
            ),
        )

        # =====================================================
        # 2. SPEECH TO TEXT
        # =====================================================

        stt_start = time.perf_counter()

        try:

            text = self.stt.transcribe(
                audio_path
            )

        except FileNotFoundError:

            stt_time = (
                time.perf_counter() - stt_start
            )

            print(
                f"[PERF] STT: {stt_time:.2f}s"
            )

            log_audit_event(
                employee_id=employee_id,
                event="STT_FAILED",
                details=(
                    "Audio file was not found during "
                    "speech recognition"
                ),
            )

            return {
                "success": False,
                "authenticated": True,
                "authorized": False,
                "employee_id": employee_id,
                "name": profile.get("name"),
                "role": profile.get("role"),
                "similarity": recognition.get(
                    "similarity"
                ),
                "reason": (
                    "I couldn't access the audio. "
                    "Please try again."
                ),
                "audio_response": None,
            }

        except ValueError as error:

            stt_time = (
                time.perf_counter() - stt_start
            )

            print(
                f"[PERF] STT: {stt_time:.2f}s"
            )

            log_audit_event(
                employee_id=employee_id,
                event="STT_FAILED",
                details=(
                    "Invalid audio during speech recognition; "
                    f"error={type(error).__name__}"
                ),
            )

            return {
                "success": False,
                "authenticated": True,
                "authorized": False,
                "employee_id": employee_id,
                "name": profile.get("name"),
                "role": profile.get("role"),
                "similarity": recognition.get(
                    "similarity"
                ),
                "reason": (
                    "I couldn't process your audio. "
                    "Please try speaking again."
                ),
                "audio_response": None,
            }

        except Exception as error:

            stt_time = (
                time.perf_counter() - stt_start
            )

            print(
                "Speech-to-text error:",
                type(error).__name__,
            )

            print(
                f"[PERF] STT: {stt_time:.2f}s"
            )

            log_audit_event(
                employee_id=employee_id,
                event="STT_FAILED",
                details=(
                    "Unexpected speech recognition error; "
                    f"error={type(error).__name__}"
                ),
            )

            return {
                "success": False,
                "authenticated": True,
                "authorized": False,
                "employee_id": employee_id,
                "name": profile.get("name"),
                "role": profile.get("role"),
                "similarity": recognition.get(
                    "similarity"
                ),
                "reason": (
                    "I couldn't understand what you said. "
                    "Please try again."
                ),
                "audio_response": None,
            }

        stt_time = (
            time.perf_counter() - stt_start
        )

        print(
            f"[PERF] STT: {stt_time:.2f}s"
        )

        # =====================================================
        # 2A. EMPTY TRANSCRIPTION
        # =====================================================

        if not text or not text.strip():

            log_audit_event(
                employee_id=employee_id,
                event="STT_EMPTY",
                details=(
                    "Speech recognition returned empty text"
                ),
            )

            total_time = (
                time.perf_counter() - total_start
            )

            print(
                f"[PERF] TOTAL: {total_time:.2f}s"
            )
            print("=" * 60)

            return {
                "success": False,
                "authenticated": True,
                "authorized": False,
                "employee_id": employee_id,
                "name": profile.get("name"),
                "role": profile.get("role"),
                "similarity": recognition.get(
                    "similarity"
                ),
                "reason": (
                    "I couldn't understand what you said. "
                    "Please try again."
                ),
                "audio_response": None,
            }

        text = text.strip()

        print(
            f"[STT] Transcribed text: {text}"
        )

        # =====================================================
        # 3. AI + RESOURCE DETECTION + RBAC
        # =====================================================

        ai_start = time.perf_counter()

        try:

            result = self.ai_pipeline.process(
                employee_id=employee_id,
                user_text=text,
                company_data=self.company_data,
            )

        except Exception as error:

            ai_time = (
                time.perf_counter() - ai_start
            )

            print(
                f"[PERF] AI pipeline: "
                f"{ai_time:.2f}s"
            )

            print(
                "AI pipeline error:",
                type(error).__name__,
            )

            log_audit_event(
                employee_id=employee_id,
                event="AI_PIPELINE_ERROR",
                details=(
                    "Unexpected AI pipeline error; "
                    f"error={type(error).__name__}"
                ),
            )

            return {
                "success": False,
                "authenticated": True,
                "authorized": False,
                "employee_id": employee_id,
                "name": profile.get("name"),
                "role": profile.get("role"),
                "similarity": recognition.get(
                    "similarity"
                ),
                "question": text,
                "reason": (
                    "Something went wrong while "
                    "processing your request. "
                    "Please try again."
                ),
                "audio_response": None,
            }

        ai_time = (
            time.perf_counter() - ai_start
        )

        print(
            f"[PERF] AI pipeline: "
            f"{ai_time:.2f}s"
        )

        # =====================================================
        # 4. ADD SPEAKER INFORMATION
        # =====================================================

        result.update(
            {
                "authenticated": True,
                "employee_id": employee_id,
                "name": profile.get("name"),
                "role": profile.get("role"),
                "similarity": recognition.get(
                    "similarity"
                ),
                "question": text,
            }
        )

        # =====================================================
        # 5. AI / RBAC FAILURE
        # =====================================================

        if not result.get("success"):

            result["audio_response"] = None

            total_time = (
                time.perf_counter() - total_start
            )

            print(
                f"[PERF] TOTAL: {total_time:.2f}s"
            )
            print("=" * 60)

            return result

        # =====================================================
        # 6. GET AI RESPONSE
        # =====================================================

        response_text = result.get(
            "response"
        )

        if not response_text:

            log_audit_event(
                employee_id=employee_id,
                event="AI_RESPONSE_EMPTY",
                details=(
                    f"resource="
                    f"{result.get('resource')}"
                ),
            )

            result["success"] = False
            result["audio_response"] = None
            result["reason"] = (
                "I couldn't generate a response. "
                "Please try again."
            )

            return result

        # =====================================================
        # 7. TEXT TO SPEECH
        # =====================================================

        tts_start = time.perf_counter()

        try:

            audio_response = self.tts.synthesize(
                response_text
            )

        except FileNotFoundError:

            tts_time = (
                time.perf_counter() - tts_start
            )

            print(
                f"[PERF] TTS: {tts_time:.2f}s"
            )

            log_audit_event(
                employee_id=employee_id,
                event="TTS_FAILED",
                details=(
                    "TTS audio/model file was not found"
                ),
            )

            result["success"] = True
            result["audio_response"] = None
            result["tts_error"] = (
                "Voice response could not be generated."
            )

            return result

        except ValueError as error:

            tts_time = (
                time.perf_counter() - tts_start
            )

            print(
                f"[PERF] TTS: {tts_time:.2f}s"
            )

            log_audit_event(
                employee_id=employee_id,
                event="TTS_FAILED",
                details=(
                    "Invalid TTS input; "
                    f"error={type(error).__name__}"
                ),
            )

            result["success"] = True
            result["audio_response"] = None
            result["tts_error"] = (
                "Voice response could not be generated."
            )

            return result

        except RuntimeError as error:

            tts_time = (
                time.perf_counter() - tts_start
            )

            print(
                f"[PERF] TTS: {tts_time:.2f}s"
            )

            log_audit_event(
                employee_id=employee_id,
                event="TTS_FAILED",
                details=(
                    "TTS engine failed; "
                    f"error={type(error).__name__}"
                ),
            )

            result["success"] = True
            result["audio_response"] = None
            result["tts_error"] = (
                "Voice response could not be generated."
            )

            return result

        except Exception as error:

            tts_time = (
                time.perf_counter() - tts_start
            )

            print(
                "Text-to-speech error:",
                type(error).__name__,
            )

            print(
                f"[PERF] TTS: {tts_time:.2f}s"
            )

            log_audit_event(
                employee_id=employee_id,
                event="TTS_ERROR",
                details=(
                    "Unexpected TTS error; "
                    f"error={type(error).__name__}"
                ),
            )

            result["success"] = True
            result["audio_response"] = None
            result["tts_error"] = (
                "Voice response could not be generated."
            )

            return result

        tts_time = (
            time.perf_counter() - tts_start
        )

        print(
            f"[PERF] TTS: {tts_time:.2f}s"
        )

        # =====================================================
        # 8. SUCCESS
        # =====================================================

        result["audio_response"] = audio_response

        # =====================================================
        # FINAL PERFORMANCE REPORT
        # =====================================================

        total_time = (
            time.perf_counter() - total_start
        )

        print("")
        print("=" * 60)
        print("V3 PERFORMANCE")
        print("=" * 60)
        print(
            f"Speaker Authentication : "
            f"{auth_time:.2f}s"
        )
        print(
            f"Speech to Text         : "
            f"{stt_time:.2f}s"
        )
        print(
            f"AI Pipeline            : "
            f"{ai_time:.2f}s"
        )
        print(
            f"Text to Speech         : "
            f"{tts_time:.2f}s"
        )
        print("-" * 60)
        print(
            f"TOTAL                  : "
            f"{total_time:.2f}s"
        )
        print("=" * 60)

        return result


def process_voice_file(audio_path):

    pipeline = VoicePipeline()

    return pipeline.process(
        audio_path
    )