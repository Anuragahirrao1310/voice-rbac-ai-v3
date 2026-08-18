import os

import torch
import torch.nn.functional as F
from scipy.io import wavfile
from speechbrain.inference.speaker import EncoderClassifier
from speechbrain.utils.fetching import LocalStrategy


AUDIO_DIR = "data/test_profile"

SAMPLE_FILES = [
    "sample_1.wav",
    "sample_2.wav",
    "sample_3.wav",
    "sample_4.wav",
    "sample_5.wav",
]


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
    print("Processing:", path)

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

        embedding = model.encode_batch(
            signal
        )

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

    # Normalize this sample embedding
    embedding = F.normalize(
        embedding,
        p=2,
        dim=0
    )

    embeddings.append(embedding)

    print(
        "Embedding:",
        embedding.shape
    )


print()
print("=" * 50)
print("CREATING SPEAKER PROFILE")
print("=" * 50)


# Stack 5 embeddings
all_embeddings = torch.stack(
    embeddings
)

print(
    "All embeddings shape:",
    all_embeddings.shape
)


# Average the five normalized embeddings
profile_embedding = torch.mean(
    all_embeddings,
    dim=0
)


# Normalize the final profile
profile_embedding = F.normalize(
    profile_embedding,
    p=2,
    dim=0
)


print()
print("Final profile shape:")
print(profile_embedding.shape)

print(
    "Final dimensions:",
    profile_embedding.numel()
)

print(
    "Final embedding norm:",
    torch.norm(profile_embedding).item()
)

print()
print("First 10 values:")
print(profile_embedding[:10])

print()
print("=" * 50)
print("✅ SPEAKER PROFILE CREATED")
print("=" * 50)