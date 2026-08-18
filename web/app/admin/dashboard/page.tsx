"use client";

import {
  type ReactNode,
  useCallback,
  useEffect,
  useState,
} from "react";
import { useRouter } from "next/navigation";

/* =========================================================
   TYPES
========================================================= */

type Stats = {
  total_employees?: number;
  active_employees?: number;
  inactive_employees?: number;
  total_profiles?: number;
  pending_profiles?: number;
  active_profiles?: number;
};

type Employee = {
  employee_id: string;
  name: string;
  position?: string | null;
  role?: string | null;
  status?: string | null;
  active?: boolean | number;

  voice_profile_id?: string | null;
  voice_profile_status?: string | null;
  sample_count?: number | null;

  created_at?: string;
  updated_at?: string;
};

type EmployeeDetails = Employee & {
  permissions?: unknown;
};

type VoiceProfile = {
  profile_id: string;
  status?: string;
  sample_count?: number;
  embedding_path?: string | null;

  created_at?: string;
  updated_at?: string;

  employee_id?: string | null;
  name?: string | null;
  position?: string | null;
  role?: string | null;
  employee_status?: string | null;
  active?: boolean | number;
};

type PendingProfile = {
  profile_id: string;
  status?: string;
  sample_count?: number;
  created_at?: string;

  employee_id?: string | null;
  name?: string | null;
  role?: string | null;
};

type AuditLog = {
  id?: number | string;
  event?: string;
  details?: string | null;
  created_at?: string;

  employee_id?: string | null;
  name?: string | null;
  profile_id?: string | null;
};

type ApprovalForm = {
  employee_id: string;
  name: string;
  position: string;
  role: string;
  permissions: string[];
  active: boolean;
};

type Tab =
  | "employees"
  | "pending"
  | "profiles"
  | "audit";

/* =========================================================
   API
========================================================= */

const API_URL =
  process.env.NEXT_PUBLIC_API_URL ||
  "http://127.0.0.1:8000";

/* =========================================================
   SAFE PERMISSION HANDLING
========================================================= */

function toStringArray(value: unknown): string[] {
  if (!Array.isArray(value)) {
    return [];
  }

  return value.filter(
    (item): item is string =>
      typeof item === "string"
  );
}

function extractPermissions(
  value: unknown
): string[] {
  if (Array.isArray(value)) {
    return toStringArray(value);
  }

  if (
    value &&
    typeof value === "object"
  ) {
    const objectValue =
      value as Record<string, unknown>;

    const possibleKeys = [
      "permissions",
      "available",
      "items",
      "data",
      "results",
    ];

    for (const key of possibleKeys) {
      const result =
        objectValue[key];

      if (Array.isArray(result)) {
        return toStringArray(result);
      }
    }

    const flattened: string[] = [];

    for (const item of Object.values(
      objectValue
    )) {
      if (!Array.isArray(item)) {
        continue;
      }

      for (const permission of item) {
        if (
          typeof permission ===
          "string"
        ) {
          flattened.push(permission);
        } else if (
          permission &&
          typeof permission ===
            "object"
        ) {
          const permissionObject =
            permission as Record<
              string,
              unknown
            >;

          const name =
            permissionObject.name ??
            permissionObject.permission ??
            permissionObject.key;

          if (
            typeof name === "string"
          ) {
            flattened.push(name);
          }
        }
      }
    }

    return [
      ...new Set(flattened),
    ];
  }

  return [];
}

/* =========================================================
   MAIN DASHBOARD
========================================================= */

export default function AdminDashboard() {
  const router = useRouter();

  /* -------------------------------------------------------
     DATABASE STATE
  ------------------------------------------------------- */

  const [stats, setStats] =
    useState<Stats | null>(null);

  const [employees, setEmployees] =
    useState<Employee[]>([]);

  const [profiles, setProfiles] =
    useState<VoiceProfile[]>([]);

  const [pendingProfiles, setPendingProfiles] =
    useState<PendingProfile[]>([]);

  const [logs, setLogs] =
    useState<AuditLog[]>([]);

  const [permissions, setPermissions] =
    useState<string[]>([]);

  /* -------------------------------------------------------
     UI STATE
  ------------------------------------------------------- */

  const [activeTab, setActiveTab] =
    useState<Tab>("employees");

  const [loading, setLoading] =
    useState(true);

  const [saving, setSaving] =
    useState(false);

  const [approving, setApproving] =
    useState(false);

  const [error, setError] =
    useState("");

  const [success, setSuccess] =
    useState("");

  /* -------------------------------------------------------
     EMPLOYEE EDIT
  ------------------------------------------------------- */

  const [
    selectedEmployee,
    setSelectedEmployee,
  ] =
    useState<EmployeeDetails | null>(
      null
    );

  const [showEdit, setShowEdit] =
    useState(false);

  const [editName, setEditName] =
    useState("");

  const [
    editPosition,
    setEditPosition,
  ] = useState("");

  const [editRole, setEditRole] =
    useState("EMPLOYEE");

  const [
    editPermissions,
    setEditPermissions,
  ] = useState<string[]>([]);

  /* -------------------------------------------------------
     DELETE PROFILE
  ------------------------------------------------------- */

  const [showDelete, setShowDelete] =
    useState(false);

  const [showDeleteEmployee, setShowDeleteEmployee] =
    useState(false);

  /* -------------------------------------------------------
     PENDING APPROVAL
  ------------------------------------------------------- */

  const [
    selectedProfile,
    setSelectedProfile,
  ] =
    useState<PendingProfile | null>(
      null
    );

  const [
    showApproval,
    setShowApproval,
  ] = useState(false);

  const [
    approvalForm,
    setApprovalForm,
  ] = useState<ApprovalForm>({
    employee_id: "",
    name: "",
    position: "",
    role: "EMPLOYEE",
    permissions: [],
    active: true,
  });

  /* =========================================================
     AUTH
  ========================================================= */

  const getAuthHeaders =
    useCallback((): HeadersInit => {
      const authenticated =
        sessionStorage.getItem(
          "admin_authenticated"
        );

      const managementAuth =
        sessionStorage.getItem(
          "management_auth"
        );

      if (
        authenticated !== "true" ||
        !managementAuth
      ) {
        router.replace("/admin");

        return {};
      }

      return {
        Authorization:
          `Basic ${managementAuth}`,
        "Content-Type":
          "application/json",
      };
    }, [router]);

  /* =========================================================
     API FETCH
  ========================================================= */

  const apiFetch = useCallback(
    async (
      endpoint: string,
      options: RequestInit = {}
    ) => {
      const headers =
        getAuthHeaders();

      const response =
        await fetch(
          `${API_URL}${endpoint}`,
          {
            ...options,
            headers: {
              ...headers,
              ...(options.headers || {}),
            },
            cache: "no-store",
          }
        );

      if (
        response.status === 401
      ) {
        sessionStorage.removeItem(
          "admin_authenticated"
        );

        sessionStorage.removeItem(
          "management_auth"
        );

        router.replace("/admin");

        throw new Error(
          "Management authentication expired."
        );
      }

      let data: any = null;

      try {
        data =
          await response.json();
      } catch {
        data = null;
      }

      if (!response.ok) {
        const detail =
          data?.detail;

        if (
          typeof detail ===
          "string"
        ) {
          throw new Error(detail);
        }

        if (
          detail?.message
        ) {
          throw new Error(
            detail.message
          );
        }

        throw new Error(
          data?.message ||
            "Management API request failed."
        );
      }

      return data;
    },
    [getAuthHeaders, router]
  );

  /* =========================================================
     LOAD EVERYTHING
  ========================================================= */

  const loadDashboard =
    useCallback(async () => {
      setLoading(true);
      setError("");

      try {
        const [
          dashboardData,
          employeesData,
          profilesData,
          pendingData,
          permissionsData,
          logsData,
        ] = await Promise.all([
          apiFetch(
            "/api/management/dashboard"
          ),

          apiFetch(
            "/api/management/employees"
          ),

          apiFetch(
            "/api/management/profiles"
          ),

          apiFetch(
            "/api/management/pending-profiles"
          ),

          apiFetch(
            "/api/management/permissions"
          ),

          apiFetch(
            "/api/management/audit-logs?limit=100"
          ),
        ]);

        /* -----------------------------
           STATS
        ----------------------------- */

        setStats(
          dashboardData?.stats ||
            dashboardData ||
            {}
        );

        /* -----------------------------
           EMPLOYEES
        ----------------------------- */

        const employeeList =
          Array.isArray(
            employeesData
          )
            ? employeesData
            : Array.isArray(
                employeesData?.employees
              )
            ? employeesData.employees
            : Array.isArray(
                employeesData?.data
              )
            ? employeesData.data
            : [];

        setEmployees(
          employeeList
        );

        /* -----------------------------
           PROFILES
        ----------------------------- */

        const profileList =
          Array.isArray(
            profilesData
          )
            ? profilesData
            : Array.isArray(
                profilesData?.profiles
              )
            ? profilesData.profiles
            : Array.isArray(
                profilesData?.data
              )
            ? profilesData.data
            : [];

        setProfiles(
          profileList
        );

        /* -----------------------------
           PENDING
        ----------------------------- */

        const pendingList =
          Array.isArray(
            pendingData
          )
            ? pendingData
            : Array.isArray(
                pendingData?.profiles
              )
            ? pendingData.profiles
            : Array.isArray(
                pendingData?.data
              )
            ? pendingData.data
            : [];

        setPendingProfiles(
          pendingList
        );

        /* -----------------------------
           PERMISSIONS

           IMPORTANT:
           NEVER call .map directly
           on backend response.
        ----------------------------- */

        const permissionList =
          extractPermissions(
            permissionsData?.permissions ??
              permissionsData
          );

        setPermissions(
          permissionList
        );

        /* -----------------------------
           AUDIT LOGS
        ----------------------------- */

        const logList =
          Array.isArray(
            logsData
          )
            ? logsData
            : Array.isArray(
                logsData?.logs
              )
            ? logsData.logs
            : Array.isArray(
                logsData?.data
              )
            ? logsData.data
            : [];

        setLogs(logList);
      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : "Failed to load management data."
        );
      } finally {
        setLoading(false);
      }
    }, [apiFetch]);

  /* =========================================================
     INITIAL LOAD
  ========================================================= */

  useEffect(() => {
    const authenticated =
      sessionStorage.getItem(
        "admin_authenticated"
      );

    const managementAuth =
      sessionStorage.getItem(
        "management_auth"
      );

    if (
      authenticated !== "true" ||
      !managementAuth
    ) {
      router.replace("/admin");
      return;
    }

    loadDashboard();
  }, [
    router,
    loadDashboard,
  ]);

  /* =========================================================
     PENDING APPROVAL
  ========================================================= */

  const openApproval = (
    profile: PendingProfile
  ) => {
    setSelectedProfile(profile);

    setApprovalForm({
      employee_id:
        profile.employee_id || "",

      name:
        profile.name || "",

      position: "",

      role:
        profile.role ||
        "EMPLOYEE",

      permissions: [],

      active: true,
    });

    setError("");
    setSuccess("");
    setShowApproval(true);
  };

  const closeApproval = () => {
    if (approving) {
      return;
    }

    setShowApproval(false);
    setSelectedProfile(null);
  };

  const toggleApprovalPermission =
    (
      permission: string
    ) => {
      setApprovalForm(
        (current) => {
          const exists =
            current.permissions.includes(
              permission
            );

          return {
            ...current,
            permissions:
              exists
                ? current.permissions.filter(
                    (item) =>
                      item !==
                      permission
                  )
                : [
                    ...current.permissions,
                    permission,
                  ],
          };
        }
      );
    };

  /* =========================================================
     APPROVE PROFILE
  ========================================================= */

  const approveProfile =
    async () => {
      if (!selectedProfile) {
        return;
      }

      if (
        !approvalForm.employee_id.trim()
      ) {
        setError(
          "Employee ID is required."
        );
        return;
      }

      if (
        !approvalForm.name.trim()
      ) {
        setError(
          "Employee name is required."
        );
        return;
      }

      setApproving(true);
      setError("");
      setSuccess("");

      try {
        await apiFetch(
          `/api/management/profiles/${encodeURIComponent(
            selectedProfile.profile_id
          )}/approve`,
          {
            method: "POST",

            body: JSON.stringify({
              employee_id:
                approvalForm.employee_id.trim(),

              name:
                approvalForm.name.trim(),

              position:
                approvalForm.position.trim() ||
                null,

              role:
                approvalForm.role,

              permissions:
                approvalForm.permissions,

              active:
                approvalForm.active,
            }),
          }
        );

        setPendingProfiles(
          (current) =>
            current.filter(
              (profile) =>
                profile.profile_id !==
                selectedProfile.profile_id
            )
        );

        setShowApproval(false);
        setSelectedProfile(null);

        setSuccess(
          "Voice profile approved and assigned successfully."
        );

        await loadDashboard();
      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : "Failed to approve voice profile."
        );
      } finally {
        setApproving(false);
      }
    };

  /* =========================================================
     OPEN EMPLOYEE MANAGEMENT
  ========================================================= */

  const openEmployee =
    async (
      employeeId: string
    ) => {
      setError("");
      setSuccess("");

      try {
        const data =
          await apiFetch(
            `/api/management/employees/${encodeURIComponent(
              employeeId
            )}`
          );

        const employee =
          data?.employee ||
          data;

        setSelectedEmployee(
          employee
        );

        setEditName(
          employee?.name || ""
        );

        setEditPosition(
          employee?.position || ""
        );

        setEditRole(
          employee?.role ||
            "EMPLOYEE"
        );

        setEditPermissions(
          extractPermissions(
            employee?.permissions
          )
        );

        setShowEdit(true);
      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : "Unable to load employee."
        );
      }
    };

  /* =========================================================
     TOGGLE EMPLOYEE PERMISSION
  ========================================================= */

  const togglePermission =
    (
      permission: string
    ) => {
      setEditPermissions(
        (current) => {
          if (
            current.includes(
              permission
            )
          ) {
            return current.filter(
              (item) =>
                item !==
                permission
            );
          }

          return [
            ...current,
            permission,
          ];
        }
      );
    };

  /* =========================================================
     SAVE EMPLOYEE
  ========================================================= */

  const saveEmployee =
    async () => {
      if (!selectedEmployee) {
        return;
      }

      setSaving(true);
      setError("");
      setSuccess("");

      try {
        await apiFetch(
          `/api/management/employees/${encodeURIComponent(
            selectedEmployee.employee_id
          )}`,
          {
            method: "PATCH",

            body: JSON.stringify({
              name:
                editName.trim(),

              position:
                editPosition.trim() ||
                null,

              role:
                editRole,

              permissions:
                editPermissions,
            }),
          }
        );

        setShowEdit(false);
        setSelectedEmployee(
          null
        );

        setSuccess(
          "Employee updated successfully."
        );

        await loadDashboard();
      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : "Failed to update employee."
        );
      } finally {
        setSaving(false);
      }
    };

  /* =========================================================
     ACTIVATE / DEACTIVATE
  ========================================================= */

  const changeStatus =
    async (
      employee: Employee
    ) => {
      const active =
        employee.active ===
          true ||
        employee.active === 1;

      setSaving(true);
      setError("");
      setSuccess("");

      try {
        await apiFetch(
          `/api/management/employees/${encodeURIComponent(
            employee.employee_id
          )}/status`,
          {
            method: "PATCH",

            body: JSON.stringify({
              active:
                !active,
            }),
          }
        );

        setSuccess(
          !active
            ? `${employee.name} is now active.`
            : `${employee.name} has been deactivated.`
        );

        await loadDashboard();
      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : "Failed to change status."
        );
      } finally {
        setSaving(false);
      }
    };

  /* =========================================================
     DELETE VOICE PROFILE
  ========================================================= */

  const deleteProfile =
    async () => {
      if (
        !selectedEmployee
          ?.voice_profile_id
      ) {
        setError(
          "No voice profile is attached to this employee."
        );

        return;
      }

      setSaving(true);
      setError("");
      setSuccess("");

      try {
        await apiFetch(
          `/api/management/profiles/${encodeURIComponent(
            selectedEmployee.voice_profile_id
          )}`,
          {
            method: "DELETE",
          }
        );

        setShowDelete(false);
        setShowEdit(false);
        setSelectedEmployee(
          null
        );

        setSuccess(
          "Voice profile deleted successfully."
        );

        await loadDashboard();
      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : "Failed to delete voice profile."
        );
      } finally {
        setSaving(false);
      }
    };

  /* =========================================================
     DELETE EMPLOYEE
  ========================================================= */

  const deleteEmployee =
    async () => {
      if (!selectedEmployee) {
        return;
      }

      setSaving(true);
      setError("");
      setSuccess("");

      try {
        await apiFetch(
          `/api/management/employees/${encodeURIComponent(
            selectedEmployee.employee_id
          )}`,
          {
            method: "DELETE",
          }
        );

        setShowDeleteEmployee(false);
        setShowEdit(false);
        setSelectedEmployee(null);

        setSuccess(
          `Employee "${selectedEmployee.name}" was deleted permanently.`
        );

        await loadDashboard();
      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : "Failed to delete employee."
        );
      } finally {
        setSaving(false);
      }
    };

  /* =========================================================
     HELPERS
  ========================================================= */

  const employeeIsActive =
    (
      employee: Employee
    ) =>
      employee.active ===
        true ||
      employee.active === 1;

  const accessClass =
    (
      active: boolean
    ) =>
      active
        ? "border-emerald-400/20 bg-emerald-400/[0.06] text-emerald-300"
        : "border-red-400/20 bg-red-400/[0.06] text-red-300";

  const profileClass =
    (
      status?: string | null
    ) => {
      const value =
        (
          status || ""
        ).toUpperCase();

      if (
        value === "ACTIVE" ||
        value === "APPROVED"
      ) {
        return "border-emerald-400/20 bg-emerald-400/[0.06] text-emerald-300";
      }

      if (
        value === "PENDING"
      ) {
        return "border-yellow-400/20 bg-yellow-400/[0.06] text-yellow-300";
      }

      return "border-white/10 bg-white/[0.03] text-white/40";
    };

  const pendingCount =
    pendingProfiles.length;

  /* =========================================================
     LOADING
  ========================================================= */

  if (loading) {
    return (
      <main className="min-h-screen bg-black text-white">
        <div className="flex min-h-screen items-center justify-center">
          <div className="text-center">
            <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full border border-cyan-400/30 bg-cyan-400/[0.05]">
              <span className="text-cyan-300">
                ◉
              </span>
            </div>

            <p className="mt-5 text-[10px] uppercase tracking-[0.35em] text-cyan-300/60">
              V3 Management
            </p>

            <p className="mt-3 text-sm text-white/40">
              Loading management data...
            </p>
          </div>
        </div>
      </main>
    );
  }

  /* =========================================================
     DASHBOARD
  ========================================================= */

  return (
    <main className="min-h-screen bg-black text-white">
      {/* Background glow */}
      <div className="pointer-events-none fixed inset-0 overflow-hidden">
        <div className="absolute left-1/2 top-0 h-[500px] w-[700px] -translate-x-1/2 rounded-full bg-cyan-400/[0.035] blur-3xl" />
      </div>

      <div className="relative mx-auto max-w-7xl px-6 py-8 lg:px-8">

        {/* =================================================
            HEADER
        ================================================= */}

        <header className="flex flex-col gap-5 border-b border-white/10 pb-7 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <div className="flex items-center gap-3">
              <div className="flex h-9 w-9 items-center justify-center rounded-full border border-cyan-400/30 bg-cyan-400/[0.05]">
                <span className="text-sm text-cyan-300">
                  ◉
                </span>
              </div>

              <div>
                <p className="text-[9px] uppercase tracking-[0.35em] text-cyan-300/60">
                  V3 Management
                </p>

                <h1 className="mt-1 text-2xl font-medium">
                  Admin Dashboard
                </h1>
              </div>
            </div>

            <p className="mt-3 text-sm text-white/35">
              Manage employees, voice identities,
              roles and access permissions.
            </p>
          </div>

          <div className="flex gap-3">
            <button
              onClick={() =>
                router.push("/")
              }
              className="rounded-full border border-white/10 bg-white/[0.025] px-4 py-2 text-xs text-white/50 transition hover:border-cyan-400/30 hover:text-cyan-300"
            >
              ← Assistant
            </button>

            <button
              onClick={() => {
                sessionStorage.removeItem(
                  "admin_authenticated"
                );

                sessionStorage.removeItem(
                  "management_auth"
                );

                router.replace("/admin");
              }}
              className="rounded-full border border-white/10 bg-white/[0.025] px-4 py-2 text-xs text-white/50 transition hover:border-red-400/30 hover:text-red-300"
            >
              Logout
            </button>
          </div>
        </header>

        {/* =================================================
            MESSAGES
        ================================================= */}

        {error && (
          <div className="mt-6 rounded-xl border border-red-400/20 bg-red-400/[0.05] px-5 py-4 text-sm text-red-300">
            {error}
          </div>
        )}

        {success && (
          <div className="mt-6 rounded-xl border border-emerald-400/20 bg-emerald-400/[0.05] px-5 py-4 text-sm text-emerald-300">
            {success}
          </div>
        )}

        {/* =================================================
            STATISTICS
        ================================================= */}

        <section className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
          <StatCard
            label="Employees"
            value={
              stats?.total_employees ??
              employees.length
            }
            description="Total users"
          />

          <StatCard
            label="Active"
            value={
              stats?.active_employees ??
              employees.filter(
                employeeIsActive
              ).length
            }
            description="Authorized users"
            accent
          />

          <StatCard
            label="Inactive"
            value={
              stats?.inactive_employees ??
              employees.filter(
                (employee) =>
                  !employeeIsActive(
                    employee
                  )
              ).length
            }
            description="Access disabled"
          />

          <StatCard
            label="Voice Profiles"
            value={
              stats?.total_profiles ??
              profiles.length
            }
            description="Registered voices"
          />

          <StatCard
            label="Pending"
            value={pendingCount}
            description="Awaiting approval"
            warning
          />
        </section>

        {/* =================================================
            QUICK PENDING ACTION
        ================================================= */}

        {pendingCount > 0 && (
          <section className="mt-8 rounded-2xl border border-yellow-400/15 bg-yellow-400/[0.025] p-5">
            <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <p className="text-[9px] uppercase tracking-[0.3em] text-yellow-300/60">
                  Requires Action
                </p>

                <h2 className="mt-2 text-lg">
                  {pendingCount} voice profile
                  {pendingCount !== 1
                    ? "s"
                    : ""}{" "}
                  waiting for approval
                </h2>

                <p className="mt-1 text-xs text-white/30">
                  Review the voice identity,
                  assign the employee and
                  choose RBAC access.
                </p>
              </div>

              <button
                onClick={() =>
                  setActiveTab(
                    "pending"
                  )
                }
                className="rounded-xl bg-white px-5 py-3 text-xs font-medium text-black transition hover:bg-cyan-100"
              >
                Review pending →
              </button>
            </div>
          </section>
        )}

        {/* =================================================
            TABS
        ================================================= */}

        <div className="mt-8 flex flex-wrap gap-2 border-b border-white/10 pb-3">
          <TabButton
            active={
              activeTab ===
              "employees"
            }
            onClick={() =>
              setActiveTab(
                "employees"
              )
            }
          >
            Employees
          </TabButton>

          <TabButton
            active={
              activeTab ===
              "pending"
            }
            onClick={() =>
              setActiveTab(
                "pending"
              )
            }
          >
            Pending Approvals

            {pendingCount > 0 && (
              <span className="ml-2 rounded-full border border-yellow-400/20 bg-yellow-400/[0.05] px-2 py-0.5 text-[9px] text-yellow-300">
                {pendingCount}
              </span>
            )}
          </TabButton>

          <TabButton
            active={
              activeTab ===
              "profiles"
            }
            onClick={() =>
              setActiveTab(
                "profiles"
              )
            }
          >
            Voice Profiles
          </TabButton>

          <TabButton
            active={
              activeTab ===
              "audit"
            }
            onClick={() =>
              setActiveTab(
                "audit"
              )
            }
          >
            Audit Logs
          </TabButton>
        </div>

        {/* =================================================
            PENDING TAB
        ================================================= */}

        {activeTab ===
          "pending" && (
          <section className="mt-6 overflow-hidden rounded-2xl border border-yellow-400/10 bg-white/[0.02]">
            <div className="border-b border-white/10 p-6">
              <p className="text-[9px] uppercase tracking-[0.3em] text-yellow-300/60">
                Requires Action
              </p>

              <h2 className="mt-2 text-lg">
                Pending voice approvals
              </h2>

              <p className="mt-2 text-xs text-white/30">
                Review a newly enrolled voice,
                assign the employee identity,
                position, role and permissions,
                then activate access.
              </p>
            </div>

            <div className="divide-y divide-white/[0.06]">
              {pendingProfiles.length ===
              0 ? (
                <div className="px-6 py-16 text-center">
                  <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full border border-emerald-400/20 bg-emerald-400/[0.04] text-emerald-300">
                    ✓
                  </div>

                  <p className="mt-4 text-sm text-white/40">
                    No pending voice profiles.
                  </p>

                  <p className="mt-2 text-xs text-white/20">
                    New enrollments will appear
                    here for approval.
                  </p>
                </div>
              ) : (
                pendingProfiles.map(
                  (profile) => (
                    <div
                      key={
                        profile.profile_id
                      }
                      className="flex flex-col gap-5 px-6 py-6 transition hover:bg-white/[0.02] lg:flex-row lg:items-center lg:justify-between"
                    >
                      <div>
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-mono text-xs text-cyan-300/80">
                            {
                              profile.profile_id
                            }
                          </span>

                          <span className="rounded-full border border-yellow-400/20 bg-yellow-400/[0.04] px-3 py-1 text-[9px] text-yellow-300">
                            {
                              profile.status ||
                              "PENDING"
                            }
                          </span>
                        </div>

                        <p className="mt-3 text-sm text-white/70">
                          {profile.name ||
                            "Unassigned identity"}
                        </p>

                        <div className="mt-2 flex flex-wrap gap-4 text-[10px] text-white/25">
                          <span>
                            Samples:{" "}
                            {profile.sample_count ??
                              0}
                          </span>

                          <span>
                            Employee:{" "}
                            {profile.employee_id ||
                              "Not assigned"}
                          </span>

                          {profile.created_at && (
                            <span>
                              {formatDate(
                                profile.created_at
                              )}
                            </span>
                          )}
                        </div>
                      </div>

                      <button
                        onClick={() =>
                          openApproval(
                            profile
                          )
                        }
                        className="rounded-xl border border-cyan-400/25 bg-cyan-400/[0.06] px-5 py-3 text-xs text-cyan-300 transition hover:border-cyan-400/50 hover:bg-cyan-400/[0.1]"
                      >
                        Review & Approve →
                      </button>
                    </div>
                  )
                )
              )}
            </div>
          </section>
        )}

        {/* =================================================
            EMPLOYEE TAB
        ================================================= */}

        {activeTab ===
          "employees" && (
          <section className="mt-6 overflow-hidden rounded-2xl border border-white/10 bg-white/[0.02]">
            <div className="flex flex-col gap-4 border-b border-white/10 p-6 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <p className="text-[9px] uppercase tracking-[0.3em] text-cyan-300/50">
                  Employee Directory
                </p>

                <h2 className="mt-2 text-lg">
                  All employees
                </h2>

                <p className="mt-1 text-xs text-white/25">
                  Full employee access and
                  RBAC management.
                </p>
              </div>

              <button
                onClick={
                  loadDashboard
                }
                className="rounded-full border border-white/10 bg-white/[0.03] px-4 py-2 text-xs text-white/50 transition hover:border-cyan-400/30 hover:text-cyan-300"
              >
                ↻ Refresh
              </button>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full min-w-[1000px] text-left">
                <thead>
                  <tr className="border-b border-white/10 text-[10px] uppercase tracking-wider text-white/25">
                    <th className="px-6 py-4">
                      Employee
                    </th>

                    <th className="px-6 py-4">
                      Position
                    </th>

                    <th className="px-6 py-4">
                      Role
                    </th>

                    <th className="px-6 py-4">
                      Voice
                    </th>

                    <th className="px-6 py-4">
                      Access
                    </th>

                    <th className="px-6 py-4 text-right">
                      Actions
                    </th>
                  </tr>
                </thead>

                <tbody>
                  {employees.length ===
                  0 ? (
                    <tr>
                      <td
                        colSpan={6}
                        className="px-6 py-16 text-center"
                      >
                        <p className="text-sm text-white/30">
                          No employees found.
                        </p>
                      </td>
                    </tr>
                  ) : (
                    employees.map(
                      (employee) => {
                        const active =
                          employeeIsActive(
                            employee
                          );

                        return (
                          <tr
                            key={
                              employee.employee_id
                            }
                            className="border-b border-white/[0.06] transition hover:bg-white/[0.025]"
                          >
                            <td className="px-6 py-5">
                              <div className="flex items-center gap-3">
                                <div className="flex h-9 w-9 items-center justify-center rounded-full border border-white/10 bg-white/[0.04] text-xs text-cyan-300">
                                  {(
                                    employee.name ||
                                    "?"
                                  )
                                    .charAt(
                                      0
                                    )
                                    .toUpperCase()}
                                </div>

                                <div>
                                  <p className="text-sm text-white/85">
                                    {
                                      employee.name
                                    }
                                  </p>

                                  <p className="mt-1 font-mono text-[10px] text-white/25">
                                    {
                                      employee.employee_id
                                    }
                                  </p>
                                </div>
                              </div>
                            </td>

                            <td className="px-6 py-5">
                              <p className="text-sm text-white/55">
                                {employee.position ||
                                  "—"}
                              </p>
                            </td>

                            <td className="px-6 py-5">
                              <span className="rounded-full border border-cyan-400/15 bg-cyan-400/[0.04] px-3 py-1 text-[10px] text-cyan-300">
                                {employee.role ||
                                  "EMPLOYEE"}
                              </span>
                            </td>

                            <td className="px-6 py-5">
                              {employee.voice_profile_id ? (
                                <div>
                                  <p className="font-mono text-[10px] text-white/50">
                                    {
                                      employee.voice_profile_id
                                    }
                                  </p>

                                  <span
                                    className={`mt-2 inline-block rounded-full border px-2 py-1 text-[9px] ${profileClass(
                                      employee.voice_profile_status ?? undefined
                                    )}`}
                                  >
                                    {employee.voice_profile_status ||
                                      "REGISTERED"}
                                  </span>
                                </div>
                              ) : (
                                <span className="text-xs text-white/20">
                                  No profile
                                </span>
                              )}
                            </td>

                            <td className="px-6 py-5">
                              <span
                                className={`rounded-full border px-3 py-1 text-[10px] ${accessClass(
                                  active
                                )}`}
                              >
                                {active
                                  ? "ACTIVE"
                                  : "INACTIVE"}
                              </span>
                            </td>

                            <td className="px-6 py-5">
                              <div className="flex justify-end gap-2">
                                <button
                                  onClick={() =>
                                    openEmployee(
                                      employee.employee_id
                                    )
                                  }
                                  className="rounded-lg border border-white/10 bg-white/[0.03] px-3 py-2 text-[10px] text-white/55 transition hover:border-cyan-400/30 hover:text-cyan-300"
                                >
                                  Manage
                                </button>

                                <button
                                  disabled={
                                    saving
                                  }
                                  onClick={() =>
                                    changeStatus(
                                      employee
                                    )
                                  }
                                  className={`rounded-lg border px-3 py-2 text-[10px] transition ${
                                    active
                                      ? "border-red-400/15 text-red-300/60 hover:border-red-400/30 hover:text-red-300"
                                      : "border-emerald-400/15 text-emerald-300/60 hover:border-emerald-400/30 hover:text-emerald-300"
                                  }`}
                                >
                                  {active
                                    ? "Disable"
                                    : "Activate"}
                                </button>
                              </div>
                            </td>
                          </tr>
                        );
                      }
                    )
                  )}
                </tbody>
              </table>
            </div>
          </section>
        )}

        {/* =================================================
            VOICE PROFILES TAB
        ================================================= */}

        {activeTab ===
          "profiles" && (
          <section className="mt-6 overflow-hidden rounded-2xl border border-white/10 bg-white/[0.02]">
            <div className="border-b border-white/10 p-6">
              <p className="text-[9px] uppercase tracking-[0.3em] text-cyan-300/50">
                Voice Identity Registry
              </p>

              <h2 className="mt-2 text-lg">
                All voice profiles
              </h2>

              <p className="mt-2 text-xs text-white/30">
                Every registered voice identity
                in the system.
              </p>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full min-w-[1000px] text-left">
                <thead>
                  <tr className="border-b border-white/10 text-[10px] uppercase tracking-wider text-white/25">
                    <th className="px-6 py-4">
                      Profile
                    </th>

                    <th className="px-6 py-4">
                      Employee
                    </th>

                    <th className="px-6 py-4">
                      Position
                    </th>

                    <th className="px-6 py-4">
                      Role
                    </th>

                    <th className="px-6 py-4">
                      Status
                    </th>

                    <th className="px-6 py-4">
                      Samples
                    </th>

                    <th className="px-6 py-4 text-right">
                      Action
                    </th>
                  </tr>
                </thead>

                <tbody>
                  {profiles.length ===
                  0 ? (
                    <tr>
                      <td
                        colSpan={7}
                        className="px-6 py-16 text-center text-sm text-white/30"
                      >
                        No voice profiles found.
                      </td>
                    </tr>
                  ) : (
                    profiles.map(
                      (profile) => (
                        <tr
                          key={
                            profile.profile_id
                          }
                          className="border-b border-white/[0.06] transition hover:bg-white/[0.025]"
                        >
                          <td className="px-6 py-5">
                            <p className="font-mono text-xs text-cyan-300/70">
                              {
                                profile.profile_id
                              }
                            </p>

                            <p className="mt-1 text-[10px] text-white/20">
                              {profile.employee_id ||
                                "Unassigned"}
                            </p>
                          </td>

                          <td className="px-6 py-5">
                            <p className="text-sm text-white/70">
                              {profile.name ||
                                "Unassigned"}
                            </p>
                          </td>

                          <td className="px-6 py-5">
                            <p className="text-xs text-white/45">
                              {profile.position ||
                                "—"}
                            </p>
                          </td>

                          <td className="px-6 py-5">
                            <span className="text-xs text-white/50">
                              {profile.role ||
                                "—"}
                            </span>
                          </td>

                          <td className="px-6 py-5">
                            <span
                              className={`rounded-full border px-3 py-1 text-[10px] ${profileClass(
                                profile.status
                              )}`}
                            >
                              {profile.status ||
                                "UNKNOWN"}
                            </span>
                          </td>

                          <td className="px-6 py-5">
                            <span className="text-xs text-white/45">
                              {profile.sample_count ??
                                0}
                            </span>
                          </td>

                          <td className="px-6 py-5 text-right">
                            {profile.employee_id ? (
                              <button
                                onClick={() =>
                                  openEmployee(
                                    profile.employee_id as string
                                  )
                                }
                                className="rounded-lg border border-white/10 bg-white/[0.03] px-3 py-2 text-[10px] text-white/50 transition hover:border-cyan-400/30 hover:text-cyan-300"
                              >
                                Manage
                              </button>
                            ) : (
                              <span className="text-[10px] text-white/20">
                                Unassigned
                              </span>
                            )}
                          </td>
                        </tr>
                      )
                    )
                  )}
                </tbody>
              </table>
            </div>
          </section>
        )}

        {/* =================================================
            AUDIT LOG TAB
        ================================================= */}

        {activeTab ===
          "audit" && (
          <section className="mt-6 rounded-2xl border border-white/10 bg-white/[0.02]">
            <div className="border-b border-white/10 p-6">
              <p className="text-[9px] uppercase tracking-[0.3em] text-cyan-300/50">
                Security History
              </p>

              <h2 className="mt-2 text-lg">
                Audit logs
              </h2>
            </div>

            <div className="divide-y divide-white/[0.06]">
              {logs.length ===
              0 ? (
                <div className="px-6 py-16 text-center text-sm text-white/30">
                  No audit events found.
                </div>
              ) : (
                logs.map(
                  (log, index) => (
                    <div
                      key={String(
                        log.id ??
                          index
                      )}
                      className="px-6 py-5 transition hover:bg-white/[0.02]"
                    >
                      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                        <div>
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="rounded-full border border-cyan-400/15 bg-cyan-400/[0.04] px-3 py-1 text-[9px] text-cyan-300">
                              {log.event ||
                                "EVENT"}
                            </span>

                            {log.employee_id && (
                              <span className="font-mono text-[10px] text-white/25">
                                {
                                  log.employee_id
                                }
                              </span>
                            )}
                          </div>

                          {log.name && (
                            <p className="mt-2 text-sm text-white/55">
                              {
                                log.name
                              }
                            </p>
                          )}

                          {log.details && (
                            <p className="mt-2 max-w-3xl break-all text-xs text-white/30">
                              {
                                log.details
                              }
                            </p>
                          )}
                        </div>

                        <span className="whitespace-nowrap text-[10px] text-white/20">
                          {formatDate(
                            log.created_at
                          )}
                        </span>
                      </div>
                    </div>
                  )
                )
              )}
            </div>
          </section>
        )}
      </div>

      {/* =====================================================
          APPROVAL MODAL
      ===================================================== */}

      {showApproval &&
        selectedProfile && (
          <div className="fixed inset-0 z-[70] flex items-center justify-center bg-black/85 px-4 py-8 backdrop-blur-md">
            <div className="max-h-[92vh] w-full max-w-2xl overflow-y-auto rounded-3xl border border-white/10 bg-[#080a0a] shadow-2xl">

              <div className="sticky top-0 z-10 flex items-center justify-between border-b border-white/10 bg-[#080a0a]/95 px-6 py-5 backdrop-blur-xl">
                <div>
                  <p className="text-[9px] uppercase tracking-[0.3em] text-yellow-300/60">
                    Voice Approval
                  </p>

                  <h2 className="mt-2 text-xl">
                    Approve & assign profile
                  </h2>

                  <p className="mt-1 font-mono text-[10px] text-white/25">
                    {
                      selectedProfile.profile_id
                    }
                  </p>
                </div>

                <button
                  onClick={
                    closeApproval
                  }
                  disabled={
                    approving
                  }
                  className="flex h-9 w-9 items-center justify-center rounded-full border border-white/10 text-white/40 transition hover:border-white/20 hover:text-white disabled:opacity-40"
                >
                  ×
                </button>
              </div>

              <div className="space-y-7 p-6">

                {/* Identity */}

                <div>
                  <p className="mb-4 text-[10px] uppercase tracking-[0.25em] text-white/30">
                    Identity
                  </p>

                  <div className="grid gap-5 sm:grid-cols-2">
                    <Field
                      label="Employee ID"
                      value={
                        approvalForm.employee_id
                      }
                      onChange={(
                        value
                      ) =>
                        setApprovalForm(
                          (
                            current
                          ) => ({
                            ...current,
                            employee_id:
                              value,
                          })
                        )
                      }
                      placeholder="EMP001"
                    />

                    <Field
                      label="Profile / employee name"
                      value={
                        approvalForm.name
                      }
                      onChange={(
                        value
                      ) =>
                        setApprovalForm(
                          (
                            current
                          ) => ({
                            ...current,
                            name: value,
                          })
                        )
                      }
                      placeholder="Anurag Ahirrao"
                    />

                    <Field
                      label="Position"
                      value={
                        approvalForm.position
                      }
                      onChange={(
                        value
                      ) =>
                        setApprovalForm(
                          (
                            current
                          ) => ({
                            ...current,
                            position:
                              value,
                          })
                        )
                      }
                      placeholder="CEO / Manager / Engineer"
                    />
                  </div>
                </div>

                {/* Role */}

                <div>
                  <p className="mb-4 text-[10px] uppercase tracking-[0.25em] text-white/30">
                    RBAC Role
                  </p>

                  <div className="grid grid-cols-3 gap-3">
                    {[
                      "CEO",
                      "MANAGER",
                      "EMPLOYEE",
                    ].map(
                      (role) => (
                        <button
                          key={role}
                          onClick={() =>
                            setApprovalForm(
                              (
                                current
                              ) => ({
                                ...current,
                                role,
                              })
                            )
                          }
                          className={`rounded-xl border px-4 py-4 text-xs transition ${
                            approvalForm.role ===
                            role
                              ? "border-cyan-400/40 bg-cyan-400/[0.08] text-cyan-300"
                              : "border-white/10 bg-white/[0.02] text-white/40 hover:border-white/20 hover:text-white/70"
                          }`}
                        >
                          {role}
                        </button>
                      )
                    )}
                  </div>
                </div>

                {/* Permissions */}

                <div>
                  <div className="mb-4 flex items-center justify-between">
                    <div>
                      <p className="text-[10px] uppercase tracking-[0.25em] text-white/30">
                        Permissions
                      </p>

                      <p className="mt-1 text-xs text-white/20">
                        Choose exactly what this
                        employee can access.
                      </p>
                    </div>

                    <span className="text-[10px] text-cyan-300/50">
                      {
                        approvalForm
                          .permissions
                          .length
                      }{" "}
                      selected
                    </span>
                  </div>

                  {permissions.length ===
                  0 ? (
                    <div className="rounded-xl border border-yellow-400/10 bg-yellow-400/[0.03] p-5 text-xs text-yellow-300/70">
                      No permissions were
                      returned by the backend.
                    </div>
                  ) : (
                    <div className="grid gap-2 sm:grid-cols-2">
                      {permissions.map(
                        (
                          permission
                        ) => {
                          const selected =
                            approvalForm.permissions.includes(
                              permission
                            );

                          return (
                            <button
                              key={
                                permission
                              }
                              onClick={() =>
                                toggleApprovalPermission(
                                  permission
                                )
                              }
                              className={`flex items-center justify-between rounded-xl border px-4 py-3 text-left transition ${
                                selected
                                  ? "border-cyan-400/30 bg-cyan-400/[0.06]"
                                  : "border-white/10 bg-white/[0.02] hover:border-white/20"
                              }`}
                            >
                              <span
                                className={`text-xs ${
                                  selected
                                    ? "text-cyan-300"
                                    : "text-white/40"
                                }`}
                              >
                                {
                                  permission
                                }
                              </span>

                              <span
                                className={`flex h-5 w-5 items-center justify-center rounded-md border text-[10px] ${
                                  selected
                                    ? "border-cyan-400/40 bg-cyan-400/10 text-cyan-300"
                                    : "border-white/10 text-transparent"
                                }`}
                              >
                                ✓
                              </span>
                            </button>
                          );
                        }
                      )}
                    </div>
                  )}
                </div>

                {/* Access */}

                <div className="flex items-center justify-between rounded-2xl border border-white/10 bg-white/[0.02] p-5">
                  <div>
                    <p className="text-xs text-white/65">
                      Access status
                    </p>

                    <p className="mt-1 text-[10px] text-white/25">
                      Enable voice access immediately
                      after approval.
                    </p>
                  </div>

                  <button
                    onClick={() =>
                      setApprovalForm(
                        (current) => ({
                          ...current,
                          active:
                            !current.active,
                        })
                      )
                    }
                    className={`rounded-full border px-4 py-2 text-[10px] transition ${
                      approvalForm.active
                        ? "border-emerald-400/25 bg-emerald-400/[0.06] text-emerald-300"
                        : "border-red-400/20 bg-red-400/[0.05] text-red-300"
                    }`}
                  >
                    {approvalForm.active
                      ? "ACTIVE"
                      : "INACTIVE"}
                  </button>
                </div>

                {/* Actions */}

                <div className="flex flex-col-reverse gap-3 border-t border-white/10 pt-6 sm:flex-row sm:justify-end">
                  <button
                    onClick={
                      closeApproval
                    }
                    disabled={
                      approving
                    }
                    className="rounded-xl border border-white/10 px-5 py-3 text-xs text-white/50 transition hover:border-white/20 hover:text-white disabled:opacity-40"
                  >
                    Cancel
                  </button>

                  <button
                    disabled={
                      approving
                    }
                    onClick={
                      approveProfile
                    }
                    className="rounded-xl bg-white px-6 py-3 text-xs font-medium text-black transition hover:bg-cyan-100 disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    {approving
                      ? "Approving..."
                      : "Approve profile"}
                  </button>
                </div>
              </div>
            </div>
          </div>
        )}

      {/* =====================================================
          EMPLOYEE MANAGEMENT MODAL
      ===================================================== */}

      {showEdit &&
        selectedEmployee && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 px-4 py-8 backdrop-blur-md">
            <div className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-3xl border border-white/10 bg-[#080a0a] shadow-2xl">

              <div className="sticky top-0 z-10 flex items-center justify-between border-b border-white/10 bg-[#080a0a]/95 px-6 py-5 backdrop-blur-xl">
                <div>
                  <p className="text-[9px] uppercase tracking-[0.3em] text-cyan-300/60">
                    Employee Management
                  </p>

                  <h2 className="mt-2 text-xl">
                    Manage employee
                  </h2>

                  <p className="mt-1 font-mono text-[10px] text-white/25">
                    {
                      selectedEmployee.employee_id
                    }
                  </p>
                </div>

                <button
                  onClick={() => {
                    setShowEdit(
                      false
                    );
                    setSelectedEmployee(
                      null
                    );
                  }}
                  className="flex h-9 w-9 items-center justify-center rounded-full border border-white/10 text-white/40 transition hover:border-white/20 hover:text-white"
                >
                  ×
                </button>
              </div>

              <div className="space-y-7 p-6">

                {/* Identity */}

                <div>
                  <p className="mb-4 text-[10px] uppercase tracking-[0.25em] text-white/30">
                    Identity
                  </p>

                  <div className="grid gap-5 sm:grid-cols-2">
                    <Field
                      label="Employee name"
                      value={
                        editName
                      }
                      onChange={
                        setEditName
                      }
                      placeholder="Employee name"
                    />

                    <Field
                      label="Position"
                      value={
                        editPosition
                      }
                      onChange={
                        setEditPosition
                      }
                      placeholder="CEO / Manager / Engineer"
                    />
                  </div>
                </div>

                {/* Role */}

                <div>
                  <p className="mb-4 text-[10px] uppercase tracking-[0.25em] text-white/30">
                    RBAC Role
                  </p>

                  <div className="grid grid-cols-3 gap-3">
                    {[
                      "CEO",
                      "MANAGER",
                      "EMPLOYEE",
                    ].map(
                      (role) => (
                        <button
                          key={role}
                          onClick={() =>
                            setEditRole(
                              role
                            )
                          }
                          className={`rounded-xl border px-4 py-4 text-xs transition ${
                            editRole ===
                            role
                              ? "border-cyan-400/40 bg-cyan-400/[0.08] text-cyan-300"
                              : "border-white/10 bg-white/[0.02] text-white/40 hover:border-white/20 hover:text-white/70"
                          }`}
                        >
                          {role}
                        </button>
                      )
                    )}
                  </div>
                </div>

                {/* Permissions */}

                <div>
                  <div className="mb-4 flex items-center justify-between">
                    <div>
                      <p className="text-[10px] uppercase tracking-[0.25em] text-white/30">
                        Permissions
                      </p>

                      <p className="mt-1 text-xs text-white/20">
                        Select what this employee
                        can access.
                      </p>
                    </div>

                    <span className="text-[10px] text-cyan-300/50">
                      {
                        editPermissions.length
                      }{" "}
                      selected
                    </span>
                  </div>

                  {permissions.length ===
                  0 ? (
                    <div className="rounded-xl border border-yellow-400/10 bg-yellow-400/[0.03] p-5">
                      <p className="text-xs text-yellow-300/70">
                        No permissions were
                        returned by the backend.
                      </p>

                      <p className="mt-2 text-[10px] text-white/25">
                        The dashboard is still
                        working; there are simply
                        no permission items to
                        display.
                      </p>
                    </div>
                  ) : (
                    <div className="grid gap-2 sm:grid-cols-2">
                      {permissions.map(
                        (
                          permission
                        ) => {
                          const selected =
                            editPermissions.includes(
                              permission
                            );

                          return (
                            <button
                              key={
                                permission
                              }
                              onClick={() =>
                                togglePermission(
                                  permission
                                )
                              }
                              className={`flex items-center justify-between rounded-xl border px-4 py-3 text-left transition ${
                                selected
                                  ? "border-cyan-400/30 bg-cyan-400/[0.06]"
                                  : "border-white/10 bg-white/[0.02] hover:border-white/20"
                              }`}
                            >
                              <span
                                className={`text-xs ${
                                  selected
                                    ? "text-cyan-300"
                                    : "text-white/40"
                                }`}
                              >
                                {
                                  permission
                                }
                              </span>

                              <span
                                className={`flex h-5 w-5 items-center justify-center rounded-md border text-[10px] ${
                                  selected
                                    ? "border-cyan-400/40 bg-cyan-400/10 text-cyan-300"
                                    : "border-white/10 text-transparent"
                                }`}
                              >
                                ✓
                              </span>
                            </button>
                          );
                        }
                      )}
                    </div>
                  )}
                </div>

                {/* Voice identity */}

                <div className="rounded-2xl border border-white/10 bg-white/[0.02] p-5">
                  <p className="text-[10px] uppercase tracking-[0.25em] text-white/30">
                    Voice Identity
                  </p>

                  <div className="mt-4 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
                    <div>
                      <p className="font-mono text-xs text-cyan-300/70">
                        {
                          selectedEmployee.voice_profile_id ||
                          "No voice profile"
                        }
                      </p>

                      {selectedEmployee.voice_profile_status && (
                        <span
                          className={`mt-2 inline-block rounded-full border px-3 py-1 text-[9px] ${profileClass(
                            selectedEmployee.voice_profile_status
                          )}`}
                        >
                          {
                            selectedEmployee.voice_profile_status
                          }
                        </span>
                      )}
                    </div>

                    {selectedEmployee.voice_profile_id && (
                      <button
                        onClick={() =>
                          setShowDelete(
                            true
                          )
                        }
                        className="rounded-lg border border-red-400/15 px-3 py-2 text-[10px] text-red-300/60 transition hover:border-red-400/30 hover:text-red-300"
                      >
                        Delete voice profile
                      </button>
                    )}
                  </div>
                </div>

                {/* Danger Zone */}

                <div className="rounded-2xl border border-red-400/15 bg-red-400/[0.025] p-5">
                  <p className="text-[10px] uppercase tracking-[0.25em] text-red-300/60">
                    Danger Zone
                  </p>

                  <h3 className="mt-3 text-sm text-white/75">
                    Delete employee
                  </h3>

                  <p className="mt-2 text-xs leading-5 text-white/30">
                    Permanently remove this employee and
                    their associated voice identity.
                    This action cannot be undone.
                  </p>

                  <button
                    onClick={() =>
                      setShowDeleteEmployee(true)
                    }
                    disabled={saving}
                    className="mt-5 rounded-lg border border-red-400/20 bg-red-400/[0.04] px-4 py-2.5 text-[10px] text-red-300/70 transition hover:border-red-400/40 hover:bg-red-400/[0.08] hover:text-red-300 disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    Delete Employee
                  </button>
                </div>

                {/* Save */}

                <div className="flex flex-col-reverse gap-3 border-t border-white/10 pt-6 sm:flex-row sm:justify-end">
                  <button
                    onClick={() => {
                      setShowEdit(
                        false
                      );
                      setSelectedEmployee(
                        null
                      );
                    }}
                    className="rounded-xl border border-white/10 px-5 py-3 text-xs text-white/50 transition hover:border-white/20 hover:text-white"
                  >
                    Cancel
                  </button>

                  <button
                    disabled={
                      saving
                    }
                    onClick={
                      saveEmployee
                    }
                    className="rounded-xl bg-white px-6 py-3 text-xs font-medium text-black transition hover:bg-cyan-100 disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    {saving
                      ? "Saving..."
                      : "Save changes"}
                  </button>
                </div>
              </div>
            </div>
          </div>
        )}

      {/* =====================================================
          DELETE VOICE PROFILE MODAL
      ===================================================== */}

      {showDelete &&
        selectedEmployee && (
          <div className="fixed inset-0 z-[60] flex items-center justify-center bg-black/85 px-4 backdrop-blur-md">
            <div className="w-full max-w-md rounded-3xl border border-red-400/20 bg-[#080909] p-7 shadow-2xl">

              <div className="flex h-12 w-12 items-center justify-center rounded-full border border-red-400/20 bg-red-400/[0.05] text-red-300">
                !
              </div>

              <h3 className="mt-5 text-xl">
                Delete voice profile?
              </h3>

              <p className="mt-3 text-sm leading-6 text-white/35">
                This removes the registered
                voice profile. The employee
                record itself will remain.
              </p>

              <div className="mt-5 rounded-xl border border-white/10 bg-white/[0.02] p-4">
                <p className="text-[9px] uppercase tracking-[0.25em] text-white/25">
                  Profile
                </p>

                <p className="mt-2 font-mono text-xs text-red-300/70">
                  {
                    selectedEmployee.voice_profile_id
                  }
                </p>
              </div>

              <div className="mt-6 flex gap-3">
                <button
                  onClick={() =>
                    setShowDelete(
                      false
                    )
                  }
                  className="flex-1 rounded-xl border border-white/10 px-4 py-3 text-xs text-white/50 transition hover:text-white"
                >
                  Cancel
                </button>

                <button
                  disabled={
                    saving
                  }
                  onClick={
                    deleteProfile
                  }
                  className="flex-1 rounded-xl bg-red-500/90 px-4 py-3 text-xs font-medium text-white transition hover:bg-red-500 disabled:opacity-50"
                >
                  {saving
                    ? "Deleting..."
                    : "Delete profile"}
                </button>
              </div>
            </div>
          </div>
        )}

      {/* =====================================================
          DELETE EMPLOYEE MODAL
      ===================================================== */}

      {showDeleteEmployee &&
        selectedEmployee && (
          <div className="fixed inset-0 z-[80] flex items-center justify-center bg-black/90 px-4 backdrop-blur-md">
            <div className="w-full max-w-md rounded-3xl border border-red-400/20 bg-[#080909] p-7 shadow-2xl">

              <div className="flex h-12 w-12 items-center justify-center rounded-full border border-red-400/20 bg-red-400/[0.05] text-red-300">
                !
              </div>

              <p className="mt-5 text-[9px] uppercase tracking-[0.3em] text-red-300/60">
                Permanent Action
              </p>

              <h3 className="mt-2 text-xl">
                Delete employee?
              </h3>

              <p className="mt-3 text-sm leading-6 text-white/35">
                This will permanently remove the
                employee and their associated voice
                identity.
              </p>

              <div className="mt-5 space-y-3 rounded-2xl border border-white/10 bg-white/[0.02] p-5">
                <div>
                  <p className="text-[9px] uppercase tracking-[0.2em] text-white/25">
                    Employee
                  </p>

                  <p className="mt-1 text-sm text-white/75">
                    {selectedEmployee.name}
                  </p>
                </div>

                <div>
                  <p className="text-[9px] uppercase tracking-[0.2em] text-white/25">
                    Employee ID
                  </p>

                  <p className="mt-1 font-mono text-xs text-cyan-300/70">
                    {selectedEmployee.employee_id}
                  </p>
                </div>

                <div>
                  <p className="text-[9px] uppercase tracking-[0.2em] text-white/25">
                    Voice Profile
                  </p>

                  <p className="mt-1 font-mono text-xs text-white/40">
                    {selectedEmployee.voice_profile_id ||
                      "No voice profile"}
                  </p>
                </div>
              </div>

              <div className="mt-5 rounded-xl border border-red-400/10 bg-red-400/[0.03] p-4">
                <p className="text-xs leading-5 text-red-300/70">
                  This action cannot be undone. The employee
                  will disappear from the employee directory
                  and their associated voice identity will be
                  removed.
                </p>
              </div>

              <div className="mt-6 flex gap-3">
                <button
                  disabled={saving}
                  onClick={() =>
                    setShowDeleteEmployee(false)
                  }
                  className="flex-1 rounded-xl border border-white/10 px-4 py-3 text-xs text-white/50 transition hover:border-white/20 hover:text-white disabled:opacity-40"
                >
                  Cancel
                </button>

                <button
                  disabled={saving}
                  onClick={deleteEmployee}
                  className="flex-1 rounded-xl bg-red-500/90 px-4 py-3 text-xs font-medium text-white transition hover:bg-red-500 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  {saving
                    ? "Deleting..."
                    : "Delete Employee"}
                </button>
              </div>
            </div>
          </div>
        )}
    </main>
  );
}

/* =========================================================
   STAT CARD
========================================================= */

function StatCard({
  label,
  value,
  description,
  accent = false,
  warning = false,
}: {
  label: string;
  value: number;
  description: string;
  accent?: boolean;
  warning?: boolean;
}) {
  return (
    <div className="rounded-2xl border border-white/10 bg-white/[0.02] p-5 transition hover:border-white/15 hover:bg-white/[0.03]">
      <p className="text-[10px] uppercase tracking-wider text-white/30">
        {label}
      </p>

      <p
        className={`mt-3 text-3xl font-light ${
          accent
            ? "text-cyan-300"
            : warning
            ? "text-yellow-300"
            : "text-white"
        }`}
      >
        {value}
      </p>

      <p className="mt-2 text-[10px] text-white/20">
        {description}
      </p>
    </div>
  );
}

/* =========================================================
   TAB BUTTON
========================================================= */

function TabButton({
  children,
  active,
  onClick,
}: {
  children: ReactNode;
  active: boolean;
  onClick: () => void;
}) {
  return (
    <button
      onClick={onClick}
      className={`rounded-full px-4 py-2 text-xs transition ${
        active
          ? "border border-cyan-400/30 bg-cyan-400/[0.06] text-cyan-300"
          : "border border-transparent text-white/35 hover:text-white/70"
      }`}
    >
      {children}
    </button>
  );
}

/* =========================================================
   INPUT FIELD
========================================================= */

function Field({
  label,
  value,
  onChange,
  placeholder,
}: {
  label: string;
  value: string;
  onChange: (
    value: string
  ) => void;
  placeholder: string;
}) {
  return (
    <div>
      <label className="mb-2 block text-xs text-white/40">
        {label}
      </label>

      <input
        value={value}
        onChange={(event) =>
          onChange(
            event.target.value
          )
        }
        placeholder={
          placeholder
        }
        className="w-full rounded-xl border border-white/10 bg-white/[0.03] px-4 py-3 text-sm text-white outline-none transition placeholder:text-white/15 focus:border-cyan-400/40 focus:bg-white/[0.05]"
      />
    </div>
  );
}

/* =========================================================
   DATE
========================================================= */

function formatDate(
  value?: string
) {
  if (!value) {
    return "—";
  }

  const date =
    new Date(value);

  if (
    Number.isNaN(
      date.getTime()
    )
  ) {
    return value;
  }

  return date.toLocaleString();
}