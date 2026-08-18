import os

import torch

from app.database.repositories import get_active_profiles


print("Loading active speaker profiles...")

profiles = get_active_profiles()

print()
print("Active profiles found:", len(profiles))

if not profiles:
    raise RuntimeError(
        "No active speaker profiles with embeddings found."
    )


for profile in profiles:

    print()
    print("=" * 50)
    print("PROFILE")
    print("=" * 50)

    print("Profile ID:", profile["profile_id"])
    print("Employee ID:", profile["employee_id"])
    print("Name:", profile["name"])
    print("Role:", profile["role"])
    print("Active:", profile["active"])
    print("Embedding path:", profile["embedding_path"])

    embedding_path = profile["embedding_path"]

    if not os.path.exists(embedding_path):
        raise FileNotFoundError(
            f"Embedding file not found: {embedding_path}"
        )

    embedding = torch.load(
        embedding_path,
        map_location="cpu"
    )

    print("Embedding shape:", embedding.shape)
    print("Embedding dimensions:", embedding.numel())
    print("Embedding norm:", torch.norm(embedding).item())

    if embedding.numel() != 192:
        raise ValueError(
            "Expected a 192-dimensional embedding."
        )

print()
print("=" * 50)
print("✅ ACTIVE PROFILE LOAD TEST PASSED")
print("=" * 50)
