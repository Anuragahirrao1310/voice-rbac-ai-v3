import os

import torch
import torch.nn.functional as F
from scipy.io import wavfile
from speechbrain.inference.speaker import EncoderClassifier
from speechbrain.utils.fetching import LocalStrategy

from app.database.repositories import get_active_profiles


TEST_AUDIO = "data/test_profile/sample_1.wav"

MODEL_DIR = "models/spkrec-ecapa-voxceleb"

AUTHENTICATION_THRESHOLD = 0.50


print("Loading ECAPA model...")

model = EncoderClassifier.from_hparams(
    source="speechbrain/spkrec-ecapa-voxceleb",
    savedir=MODEL_DIR,
    local_strategy=LocalStrategy.COPY,
)

print("ECAPA model loaded.")


# ---------------------------------------------------------
# Generate embedding for incoming/test audio
# ---------------------------------------------------------

print()
print("Processing test audio:")
print(TEST_AUDIO)

sample_rate, audio = wavfile.read(
    TEST_AUDIO
)

if sample_rate != 16000:
    raise ValueError(
        f"Expected 16000 Hz audio, got {sample_rate} Hz"
    )


signal = torch.tensor(
    audio,
    dtype=torch.float32
)


if signal.ndim > 1:
    signal = signal.mean(dim=1)


signal = signal.unsqueeze(0)


print("Generating test embedding...")

with torch.no_grad():

    test_embedding = model.encode_batch(
        signal
    )


test_embedding = (
    test_embedding
    .squeeze()
    .detach()
    .cpu()
)


test_embedding = F.normalize(
    test_embedding,
    p=2,
    dim=0
)


print(
    "Test embedding dimensions:",
    test_embedding.numel()
)


# ---------------------------------------------------------
# Load active profiles from database
# ---------------------------------------------------------

print()
print("Loading active speaker profiles...")

profiles = get_active_profiles()

print(
    "Active profiles found:",
    len(profiles)
)


if not profiles:
    raise RuntimeError(
        "No active speaker profiles found."
    )


# ---------------------------------------------------------
# Compare against every active profile
# ---------------------------------------------------------

best_match = None
best_score = -1.0


for profile in profiles:

    embedding_path = profile["embedding_path"]

    if not os.path.exists(embedding_path):
        print(
            "Skipping missing embedding:",
            embedding_path
        )
        continue


    stored_embedding = torch.load(
        embedding_path,
        map_location="cpu"
    )


    stored_embedding = stored_embedding.squeeze()

    stored_embedding = F.normalize(
        stored_embedding,
        p=2,
        dim=0
    )


    similarity = torch.dot(
        test_embedding,
        stored_embedding
    ).item()


    print()
    print("Profile:", profile["profile_id"])
    print("Employee:", profile["employee_id"])
    print("Name:", profile["name"])
    print("Role:", profile["role"])
    print("Active:", profile["active"])
    print("Cosine similarity:", similarity)


    if similarity > best_score:

        best_score = similarity
        best_match = profile


# ---------------------------------------------------------
# Authentication decision
# ---------------------------------------------------------

print()
print("=" * 50)
print("SPEAKER AUTHENTICATION RESULT")
print("=" * 50)


if best_match is None:

    print("❌ No usable speaker profile found.")


elif best_score >= AUTHENTICATION_THRESHOLD:

    print("✅ SPEAKER VERIFIED")

    print(
        "Profile ID:",
        best_match["profile_id"]
    )

    print(
        "Employee ID:",
        best_match["employee_id"]
    )

    print(
        "Name:",
        best_match["name"]
    )

    print(
        "Role:",
        best_match["role"]
    )

    print(
        "Active:",
        best_match["active"]
    )

    print(
        "Similarity:",
        best_score
    )

    print(
        "Threshold:",
        AUTHENTICATION_THRESHOLD
    )


else:

    print("❌ SPEAKER NOT VERIFIED")

    print(
        "Best similarity:",
        best_score
    )

    print(
        "Threshold:",
        AUTHENTICATION_THRESHOLD
    )


print("=" * 50)