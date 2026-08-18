import os
import tempfile

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.speaker.recognizer import SpeakerRecognizer


router = APIRouter(
    prefix="/api/auth",
    tags=["authentication"],
)


recognizer = SpeakerRecognizer()


@router.post("/identify")
async def identify_speaker(
    audio: UploadFile = File(...),
):
    if not audio.filename:
        raise HTTPException(
            status_code=400,
            detail="Audio file is required",
        )

    filename = audio.filename.lower()

    if not filename.endswith(".wav"):
        raise HTTPException(
            status_code=400,
            detail="Only WAV audio files are supported",
        )

    temp_path = None

    try:

        data = await audio.read()

        if not data:
            raise HTTPException(
                status_code=400,
                detail="Empty audio file",
            )

        with tempfile.NamedTemporaryFile(
            suffix=".wav",
            delete=False,
        ) as temp_file:

            temp_file.write(data)

            temp_path = temp_file.name

        result = recognizer.identify(
            temp_path
        )

        if not result["authenticated"]:

            return {
                "authenticated": False,
                "similarity": result["similarity"],
                "message": "Speaker not authenticated",
            }

        profile = result["profile"]

        return {
            "authenticated": True,
            "similarity": result["similarity"],
            "profile_id": profile["profile_id"],
            "employee_id": profile["employee_id"],
            "name": profile["name"],
            "role": profile["role"],
            "active": bool(profile["active"]),
        }

    finally:

        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)