import torch
from scipy.io import wavfile
from speechbrain.inference.speaker import EncoderClassifier
from speechbrain.utils.fetching import LocalStrategy


AUDIO_FILE = "data/test_profile/sample_1.wav"


print("Loading ECAPA model...")

model = EncoderClassifier.from_hparams(
    source="speechbrain/spkrec-ecapa-voxceleb",
    savedir="models/spkrec-ecapa-voxceleb",
    local_strategy=LocalStrategy.COPY
)

print("ECAPA model loaded.")


print(f"Loading audio: {AUDIO_FILE}")

sample_rate, audio = wavfile.read(AUDIO_FILE)

print("Sample rate:", sample_rate)
print("Audio shape:", audio.shape)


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


print("Generating embedding...")

with torch.no_grad():
    embedding = model.encode_batch(signal)


embedding = (
    embedding
    .squeeze()
    .detach()
    .cpu()
)


print()
print("==============================")
print("ECAPA TEST RESULT")
print("==============================")
print("Embedding shape:", embedding.shape)
print("Embedding dimensions:", embedding.numel())
print("First 10 values:")
print(embedding[:10])
print("==============================")
