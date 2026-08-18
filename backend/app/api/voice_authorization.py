import os
import tempfile

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.database.database import DEFAULT_PERMISSIONS
from app.database.repositories import check_employee_permission
from app.speaker.recognizer import SpeakerRecognizer


router = APIRouter(
    prefix="/api/voice",
    tags=["voice authorization"],
)


recognizer = SpeakerRecognizer()


@router.post("/authorize")
async def voice_authorize(
    audio: UploadFile = File(...),
    permission: str = Form(...),
):
    # ---------------------------------------------
    # Validate permission
    # ---------------------------------------------

    permission = permission.strip().lower()

    if permission not in DEFAULT_PERMISSIONS:
        raise HTTPException(
            status_code=400,
            detail="Unknown permission",
        )

    # ---------------------------------------------
    # Validate audio
    # ---------------------------------------------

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

    audio_data = await audio.read()

    if not audio_data:
        raise HTTPException(
            status_code=400,
            detail="Empty audio file",
        )

    temp_path = None

    try:
        # -----------------------------------------
        # Save temporary audio
        # -----------------------------------------

        with tempfile.NamedTemporaryFile(
            suffix=".wav",
            delete=False,
        ) as temp_file:

            temp_file.write(audio_data)
            temp_path = temp_file.name

        # -----------------------------------------
        # STEP 1: Identify speaker
        # -----------------------------------------

        recognition = recognizer.identify(
            temp_path
        )

        if not recognition["authenticated"]:
            return {
                "authorized": False,
                "reason": "Speaker not authenticated",
                "similarity": recognition["similarity"],
            }

        profile = recognition["profile"]

        employee_id = profile["employee_id"]

        # -----------------------------------------
        # STEP 2: Check RBAC permission
        # -----------------------------------------

        authorization = check_employee_permission(
            employee_id,
            permission,
        )

        if not authorization["authorized"]:
            return {
                "authorized": False,
                "reason": authorization["reason"],
                "employee_id": employee_id,
                "name": profile["name"],
                "role": profile["role"],
                "permission": permission,
                "similarity": recognition["similarity"],
            }

        # -----------------------------------------
        # STEP 3: Access granted
        # -----------------------------------------

        return {
            "authorized": True,
            "reason": "Voice authenticated and permission granted",
            "employee_id": employee_id,
            "name": profile["name"],
            "role": profile["role"],
            "permission": permission,
            "similarity": recognition["similarity"],
        }

    finally:

        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)