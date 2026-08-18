from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.api.voice_authorization import recognizer
from app.database.repositories import check_employee_permission

import os
import tempfile


router = APIRouter(
    prefix="/api/company",
    tags=["company resources"],
)


@router.post("/finance")
async def finance_resource(
    audio: UploadFile = File(...),
):
    """
    Protected finance resource.

    Speaker must:
    1. Be recognized.
    2. Have an active account.
    3. Have the finance permission.
    """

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
        with tempfile.NamedTemporaryFile(
            suffix=".wav",
            delete=False,
        ) as temp_file:
            temp_file.write(audio_data)
            temp_path = temp_file.name

        # -----------------------------
        # 1. Identify speaker
        # -----------------------------

        recognition = recognizer.identify(
            temp_path
        )

        if not recognition["authenticated"]:
            raise HTTPException(
                status_code=401,
                detail="Speaker not authenticated",
            )

        profile = recognition["profile"]

        employee_id = profile["employee_id"]

        # -----------------------------
        # 2. Check finance permission
        # -----------------------------

        authorization = check_employee_permission(
            employee_id,
            "finance",
        )

        if not authorization["authorized"]:
            raise HTTPException(
                status_code=403,
                detail=authorization["reason"],
            )

        # -----------------------------
        # 3. Return protected resource
        # -----------------------------

        return {
            "success": True,
            "message": "Finance resource access granted",
            "employee_id": employee_id,
            "name": profile["name"],
            "role": profile["role"],
            "similarity": recognition["similarity"],
            "data": {
                "revenue": "Confidential",
                "expenses": "Confidential",
                "profit": "Confidential",
            },
        }

    finally:

        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)