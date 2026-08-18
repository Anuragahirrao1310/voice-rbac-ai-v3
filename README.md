# Voice RBAC AI V3

Clean V3 foundation based on the V2 functional requirements.

## Security rule
Creating a voice profile **does not grant access**.

`Make a new profile` -> 5 x 10-second recordings -> backend -> pending voice profile -> management approval -> employee/role/permissions -> active account -> authorized assistant access.

## Current milestone
This first build implements the backend foundation for:

- SQLite database
- Pending voice profiles
- Five uploaded WAV samples
- 16 kHz validation
- ~10 second validation
- Management-only API key
- Employee assignment
- Role assignment
- Explicit permissions
- Active/inactive state
- Audit events

ECAPA processing, speaker identification, STT, LLM, TTS, and ESP32 firmware are intentionally added in later verified phases.

## Run backend on Windows PowerShell

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:MANAGEMENT_API_KEY="your-secret-key"
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Open:

- http://127.0.0.1:8000
- http://127.0.0.1:8000/docs

## Test profile creation

The enrollment endpoint expects exactly five WAV files:

`POST /api/enrollment/new-profile`

Form field name: `samples`

The response is a `PENDING` profile. No employee access is created.

## Management API

Send header:

`X-Management-Key: your-secret-key`

Then management can:

1. View pending profiles.
2. Create/assign an employee.
3. Set role.
4. Set permissions.
5. Activate or leave inactive.

## Next verified phases

1. ESP32 microphone + exact 10-second recording
2. ESP32 -> FastAPI upload
3. ECAPA enrollment using V2 preprocessing/embedding logic
4. Speaker identification across all active profiles
5. RBAC authorization
6. Faster-Whisper STT
7. Ollama secure LLM
8. Piper TTS
9. ESP32 MAX98357A response
10. Private management UI
11. TFT later
