import os
import uuid
import wave

from fastapi import APIRouter, File, UploadFile, HTTPException

from app.database.repositories import create_pending_profile


router = APIRouter(
    prefix="/api/enrollment",
    tags=["enrollment"]
)


# =====================================================
# DIRECTORIES
# =====================================================

BASE_DIR = os.path.dirname(
    os.path.dirname(
        os.path.dirname(__file__)
    )
)

RECORDING_DIR = os.path.join(
    BASE_DIR,
    "data",
    "recordings"
)

os.makedirs(
    RECORDING_DIR,
    exist_ok=True
)


# =====================================================
# CONSTANTS
# =====================================================

EXPECTED_SAMPLES = 5
EXPECTED_SAMPLE_RATE = 16000
MIN_DURATION = 9.0
MAX_DURATION = 11.0


# =====================================================
# SAVE UPLOAD
# =====================================================

async def save_upload(
    upload: UploadFile,
    target: str
):
    data = await upload.read()

    if not data:
        raise HTTPException(
            status_code=400,
            detail=f"Empty audio file: {upload.filename}"
        )

    with open(target, "wb") as file:
        file.write(data)

    return data


# =====================================================
# WAV INFO
# =====================================================

def wav_info(path):
    try:
        with wave.open(path, "rb") as wav_file:

            sample_rate = wav_file.getframerate()

            duration = (
                wav_file.getnframes()
                / float(sample_rate)
            )

            return sample_rate, duration

    except wave.Error:
        return None, None


# =====================================================
# VALIDATE WAV
# =====================================================

def validate_wav(
    path: str,
    sample_number: int
):
    sample_rate, duration = wav_info(path)

    if sample_rate is None:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Sample {sample_number} is not "
                "a valid WAV file."
            )
        )

    if sample_rate != EXPECTED_SAMPLE_RATE:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Sample {sample_number} must be "
                f"{EXPECTED_SAMPLE_RATE} Hz; "
                f"got {sample_rate} Hz"
            )
        )

    if not (
        MIN_DURATION <= duration <= MAX_DURATION
    ):
        raise HTTPException(
            status_code=400,
            detail=(
                f"Sample {sample_number} must be "
                f"approximately 10 seconds; "
                f"got {duration:.2f}s"
            )
        )

    return sample_rate, duration


# =====================================================
# START ENROLLMENT SESSION
# =====================================================

@router.post("/start")
async def start_enrollment():

    enrollment_id = uuid.uuid4().hex

    enrollment_dir = os.path.join(
        RECORDING_DIR,
        enrollment_id
    )

    os.makedirs(
        enrollment_dir,
        exist_ok=True
    )

    return {
        "success": True,
        "enrollment_id": enrollment_id,
        "expected_samples": EXPECTED_SAMPLES,
        "status": "RECORDING",
        "message": "Enrollment session started."
    }


# =====================================================
# UPLOAD ONE SAMPLE
# =====================================================

@router.post(
    "/{enrollment_id}/sample/{sample_number}"
)
async def upload_enrollment_sample(
    enrollment_id: str,
    sample_number: int,
    sample: UploadFile = File(...)
):

    # -------------------------------------------------
    # Validate sample number
    # -------------------------------------------------

    if not (
        1 <= sample_number <= EXPECTED_SAMPLES
    ):
        raise HTTPException(
            status_code=400,
            detail=(
                f"sample_number must be between "
                f"1 and {EXPECTED_SAMPLES}"
            )
        )

    # -------------------------------------------------
    # Enrollment directory
    # -------------------------------------------------

    enrollment_dir = os.path.join(
        RECORDING_DIR,
        enrollment_id
    )

    if not os.path.isdir(enrollment_dir):
        raise HTTPException(
            status_code=404,
            detail="Enrollment session not found."
        )

    # -------------------------------------------------
    # File path
    # -------------------------------------------------

    path = os.path.join(
        enrollment_dir,
        f"sample_{sample_number}.wav"
    )

    # -------------------------------------------------
    # Save
    # -------------------------------------------------

    await save_upload(
        sample,
        path
    )

    # -------------------------------------------------
    # Validate WAV
    # -------------------------------------------------

    sample_rate, duration = validate_wav(
        path,
        sample_number
    )

    # -------------------------------------------------
    # Count uploaded samples
    # -------------------------------------------------

    uploaded_samples = []

    for index in range(
        1,
        EXPECTED_SAMPLES + 1
    ):

        sample_path = os.path.join(
            enrollment_dir,
            f"sample_{index}.wav"
        )

        if os.path.exists(sample_path):
            uploaded_samples.append(index)

    # -------------------------------------------------
    # Response
    # -------------------------------------------------

    return {
        "success": True,
        "enrollment_id": enrollment_id,
        "sample_number": sample_number,
        "sample_rate": sample_rate,
        "duration": duration,
        "uploaded_samples": uploaded_samples,
        "uploaded_count": len(uploaded_samples),
        "expected_samples": EXPECTED_SAMPLES,
        "status": (
            "READY"
            if len(uploaded_samples) == EXPECTED_SAMPLES
            else "RECORDING"
        ),
        "message": (
            f"Sample {sample_number} uploaded successfully."
        )
    }


# =====================================================
# COMPLETE ENROLLMENT
# =====================================================

@router.post(
    "/{enrollment_id}/complete"
)
async def complete_enrollment(
    enrollment_id: str
):

    # -------------------------------------------------
    # Enrollment directory
    # -------------------------------------------------

    enrollment_dir = os.path.join(
        RECORDING_DIR,
        enrollment_id
    )

    if not os.path.isdir(enrollment_dir):
        raise HTTPException(
            status_code=404,
            detail="Enrollment session not found."
        )

    # -------------------------------------------------
    # Collect all 5 samples
    # -------------------------------------------------

    saved = []

    for index in range(
        1,
        EXPECTED_SAMPLES + 1
    ):

        path = os.path.join(
            enrollment_dir,
            f"sample_{index}.wav"
        )

        if not os.path.exists(path):
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Sample {index} is missing. "
                    "All 5 samples are required."
                )
            )

        sample_rate, duration = validate_wav(
            path,
            index
        )

        saved.append(
            {
                "path": path,
                "sample_rate": sample_rate,
                "duration": duration
            }
        )

    # -------------------------------------------------
    # Existing V3 enrollment logic
    # -------------------------------------------------

    profile_id = create_pending_profile(
        saved
    )

    # -------------------------------------------------
    # Success
    # -------------------------------------------------

    return {
        "success": True,
        "enrollment_id": enrollment_id,
        "profile_id": profile_id,
        "status": "PENDING",
        "samples": EXPECTED_SAMPLES,
        "message": (
            "Voice profile created. "
            "Management approval is required "
            "before access is granted."
        )
    }


# =====================================================
# EXISTING ENDPOINT
# =====================================================
# Kept for compatibility with the original V3 flow.


@router.post("/new-profile")
async def new_profile(

    sample_1: UploadFile = File(...),

    sample_2: UploadFile = File(...),

    sample_3: UploadFile = File(...),

    sample_4: UploadFile = File(...),

    sample_5: UploadFile = File(...)

):

    samples = [
        sample_1,
        sample_2,
        sample_3,
        sample_4,
        sample_5
    ]

    batch = uuid.uuid4().hex

    batch_dir = os.path.join(
        RECORDING_DIR,
        batch
    )

    os.makedirs(
        batch_dir,
        exist_ok=True
    )

    saved = []

    for index, upload in enumerate(
        samples,
        start=1
    ):

        path = os.path.join(
            batch_dir,
            f"sample_{index}.wav"
        )

        await save_upload(
            upload,
            path
        )

        sample_rate, duration = validate_wav(
            path,
            index
        )

        saved.append(
            {
                "path": path,
                "sample_rate": sample_rate,
                "duration": duration
            }
        )

    profile_id = create_pending_profile(
        saved
    )

    return {
        "success": True,
        "profile_id": profile_id,
        "status": "PENDING",
        "message": (
            "Voice profile created. "
            "Management approval is required "
            "before access is granted."
        )
    }