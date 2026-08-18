import os
import time

import sounddevice as sd
from scipy.io.wavfile import write


SAMPLE_RATE = 16000
DURATION = 10
NUM_SAMPLES = 5

OUTPUT_DIR = "data/test_profile"


def record_sample(index):
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    filename = os.path.join(
        OUTPUT_DIR,
        f"sample_{index}.wav"
    )

    print()
    print("=" * 40)
    print(f"Recording {index}/{NUM_SAMPLES}")
    print("Speak naturally...")
    print("Recording starts in 2 seconds...")

    time.sleep(2)

    print("🔴 RECORDING")

    audio = sd.rec(
        int(DURATION * SAMPLE_RATE),
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="int16"
    )

    sd.wait()

    write(
        filename,
        SAMPLE_RATE,
        audio
    )

    print("✅ Saved:", filename)


def main():
    print()
    print("=" * 50)
    print("VOICE RBAC AI V3")
    print("PROFILE RECORDING TEST")
    print("=" * 50)

    print()
    print("We will record 5 voice samples.")
    print("Each sample is exactly 10 seconds.")
    print()
    input("Press ENTER when you are ready...")

    for index in range(1, NUM_SAMPLES + 1):
        record_sample(index)

    print()
    print("=" * 50)
    print("✅ ALL 5 RECORDINGS COMPLETED")
    print("=" * 50)

    print()
    print("Files:")
    
    for index in range(1, NUM_SAMPLES + 1):
        path = os.path.join(
            OUTPUT_DIR,
            f"sample_{index}.wav"
        )
        print(path)


if __name__ == "__main__":
    main()
    