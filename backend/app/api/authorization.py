from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.database.database import DEFAULT_PERMISSIONS
from app.database.repositories import check_employee_permission


router = APIRouter(
    prefix="/api/authorization",
    tags=["authorization"],
)


class AuthorizationRequest(BaseModel):
    employee_id: str
    permission: str


@router.post("/check")
def check_authorization(
    request: AuthorizationRequest,
):
    permission = request.permission.strip().lower()

    if permission not in DEFAULT_PERMISSIONS:
        raise HTTPException(
            status_code=400,
            detail="Unknown permission",
        )

    result = check_employee_permission(
        request.employee_id,
        permission,
    )

    return result