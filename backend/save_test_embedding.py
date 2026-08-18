import os

import torch
import torch.nn.functional as F
from scipy.io import wavfile
from speechbrain.inference.speaker import EncoderClassifier
from speechbrain.utils.fetching import LocalStrategy

from app.database.repositories import set_profile_embedding


PROFILE_ID = "VP-9DA6E5C665"

AUDIO_DIR = "data/test_profile"

OUTPUT_DIR = "data/embeddings"

OUTPUT_FILE = os.path.join(
    OUTPUT_DIR,
    f"{PROFILE_ID}.pt"
)

SAMPLE_FILES = [
    "sample_1.wav",
    "sample_2.wav",
    "sample_3.wav",
    "sample_4.wav",
    "sample_5.wav",
]


os.makedirs(
    OUTPUT_DIR,
    exist_ok=True
)


print("Loading ECAPA model...")

model = EncoderClassifier.from_hparams(
    source="speechbrain/spkrec-ecapa-voxceleb",
    savedir="models/spkrec-ecapa-voxceleb",
    local_strategy=LocalStrategy.COPY,
)

print("ECAPA model loaded.")


embeddings = []


for filename in SAMPLE_FILES:

    path = os.path.join(
        AUDIO_DIR,
        filename
    )

    print()
    print("Processing:", filename)

    sample_rate, audio = wavfile.read(path)

    if sample_rate != 16000:
        raise ValueError(
            f"{filename}: expected 16000 Hz, "
            f"got {sample_rate} Hz"
        )

    signal = torch.tensor(
        audio,
        dtype=torch.float32
    )

    if signal.ndim > 1:
        signal = signal.mean(dim=1)

    signal = signal.unsqueeze(0)

    with torch.no_grad():
        embedding = model.encode_batch(signal)

    embedding = (
        embedding
        .squeeze()
        .detach()
        .cpu()
    )

    if embedding.numel() != 192:
        raise ValueError(
            f"{filename}: expected 192 dimensions, "
            f"got {embedding.numel()}"
        )

    embedding = F.normalize(
        embedding,
        p=2,
        dim=0
    )

    embeddings.append(embedding)

    print(
        "Embedding generated:",
        embedding.shape
    )


print()
print("Creating final speaker profile...")


all_embeddings = torch.stack(
    embeddings
)


profile_embedding = torch.mean(
    all_embeddings,
    dim=0
)


profile_embedding = F.normalize(
    profile_embedding,
    p=2,
    dim=0
)


if profile_embedding.numel() != 192:
    raise ValueError(
        "Final profile must contain 192 values."
    )


print(
    "Final embedding shape:",
    profile_embedding.shape
)

print(
    "Final embedding norm:",
    torch.norm(profile_embedding).item()
)


# Save the 192-dimensional embedding
torch.save(
    profile_embedding,
    OUTPUT_FILE
)


print()
print("Embedding saved:")
print(OUTPUT_FILE)


# Link embedding file to the existing database profile
set_profile_embedding(
    PROFILE_ID,
    OUTPUT_FILE
)


print()
print("Database updated:")
print("Profile:", PROFILE_ID)
print("Embedding:", OUTPUT_FILE)


print()
print("=" * 50)
print("✅ SPEAKER PROFILE EMBEDDING SAVED")
print("=" * 50)