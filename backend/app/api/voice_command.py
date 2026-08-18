import base64
import json
import os
import tempfile

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import Response

from app.core.voice_pipeline import VoicePipeline


router = APIRouter(
    prefix="/api/voice",
    tags=["voice command"],
)


pipeline = VoicePipeline()


@router.post("/command")
async def voice_command(
    audio: UploadFile = File(...),
):
    # -----------------------------------------
    # Validate uploaded file
    # -----------------------------------------

    if not audio.filename:
        raise HTTPException(
            status_code=400,
            detail="Audio file is required",
        )

    if not audio.filename.lower().endswith(".wav"):
        raise HTTPException(
            status_code=400,
            detail="Only WAV audio files are supported",
        )

    audio_bytes = await audio.read()

    if not audio_bytes:
        raise HTTPException(
            status_code=400,
            detail="Empty audio file",
        )

    temp_input = None
    temp_output = None

    try:
        # -----------------------------------------
        # Save uploaded audio temporarily
        # -----------------------------------------

        with tempfile.NamedTemporaryFile(
            suffix=".wav",
            delete=False,
        ) as temp_file:

            temp_file.write(audio_bytes)
            temp_input = temp_file.name

        # -----------------------------------------
        # Run complete voice pipeline
        #
        # Audio
        #   ↓
        # ECAPA
        #   ↓
        # Employee
        #   ↓
        # Whisper
        #   ↓
        # AI + RBAC
        #   ↓
        # Ollama
        #   ↓
        # Piper
        # -----------------------------------------

        result = pipeline.process(
            temp_input
        )

        # -----------------------------------------
        # Authentication / authorization failure
        # -----------------------------------------

        if not result.get("success"):
            return result

        # -----------------------------------------
        # Get generated TTS path
        # -----------------------------------------

        temp_output = result.get(
            "audio_response"
        )

        if not temp_output:
            raise HTTPException(
                status_code=500,
                detail="TTS audio was not generated",
            )

        if not os.path.exists(temp_output):
            raise HTTPException(
                status_code=500,
                detail="Generated TTS audio file not found",
            )

        # -----------------------------------------
        # Read WAV into memory BEFORE cleanup
        # -----------------------------------------

        with open(
            temp_output,
            "rb",
        ) as audio_file:

            output_audio = audio_file.read()

        # -----------------------------------------
        # Prepare response metadata
        # -----------------------------------------

        metadata = {
            "success": result.get("success"),
            "authenticated": result.get(
                "authenticated"
            ),
            "authorized": result.get(
                "authorized"
            ),
            "employee_id": result.get(
                "employee_id"
            ),
            "name": result.get(
                "name"
            ),
            "role": result.get(
                "role"
            ),
            "resource": result.get(
                "resource"
            ),
            "question": result.get(
                "question"
            ),
            "response": result.get(
                "response"
            ),
            "similarity": result.get(
                "similarity"
            ),
        }

        # -----------------------------------------
        # HTTP headers only support limited encoding.
        # Encode metadata as UTF-8 + Base64.
        # -----------------------------------------

        metadata_b64 = base64.b64encode(
            json.dumps(
                metadata,
                ensure_ascii=False,
            ).encode("utf-8")
        ).decode("ascii")

        # -----------------------------------------
        # Return actual WAV bytes
        # -----------------------------------------

        return Response(
            content=output_audio,
            media_type="audio/wav",
            headers={
                "Content-Disposition": (
                    'attachment; filename="voice_response.wav"'
                ),
                "X-Voice-Result-B64": metadata_b64,
                "X-Employee-ID": str(
                    result.get("employee_id", "")
                ),
                "X-Resource": str(
                    result.get("resource", "")
                ),
            },
        )

    finally:

        # -----------------------------------------
        # Remove uploaded temporary audio
        # -----------------------------------------

        if temp_input and os.path.exists(
            temp_input
        ):
            os.remove(temp_input)

        # -----------------------------------------
        # Remove generated TTS audio
        # -----------------------------------------

        if temp_output and os.path.exists(
            temp_output
        ):
            os.remove(temp_output)