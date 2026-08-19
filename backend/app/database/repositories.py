import uuid

from .database import connection


# ============================================================
# VOICE ENROLLMENT
# ============================================================

def create_pending_profile(sample_paths):
    profile_id = f"VP-{uuid.uuid4().hex[:10].upper()}"

    with connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO speaker_profiles(
                profile_id,
                status,
                sample_count
            )
            VALUES (?, 'PENDING', ?)
            """,
            (
                profile_id,
                len(sample_paths),
            ),
        )

        db_profile_id = cur.lastrowid

        for number, sample in enumerate(
            sample_paths,
            start=1,
        ):
            conn.execute(
                """
                INSERT INTO voice_samples(
                    profile_id,
                    sample_number,
                    file_path,
                    duration_seconds,
                    sample_rate
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    db_profile_id,
                    number,
                    sample["path"],
                    sample.get("duration"),
                    sample.get("sample_rate"),
                ),
            )

        conn.execute(
            """
            INSERT INTO audit_logs(
                profile_id,
                event,
                details
            )
            VALUES (
                ?,
                'PROFILE_CREATED',
                'Voice profile created and awaiting management approval'
            )
            """,
            (db_profile_id,),
        )

    return profile_id


def list_pending_profiles():
    with connection() as conn:
        rows = conn.execute(
            """
            SELECT
                sp.profile_id,
                sp.status,
                sp.sample_count,
                sp.created_at,
                e.employee_id,
                e.name,
                e.role,
                e.active
            FROM speaker_profiles sp
            LEFT JOIN employees e
                ON e.id = sp.employee_id
            WHERE sp.status = 'PENDING'
            ORDER BY sp.created_at DESC
            """
        ).fetchall()

        return [dict(r) for r in rows]


# ============================================================
# EMPLOYEES
# ============================================================

def create_employee(
    employee_id,
    name,
    position=None,
):
    with connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO employees(
                employee_id,
                name,
                position,
                status,
                active
            )
            VALUES (?, ?, ?, 'PENDING', 0)
            """,
            (
                employee_id,
                name,
                position,
            ),
        )

        return cur.lastrowid


def get_employee(employee_id):
    with connection() as conn:
        row = conn.execute(
            """
            SELECT *
            FROM employees
            WHERE employee_id = ?
            """,
            (employee_id,),
        ).fetchone()

        return dict(row) if row else None


def update_employee(
    employee_id,
    name,
    position,
    role,
    permissions,
):
    with connection() as conn:

        employee = conn.execute(
            """
            SELECT id
            FROM employees
            WHERE employee_id = ?
            """,
            (employee_id,),
        ).fetchone()

        if not employee:
            raise ValueError("Employee not found")

        db_employee_id = employee["id"]

        conn.execute(
            """
            UPDATE employees
            SET
                name = ?,
                position = ?,
                role = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (
                name,
                position,
                role,
                db_employee_id,
            ),
        )

        conn.execute(
            """
            DELETE FROM employee_permissions
            WHERE employee_id = ?
            """,
            (db_employee_id,),
        )

        for permission in permissions:
            conn.execute(
                """
                INSERT INTO employee_permissions(
                    employee_id,
                    permission_name
                )
                VALUES (?, ?)
                """,
                (
                    db_employee_id,
                    permission,
                ),
            )

        conn.execute(
            """
            INSERT INTO audit_logs(
                employee_id,
                event,
                details
            )
            VALUES (?, ?, ?)
            """,
            (
                db_employee_id,
                "EMPLOYEE_UPDATED",
                (
                    f"name={name}; "
                    f"position={position}; "
                    f"role={role}; "
                    f"permissions={','.join(permissions)}"
                ),
            ),
        )


def set_employee_active(
    employee_id,
    active,
):
    with connection() as conn:

        row = conn.execute(
            """
            SELECT id
            FROM employees
            WHERE employee_id = ?
            """,
            (employee_id,),
        ).fetchone()

        if not row:
            raise ValueError("Employee not found")

        status = "ACTIVE" if active else "INACTIVE"

        conn.execute(
            """
            UPDATE employees
            SET
                active = ?,
                status = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (
                1 if active else 0,
                status,
                row["id"],
            ),
        )

        conn.execute(
            """
            UPDATE speaker_profiles
            SET
                status = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE employee_id = ?
            """,
            (
                status,
                row["id"],
            ),
        )

        conn.execute(
            """
            INSERT INTO audit_logs(
                employee_id,
                event,
                details
            )
            VALUES (?, ?, ?)
            """,
            (
                row["id"],
                "ACCOUNT_STATUS_CHANGED",
                status,
            ),
        )


# ============================================================
# DELETE EMPLOYEE
# ============================================================

def delete_employee(employee_id):
    """
    Permanently delete an employee and all associated voice
    identity data.
    """

    with connection() as conn:

        employee = conn.execute(
            """
            SELECT id, employee_id, name
            FROM employees
            WHERE employee_id = ?
            """,
            (employee_id,),
        ).fetchone()

        if not employee:
            raise ValueError("Employee not found")

        db_employee_id = employee["id"]

        profiles = conn.execute(
            """
            SELECT id, profile_id, embedding_path
            FROM speaker_profiles
            WHERE employee_id = ?
            """,
            (db_employee_id,),
        ).fetchall()

        profile_ids = [row["id"] for row in profiles]

        embedding_files = [
            row["embedding_path"]
            for row in profiles
            if row["embedding_path"]
        ]

        sample_files = []

        if profile_ids:
            placeholders = ",".join("?" for _ in profile_ids)

            samples = conn.execute(
                f"""
                SELECT file_path
                FROM voice_samples
                WHERE profile_id IN ({placeholders})
                """,
                tuple(profile_ids),
            ).fetchall()

            sample_files = [
                row["file_path"]
                for row in samples
                if row["file_path"]
            ]

        # Preserve an audit record before deletion.
        conn.execute(
            """
            INSERT INTO audit_logs(
                employee_id,
                event,
                details
            )
            VALUES (?, ?, ?)
            """,
            (
                db_employee_id,
                "EMPLOYEE_DELETED",
                (
                    f"Employee {employee_id} ({employee['name']}) "
                    f"permanently deleted; "
                    f"voice_profiles={len(profiles)}"
                ),
            ),
        )

        # Remove voice samples.
        if profile_ids:
            placeholders = ",".join("?" for _ in profile_ids)

            conn.execute(
                f"""
                DELETE FROM voice_samples
                WHERE profile_id IN ({placeholders})
                """,
                tuple(profile_ids),
            )

        # Remove voice profiles.
        conn.execute(
            """
            DELETE FROM speaker_profiles
            WHERE employee_id = ?
            """,
            (db_employee_id,),
        )

        # Remove RBAC assignments.
        conn.execute(
            """
            DELETE FROM employee_permissions
            WHERE employee_id = ?
            """,
            (db_employee_id,),
        )

        # Remove employee.
        conn.execute(
            """
            DELETE FROM employees
            WHERE id = ?
            """,
            (db_employee_id,),
        )

    # Remove physical voice files after DB deletion.
    for file_path in embedding_files + sample_files:
        try:
            if file_path and os.path.isfile(file_path):
                os.remove(file_path)
        except OSError:
            pass


# ============================================================
# PROFILE APPROVAL
# ============================================================

def assign_profile(
    profile_id,
    employee_id,
    role,
    permissions,
    active,
):
    with connection() as conn:

        profile = conn.execute(
            """
            SELECT *
            FROM speaker_profiles
            WHERE profile_id = ?
            """,
            (profile_id,),
        ).fetchone()

        if not profile:
            raise ValueError("Profile not found")

        employee = conn.execute(
            """
            SELECT *
            FROM employees
            WHERE employee_id = ?
            """,
            (employee_id,),
        ).fetchone()

        if not employee:
            raise ValueError("Employee not found")

        status = "ACTIVE" if active else "INACTIVE"

        conn.execute(
            """
            UPDATE employees
            SET
                role = ?,
                status = ?,
                active = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (
                role,
                status,
                1 if active else 0,
                employee["id"],
            ),
        )

        conn.execute(
            """
            DELETE FROM employee_permissions
            WHERE employee_id = ?
            """,
            (employee["id"],),
        )

        for permission in permissions:
            conn.execute(
                """
                INSERT INTO employee_permissions(
                    employee_id,
                    permission_name
                )
                VALUES (?, ?)
                """,
                (
                    employee["id"],
                    permission,
                ),
            )

        conn.execute(
            """
            UPDATE speaker_profiles
            SET
                employee_id = ?,
                status = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE profile_id = ?
            """,
            (
                employee["id"],
                status,
                profile_id,
            ),
        )

        conn.execute(
            """
            INSERT INTO audit_logs(
                employee_id,
                profile_id,
                event,
                details
            )
            VALUES (?, ?, 'PROFILE_APPROVED', ?)
            """,
            (
                employee["id"],
                profile["id"],
                (
                    f"Role={role}; "
                    f"permissions={','.join(permissions)}; "
                    f"active={active}"
                ),
            ),
        )


# ============================================================
# ACTIVE VOICE PROFILES
# ============================================================

def get_active_profiles():
    with connection() as conn:
        rows = conn.execute(
            """
            SELECT
                sp.profile_id,
                sp.embedding_path,
                e.employee_id,
                e.name,
                e.role,
                e.active
            FROM speaker_profiles sp
            JOIN employees e
                ON e.id = sp.employee_id
            WHERE
                sp.status = 'ACTIVE'
                AND e.active = 1
                AND sp.embedding_path IS NOT NULL
            """
        ).fetchall()

        return [dict(r) for r in rows]


def set_profile_embedding(
    profile_id,
    embedding_path,
):
    with connection() as conn:

        row = conn.execute(
            """
            SELECT id
            FROM speaker_profiles
            WHERE profile_id = ?
            """,
            (profile_id,),
        ).fetchone()

        if not row:
            raise ValueError("Profile not found")

        conn.execute(
            """
            UPDATE speaker_profiles
            SET
                embedding_path = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE profile_id = ?
            """,
            (
                embedding_path,
                profile_id,
            ),
        )


# ============================================================
# RBAC
# ============================================================

def check_employee_permission(
    employee_id,
    permission_name,
):
    with connection() as conn:

        employee = conn.execute(
            """
            SELECT
                id,
                employee_id,
                name,
                position,
                role,
                status,
                active
            FROM employees
            WHERE employee_id = ?
            """,
            (employee_id,),
        ).fetchone()

        if not employee:
            return {
                "authorized": False,
                "reason": "Employee not found",
            }

        if (
            not employee["active"]
            or employee["status"] != "ACTIVE"
        ):
            return {
                "authorized": False,
                "reason": "Employee account is not active",
            }

        permission = conn.execute(
            """
            SELECT permission_name
            FROM employee_permissions
            WHERE employee_id = ?
              AND permission_name = ?
            """,
            (
                employee["id"],
                permission_name,
            ),
        ).fetchone()

        if not permission:
            return {
                "authorized": False,
                "reason": "Permission denied",
            }

        return {
            "authorized": True,
            "reason": "Permission granted",
            "employee_id": employee["employee_id"],
            "name": employee["name"],
            "position": employee["position"],
            "role": employee["role"],
            "permission": permission_name,
        }


# ============================================================
# ADMIN DASHBOARD
# ============================================================

def get_dashboard_stats():
    with connection() as conn:

        total_employees = conn.execute(
            """
            SELECT COUNT(*) AS count
            FROM employees
            """
        ).fetchone()["count"]

        active_employees = conn.execute(
            """
            SELECT COUNT(*) AS count
            FROM employees
            WHERE active = 1
            """
        ).fetchone()["count"]

        inactive_employees = conn.execute(
            """
            SELECT COUNT(*) AS count
            FROM employees
            WHERE active = 0
            """
        ).fetchone()["count"]

        total_profiles = conn.execute(
            """
            SELECT COUNT(*) AS count
            FROM speaker_profiles
            """
        ).fetchone()["count"]

        pending_profiles = conn.execute(
            """
            SELECT COUNT(*) AS count
            FROM speaker_profiles
            WHERE status = 'PENDING'
            """
        ).fetchone()["count"]

        active_profiles = conn.execute(
            """
            SELECT COUNT(*) AS count
            FROM speaker_profiles
            WHERE status = 'ACTIVE'
            """
        ).fetchone()["count"]

        return {
            "total_employees": total_employees,
            "active_employees": active_employees,
            "inactive_employees": inactive_employees,
            "total_profiles": total_profiles,
            "pending_profiles": pending_profiles,
            "active_profiles": active_profiles,
        }


def list_all_employees():
    with connection() as conn:

        rows = conn.execute(
            """
            SELECT
                e.employee_id,
                e.name,
                e.position,
                e.role,
                e.status,
                e.active,
                e.created_at,
                e.updated_at,

                sp.profile_id AS voice_profile_id,
                sp.status AS voice_profile_status,
                sp.sample_count,
                sp.embedding_path

            FROM employees e

            LEFT JOIN speaker_profiles sp
                ON sp.employee_id = e.id

            ORDER BY e.created_at DESC
            """
        ).fetchall()

        return [dict(row) for row in rows]


def get_employee_details(employee_id):
    with connection() as conn:

        employee = conn.execute(
            """
            SELECT
                e.employee_id,
                e.name,
                e.position,
                e.role,
                e.status,
                e.active,
                e.created_at,
                e.updated_at,

                sp.profile_id AS voice_profile_id,
                sp.status AS voice_profile_status,
                sp.sample_count,
                sp.embedding_path

            FROM employees e

            LEFT JOIN speaker_profiles sp
                ON sp.employee_id = e.id

            WHERE e.employee_id = ?
            """,
            (employee_id,),
        ).fetchone()

        if not employee:
            return None

        result = dict(employee)

        permissions = conn.execute(
            """
            SELECT permission_name
            FROM employee_permissions ep

            JOIN employees e
                ON e.id = ep.employee_id

            WHERE e.employee_id = ?

            ORDER BY permission_name
            """,
            (employee_id,),
        ).fetchall()

        result["permissions"] = [
            row["permission_name"]
            for row in permissions
        ]

        return result


# ============================================================
# VOICE PROFILES
# ============================================================

def get_all_voice_profiles():
    with connection() as conn:

        rows = conn.execute(
            """
            SELECT
                sp.profile_id,
                sp.status,
                sp.sample_count,
                sp.embedding_path,
                sp.created_at,
                sp.updated_at,

                e.employee_id,
                e.name,
                e.position,
                e.role,
                e.status AS employee_status,
                e.active

            FROM speaker_profiles sp

            LEFT JOIN employees e
                ON e.id = sp.employee_id

            ORDER BY sp.created_at DESC
            """
        ).fetchall()

        return [dict(row) for row in rows]


# ============================================================
# AUDIT LOGS
# ============================================================

# ============================================================
# AUDIT LOGS
# ============================================================

def log_audit_event(
    employee_id=None,
    event="UNKNOWN",
    details="",
    profile_id=None,
):
    """
    Record a security/audit event.

    Stores metadata only.
    Do not store passwords, API keys,
    company data, audio, or full AI responses.
    """

    with connection() as conn:

        db_employee_id = None

        # Convert external employee ID such as EMP001
        # to the internal database employee ID.
        if employee_id:

            row = conn.execute(
                """
                SELECT id
                FROM employees
                WHERE employee_id = ?
                """,
                (employee_id,),
            ).fetchone()

            if row:
                db_employee_id = row["id"]

        conn.execute(
            """
            INSERT INTO audit_logs(
                employee_id,
                profile_id,
                event,
                details
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                db_employee_id,
                profile_id,
                event,
                details,
            ),
        )


def get_all_audit_logs(limit=100):
    with connection() as conn:

        rows = conn.execute(
            """
            SELECT
                a.id,
                a.event,
                a.details,
                a.created_at,

                e.employee_id,
                e.name,

                sp.profile_id

            FROM audit_logs a

            LEFT JOIN employees e
                ON e.id = a.employee_id

            LEFT JOIN speaker_profiles sp
                ON sp.id = a.profile_id

            ORDER BY a.created_at DESC

            LIMIT ?
            """,
            (limit,),
        ).fetchall()

        return [dict(row) for row in rows]
    


# ============================================================
# DELETE VOICE PROFILE
# ============================================================

def delete_voice_profile(profile_id):
    with connection() as conn:

        profile = conn.execute(
            """
            SELECT
                id,
                employee_id
            FROM speaker_profiles
            WHERE profile_id = ?
            """,
            (profile_id,),
        ).fetchone()

        if not profile:
            raise ValueError(
                "Voice profile not found"
            )

        conn.execute(
            """
            INSERT INTO audit_logs(
                employee_id,
                profile_id,
                event,
                details
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                profile["employee_id"],
                profile["id"],
                "PROFILE_DELETED",
                f"Voice profile {profile_id} deleted",
            ),
        )

        conn.execute(
            """
            DELETE FROM speaker_profiles
            WHERE id = ?
            """,
            (profile["id"],),
        )