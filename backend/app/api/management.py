import os
from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field
from app.database.repositories import list_pending_profiles, create_employee, assign_profile, get_employee, set_employee_active
from app.database.database import DEFAULT_PERMISSIONS

router = APIRouter(prefix="/api/management", tags=["management"])
MANAGEMENT_KEY = os.getenv("MANAGEMENT_API_KEY", "change-me")

class ApprovalRequest(BaseModel):
    employee_id: str
    name: str
    position: str | None = None
    role: str
    permissions: list[str] = Field(default_factory=list)
    active: bool = False

class StatusRequest(BaseModel):
    active: bool

def require_management(x_management_key: str | None):
    if not x_management_key or x_management_key != MANAGEMENT_KEY:
        raise HTTPException(401, "Management authentication required")

@router.get("/pending-profiles")
def pending_profiles(x_management_key: str | None = Header(default=None)):
    require_management(x_management_key)
    return {"profiles": list_pending_profiles()}

@router.get("/permissions")
def permissions(x_management_key: str | None = Header(default=None)):
    require_management(x_management_key)
    return {"permissions": DEFAULT_PERMISSIONS}

@router.post("/profiles/{profile_id}/approve")
def approve_profile(profile_id: str, request: ApprovalRequest, x_management_key: str | None = Header(default=None)):
    require_management(x_management_key)
    if any(p not in DEFAULT_PERMISSIONS for p in request.permissions):
        raise HTTPException(400, "Unknown permission supplied")
    if not get_employee(request.employee_id):
        create_employee(request.employee_id, request.name, request.position)
    try:
        assign_profile(profile_id, request.employee_id, request.role, request.permissions, request.active)
    except ValueError as e:
        raise HTTPException(404, str(e))
    return {"success": True, "profile_id": profile_id, "employee_id": request.employee_id, "status": "ACTIVE" if request.active else "INACTIVE"}

@router.patch("/employees/{employee_id}/status")
def change_status(employee_id: str, request: StatusRequest, x_management_key: str | None = Header(default=None)):
    require_management(x_management_key)
    try:
        set_employee_active(employee_id, request.active)
    except ValueError as e:
        raise HTTPException(404, str(e))
    return {"success": True, "employee_id": employee_id, "status": "ACTIVE" if request.active else "INACTIVE"}
