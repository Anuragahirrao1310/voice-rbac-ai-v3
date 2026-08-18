import uuid

from .database import connection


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

        if not employee["active"] or employee["status"] != "ACTIVE":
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