import os
import uuid
import wave

import torch
import torch.nn.functional as F

from fastapi import APIRouter, File, UploadFile, HTTPException

from app.database.repositories import (
    create_pending_profile,
    set_profile_embedding,
)

from app.speaker.recognizer import SpeakerRecognizer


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

EMBEDDING_DIR = os.path.join(
    BASE_DIR,
    "data",
    "embeddings"
)

os.makedirs(
    RECORDING_DIR,
    exist_ok=True
)

os.makedirs(
    EMBEDDING_DIR,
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
# SPEAKER RECOGNIZER
# =====================================================

print("")
print("=" * 60)
print("ENROLLMENT SPEAKER MODEL")
print("=" * 60)

speaker_recognizer = SpeakerRecognizer()

print("Enrollment speaker model ready.")
print("=" * 60)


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
# GENERATE ECAPA EMBEDDING
# =====================================================

def generate_profile_embedding(saved_samples):

    print("")
    print("=" * 60)
    print("ECAPA ENROLLMENT")
    print("=" * 60)

    embeddings = []

    for index, sample in enumerate(
        saved_samples,
        start=1
    ):

        print(
            f"[ENROLL] Generating embedding "
            f"for sample {index}/"
            f"{len(saved_samples)}..."
        )

        embedding = (
            speaker_recognizer.audio_to_embedding(
                sample["path"]
            )
        )

        if embedding is None:

            raise RuntimeError(
                f"Could not generate embedding "
                f"for sample {index}"
            )

        # Make sure every embedding is 1-D
        embedding = embedding.squeeze()

        # Normalize individual embedding
        embedding = F.normalize(
            embedding,
            p=2,
            dim=0
        )

        embeddings.append(embedding)

    if not embeddings:

        raise RuntimeError(
            "No speaker embeddings were generated."
        )

    # -------------------------------------------------
    # Average all enrollment embeddings
    # -------------------------------------------------

    final_embedding = torch.stack(
        embeddings,
        dim=0
    ).mean(
        dim=0
    )

    # -------------------------------------------------
    # Final L2 normalization
    # -------------------------------------------------

    final_embedding = F.normalize(
        final_embedding,
        p=2,
        dim=0
    )

    print(
        "[ENROLL] Final embedding shape:",
        tuple(final_embedding.shape)
    )

    print(
        "[ENROLL] Final embedding ready."
    )

    print("=" * 60)

    return final_embedding


# =====================================================
# SAVE ECAPA EMBEDDING
# =====================================================

def save_profile_embedding(
    profile_id,
    embedding
):

    embedding_filename = (
        f"{profile_id}.pt"
    )

    embedding_path = os.path.join(
        EMBEDDING_DIR,
        embedding_filename
    )

    # CPU tensor is safer for later loading
    embedding = embedding.detach().cpu()

    torch.save(
        embedding,
        embedding_path
    )

    if not os.path.isfile(
        embedding_path
    ):

        raise RuntimeError(
            "Embedding file was not created."
        )

    print(
        f"[ENROLL] Embedding saved: "
        f"{embedding_path}"
    )

    # -------------------------------------------------
    # Store path in database
    # -------------------------------------------------

    set_profile_embedding(
        profile_id,
        embedding_path
    )

    print(
        "[ENROLL] Database embedding path updated."
    )

    return embedding_path


# =====================================================
# CREATE PROFILE + EMBEDDING
# =====================================================

def create_profile_with_embedding(
    saved_samples
):

    # -------------------------------------------------
    # Create pending profile
    # -------------------------------------------------

    profile_id = create_pending_profile(
        saved_samples
    )

    try:

        # -------------------------------------------------
        # Generate ECAPA embedding
        # -------------------------------------------------

        embedding = generate_profile_embedding(
            saved_samples
        )

        # -------------------------------------------------
        # Save embedding
        # -------------------------------------------------

        embedding_path = save_profile_embedding(
            profile_id,
            embedding
        )

    except Exception as error:

        print("")
        print("=" * 60)
        print("ENROLLMENT EMBEDDING ERROR")
        print("=" * 60)
        print(
            "Error:",
            type(error).__name__,
            str(error)
        )
        print("=" * 60)

        # Do NOT silently create a profile
        # without an embedding.
        raise HTTPException(
            status_code=500,
            detail=(
                "Voice profile was created, "
                "but ECAPA speaker embedding "
                "generation failed. "
                "Please try enrollment again."
            )
        )

    print("")
    print("=" * 60)
    print("ENROLLMENT COMPLETE")
    print("=" * 60)
    print("Profile ID:", profile_id)
    print("Embedding:", embedding_path)
    print("Status: PENDING")
    print("=" * 60)

    return profile_id, embedding_path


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

    if not os.path.isdir(
        enrollment_dir
    ):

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

        if os.path.exists(
            sample_path
        ):

            uploaded_samples.append(
                index
            )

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
            if len(uploaded_samples)
            == EXPECTED_SAMPLES
            else "RECORDING"
        ),
        "message": (
            f"Sample {sample_number} "
            "uploaded successfully."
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

    if not os.path.isdir(
        enrollment_dir
    ):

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

        if not os.path.exists(
            path
        ):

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
    # Create profile + ECAPA embedding
    # -------------------------------------------------

    profile_id, embedding_path = (
        create_profile_with_embedding(
            saved
        )
    )

    # -------------------------------------------------
    # Success
    # -------------------------------------------------

    return {
        "success": True,
        "enrollment_id": enrollment_id,
        "profile_id": profile_id,
        "embedding_path": embedding_path,
        "status": "PENDING",
        "samples": EXPECTED_SAMPLES,
        "message": (
            "Voice profile created and "
            "speaker embedding generated. "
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

        sample_rate, duration = (
            validate_wav(
                path,
                index
            )
        )

        saved.append(
            {
                "path": path,
                "sample_rate": sample_rate,
                "duration": duration
            }
        )

    # -------------------------------------------------
    # Create profile + ECAPA embedding
    # -------------------------------------------------

    profile_id, embedding_path = (
        create_profile_with_embedding(
            saved
        )
    )

    return {
        "success": True,
        "profile_id": profile_id,
        "embedding_path": embedding_path,
        "status": "PENDING",
        "message": (
            "Voice profile created and "
            "speaker embedding generated. "
            "Management approval is required "
            "before access is granted."
        )
    }