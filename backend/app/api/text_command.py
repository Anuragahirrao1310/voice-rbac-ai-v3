import base64
import os
import tempfile

from fastapi import APIRouter
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.core.ai_pipeline import AIPipeline
from app.data.company import CompanyData
from app.speech.tts import TextToSpeech


router = APIRouter(
    prefix="/api/command",
    tags=["text command"],
)


class TextCommandRequest(BaseModel):
    employee_id: str
    command: str


ai_pipeline = AIPipeline()
company_data = CompanyData()
tts = TextToSpeech()


@router.post("/text")
def text_command(request: TextCommandRequest):

    result = ai_pipeline.process(
        employee_id=request.employee_id,
        user_text=request.command,
        company_data=company_data,
    )

    if not result.get("success"):
        return result

    response_text = result.get("response")

    if not response_text:
        return result

    output_path = os.path.join(
        tempfile.gettempdir(),
        "voice_rbac_text_response.wav",
    )

    tts.synthesize(
        response_text,
        output_path,
    )

    # HTTP headers cannot safely contain arbitrary Unicode.
    # Encode the response text as UTF-8 + Base64.
    response_text_b64 = base64.b64encode(
        response_text.encode("utf-8")
    ).decode("ascii")

    return FileResponse(
        output_path,
        media_type="audio/wav",
        filename="voice_response.wav",
        headers={
            "X-Employee-ID": str(
                result.get("employee_id", "")
            ),
            "X-Resource": str(
                result.get("resource", "")
            ),
            "X-Response-Text-B64": response_text_b64,
        },
    )