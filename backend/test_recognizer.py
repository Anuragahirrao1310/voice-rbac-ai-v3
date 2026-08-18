from app.speaker.recognizer import SpeakerRecognizer


AUDIO_FILE = "data/test_profile/sample_1.wav"


print("Creating speaker recognizer...")

recognizer = SpeakerRecognizer()

print()
print("Identifying speaker...")

result = recognizer.identify(
    AUDIO_FILE
)

print()
print("=" * 50)
print("SPEAKER RECOGNITION RESULT")
print("=" * 50)

print("Authenticated:", result["authenticated"])
print("Similarity:", result["similarity"])

profile = result["profile"]

if profile:
    print("Profile ID:", profile["profile_id"])
    print("Employee ID:", profile["employee_id"])
    print("Name:", profile["name"])
    print("Role:", profile["role"])
    print("Active:", profile["active"])
else:
    print("No matching profile.")

print("=" * 50)