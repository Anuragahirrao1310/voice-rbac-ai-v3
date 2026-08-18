import os

import torch
import torch.nn.functional as F
from scipy.io import wavfile
from speechbrain.inference.speaker import EncoderClassifier
from speechbrain.utils.fetching import LocalStrategy

from app.database.repositories import get_active_profiles


MODEL_SOURCE = "speechbrain/spkrec-ecapa-voxceleb"
MODEL_DIR = "models/spkrec-ecapa-voxceleb"

# Temporary threshold for development/testing.
# We will calibrate the production threshold later.
AUTHENTICATION_THRESHOLD = 0.50


class SpeakerRecognizer:
    def __init__(
        self,
        threshold: float = AUTHENTICATION_THRESHOLD,
    ):
        self.threshold = threshold

        print("Loading ECAPA speaker model...")

        self.model = EncoderClassifier.from_hparams(
            source=MODEL_SOURCE,
            savedir=MODEL_DIR,
            local_strategy=LocalStrategy.COPY,
        )

        print("ECAPA speaker model loaded.")

    def audio_to_embedding(
        self,
        audio_path: str,
    ) -> torch.Tensor:

        if not os.path.exists(audio_path):
            raise FileNotFoundError(
                f"Audio file not found: {audio_path}"
            )

        sample_rate, audio = wavfile.read(
            audio_path
        )

        if sample_rate != 16000:
            raise ValueError(
                f"Expected 16000 Hz audio, "
                f"got {sample_rate} Hz"
            )

        signal = torch.tensor(
            audio,
            dtype=torch.float32,
        )

        # Convert stereo → mono
        if signal.ndim > 1:
            signal = signal.mean(dim=1)

        signal = signal.unsqueeze(0)

        with torch.no_grad():
            embedding = self.model.encode_batch(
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
                f"Expected 192-dimensional embedding, "
                f"got {embedding.numel()}"
            )

        # L2 normalization
        embedding = F.normalize(
            embedding,
            p=2,
            dim=0,
        )

        return embedding

    def load_profile_embedding(
        self,
        embedding_path: str,
    ) -> torch.Tensor:

        if not os.path.exists(embedding_path):
            raise FileNotFoundError(
                f"Speaker profile embedding not found: "
                f"{embedding_path}"
            )

        embedding = torch.load(
            embedding_path,
            map_location="cpu",
        )

        embedding = embedding.squeeze()

        if embedding.numel() != 192:
            raise ValueError(
                f"Expected 192-dimensional stored embedding, "
                f"got {embedding.numel()}"
            )

        embedding = F.normalize(
            embedding,
            p=2,
            dim=0,
        )

        return embedding

    def identify(
        self,
        audio_path: str,
    ):
        """
        Identify the speaker from an audio file.

        Returns:
            {
                "authenticated": bool,
                "similarity": float,
                "profile": dict | None
            }
        """

        test_embedding = self.audio_to_embedding(
            audio_path
        )

        profiles = get_active_profiles()

        if not profiles:
            return {
                "authenticated": False,
                "similarity": None,
                "profile": None,
            }

        best_profile = None
        best_score = -1.0

        for profile in profiles:

            embedding_path = profile[
                "embedding_path"
            ]

            try:
                stored_embedding = (
                    self.load_profile_embedding(
                        embedding_path
                    )
                )

            except (
                FileNotFoundError,
                ValueError,
                RuntimeError,
            ) as error:

                print(
                    f"Skipping profile "
                    f"{profile['profile_id']}: "
                    f"{error}"
                )

                continue

            similarity = torch.dot(
                test_embedding,
                stored_embedding,
            ).item()

            if similarity > best_score:
                best_score = similarity
                best_profile = profile

        if best_profile is None:
            return {
                "authenticated": False,
                "similarity": None,
                "profile": None,
            }

        authenticated = (
            best_score >= self.threshold
            and bool(best_profile["active"])
        )

        return {
            "authenticated": authenticated,
            "similarity": best_score,
            "profile": best_profile,
        }