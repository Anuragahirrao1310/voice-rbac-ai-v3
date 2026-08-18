from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
)

from fastapi.security import (
    HTTPBasic,
    HTTPBasicCredentials,
)

from pydantic import BaseModel, Field

from app.database.database import DEFAULT_PERMISSIONS

from app.database.repositories import (
    list_pending_profiles,
    create_employee,
    assign_profile,
    get_employee,
    set_employee_active,
    get_dashboard_stats,
    list_all_employees,
    get_employee_details,
    get_all_voice_profiles,
    get_all_audit_logs,
    update_employee,
    delete_voice_profile,
    delete_employee,
    
)


# ============================================================
# ROUTER
# ============================================================

router = APIRouter(
    prefix="/api/management",
    tags=["management"],
)


# ============================================================
# ADMIN MANAGEMENT LOGIN
# ============================================================

security = HTTPBasic()

MANAGEMENT_USERNAME = "alpha"
MANAGEMENT_PASSWORD = "1310"


def require_management(
    credentials: HTTPBasicCredentials = Depends(security),
):
    """
    Protect all management endpoints.

    Username:
        alpha

    Password:
        1310
    """

    if (
        credentials.username != MANAGEMENT_USERNAME
        or credentials.password != MANAGEMENT_PASSWORD
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid management username or password",
            headers={
                "WWW-Authenticate": "Basic",
            },
        )

    return True


# ============================================================
# PROTECT ALL MANAGEMENT ROUTES
# ============================================================

router = APIRouter(
    prefix="/api/management",
    tags=["management"],
    dependencies=[
        Depends(require_management)
    ],
)


# ============================================================
# REQUEST MODELS
# ============================================================


class ApprovalRequest(BaseModel):
    employee_id: str
    name: str
    position: str | None = None
    role: str

    permissions: list[str] = Field(
        default_factory=list
    )

    active: bool = False


class StatusRequest(BaseModel):
    active: bool


class EmployeeUpdateRequest(BaseModel):
    """
    Update employee information from admin dashboard.
    """

    name: str
    position: str | None = None
    role: str
    permissions: list[str] = Field(
        default_factory=list
    )


# ============================================================
# PENDING VOICE PROFILES
# ============================================================


@router.get("/pending-profiles")
def pending_profiles():
    """
    Return all pending voice profiles.
    """

    return {
        "success": True,
        "profiles": list_pending_profiles(),
    }


# ============================================================
# APPROVE / ASSIGN VOICE PROFILE
# ============================================================


@router.post("/profiles/{profile_id}/approve")
def approve_profile(
    profile_id: str,
    request: ApprovalRequest,
):
    """
    Approve a voice profile and assign it
    to an employee.
    """

    # --------------------------------------------------------
    # Validate permissions
    # --------------------------------------------------------

    unknown_permissions = [
        permission
        for permission in request.permissions
        if permission not in DEFAULT_PERMISSIONS
    ]

    if unknown_permissions:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "Unknown permission supplied",
                "permissions": unknown_permissions,
            },
        )

    # --------------------------------------------------------
    # Create employee if it does not exist
    # --------------------------------------------------------

    if not get_employee(request.employee_id):
        create_employee(
            request.employee_id,
            request.name,
            request.position,
        )

    # --------------------------------------------------------
    # Assign profile
    # --------------------------------------------------------

    try:

        assign_profile(
            profile_id,
            request.employee_id,
            request.role,
            request.permissions,
            request.active,
        )

    except ValueError as e:

        raise HTTPException(
            status_code=404,
            detail=str(e),
        )

    return {
        "success": True,
        "profile_id": profile_id,
        "employee_id": request.employee_id,
        "status": (
            "ACTIVE"
            if request.active
            else "INACTIVE"
        ),
    }


# ============================================================
# EMPLOYEE STATUS
# ============================================================


@router.patch("/employees/{employee_id}/status")
def change_status(
    employee_id: str,
    request: StatusRequest,
):
    """
    Activate or deactivate an employee.
    """

    try:

        set_employee_active(
            employee_id,
            request.active,
        )

    except ValueError as e:

        raise HTTPException(
            status_code=404,
            detail=str(e),
        )

    return {
        "success": True,
        "employee_id": employee_id,
        "status": (
            "ACTIVE"
            if request.active
            else "INACTIVE"
        ),
    }


# ============================================================
# PERMISSIONS
# ============================================================


@router.get("/permissions")
def permissions():
    """
    Return all available RBAC permissions.
    """

    return {
        "success": True,
        "permissions": DEFAULT_PERMISSIONS,
    }


# ============================================================
# ADMIN DASHBOARD
# ============================================================


@router.get("/dashboard")
def dashboard():
    """
    Dashboard statistics.
    """

    return {
        "success": True,
        "stats": get_dashboard_stats(),
    }


# ============================================================
# ALL EMPLOYEES
# ============================================================


@router.get("/employees")
def employees():
    """
    Return all employees with their
    voice profile information.
    """

    return {
        "success": True,
        "employees": list_all_employees(),
    }


# ============================================================
# EMPLOYEE DETAILS
# ============================================================


@router.get("/employees/{employee_id}")
def employee_details(
    employee_id: str,
):
    """
    Return complete employee details.
    """

    employee = get_employee_details(
        employee_id
    )

    if not employee:
        raise HTTPException(
            status_code=404,
            detail="Employee not found",
        )

    return {
        "success": True,
        "employee": employee,
    }


# ============================================================
# UPDATE EMPLOYEE
# ============================================================


@router.patch("/employees/{employee_id}")
def update_employee_details(
    employee_id: str,
    request: EmployeeUpdateRequest,
):
    """
    Update employee information.

    Admin can change:

    - Name
    - Position
    - Role
    - Permissions
    """

    # --------------------------------------------------------
    # Validate role
    # --------------------------------------------------------

    allowed_roles = [
        "CEO",
        "MANAGER",
        "EMPLOYEE",
    ]

    if request.role.upper() not in allowed_roles:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "Invalid role",
                "allowed_roles": allowed_roles,
            },
        )

    # --------------------------------------------------------
    # Validate permissions
    # --------------------------------------------------------

    unknown_permissions = [
        permission
        for permission in request.permissions
        if permission not in DEFAULT_PERMISSIONS
    ]

    if unknown_permissions:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "Unknown permission supplied",
                "permissions": unknown_permissions,
            },
        )

    # --------------------------------------------------------
    # Check employee exists
    # --------------------------------------------------------

    if not get_employee(employee_id):
        raise HTTPException(
            status_code=404,
            detail="Employee not found",
        )

    # --------------------------------------------------------
    # Update employee
    # --------------------------------------------------------

    try:

        update_employee(
            employee_id=employee_id,
            name=request.name,
            position=request.position,
            role=request.role.upper(),
            permissions=request.permissions,
        )

    except ValueError as e:

        raise HTTPException(
            status_code=404,
            detail=str(e),
        )

    return {
        "success": True,
        "message": "Employee updated successfully",
        "employee_id": employee_id,
        "name": request.name,
        "position": request.position,
        "role": request.role.upper(),
        "permissions": request.permissions,
    }


# ============================================================
# ALL VOICE PROFILES
# ============================================================


@router.get("/profiles")
def profiles():
    """
    Return all voice profiles.

    This allows management to see:

    - Profile ID
    - Employee
    - Position
    - Role
    - Profile status
    - Employee status
    """

    return {
        "success": True,
        "profiles": get_all_voice_profiles(),
    }


# ============================================================
# DELETE VOICE PROFILE
# ============================================================


@router.delete("/profiles/{profile_id}")
def delete_profile(
    profile_id: str,
):
    """
    Delete a voice profile.
    """

    try:

        delete_voice_profile(
            profile_id
        )

    except ValueError as e:

        raise HTTPException(
            status_code=404,
            detail=str(e),
        )

    return {
        "success": True,
        "message": "Voice profile deleted successfully",
        "profile_id": profile_id,
    }

# ============================================================
# DELETE EMPLOYEE
# ============================================================

@router.delete("/employees/{employee_id}")
def delete_employee_account(
    employee_id: str,
):
    """
    Permanently delete an employee and
    all associated voice identity data.
    """

    try:
        delete_employee(
            employee_id
        )

    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=str(e),
        )

    return {
        "success": True,
        "message": "Employee deleted permanently",
        "employee_id": employee_id,
    }
# ============================================================
# AUDIT LOGS
# ============================================================


@router.get("/audit-logs")
def audit_logs(
    limit: int = 100,
):
    """
    Return management audit logs.
    """

    if limit < 1:
        limit = 1

    if limit > 500:
        limit = 500

    return {
        "success": True,
        "logs": get_all_audit_logs(limit),
    }