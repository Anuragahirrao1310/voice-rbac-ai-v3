from fastapi import FastAPI
from app.database.database import init_db
from app.api.enrollment import router as enrollment_router
from app.api.management import router as management_router
from app.api.authentication import router as authentication_router
from app.api.authorization import router as authorization_router
from app.api.authorization import router as authorization_router
from app.api.voice_authorization import router as voice_authorization_router
from app.api.company import router as company_router
from app.api.voice_command import router as voice_command_router
from app.api.text_command import router as text_command_router
from fastapi.middleware.cors import CORSMiddleware

init_db()

app = FastAPI(
    title="Voice RBAC AI V3",
    version="3.0.0",
    description="Secure company voice assistant backend. Profile creation never grants access automatically.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "https://voice-rbac-ai-v3-ruby.vercel.app",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(enrollment_router)
app.include_router(management_router)
app.include_router(authentication_router)
app.include_router(authorization_router)
app.include_router(authorization_router)
app.include_router(voice_authorization_router)
app.include_router(company_router)
app.include_router(voice_command_router)
app.include_router(text_command_router)

@app.get("/")
def root():
    return {"project": "Voice RBAC AI V3", "status": "running"}

@app.get("/health")
def health():
    return {"status": "ok"}
