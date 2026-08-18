"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

export default function AdminPage() {
  const router = useRouter();

  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  const handleLogin = (e: React.FormEvent) => {
    e.preventDefault();

    // Temporary V3 admin credentials
    if (username === "alpha" && password === "1310") {
      // Create the HTTP Basic Authentication value
      const managementAuth = btoa(
        `${username}:${password}`
      );

      // Store admin session
      sessionStorage.setItem(
        "admin_authenticated",
        "true"
      );

      // Store management API authentication
      sessionStorage.setItem(
        "management_auth",
        managementAuth
      );

      // Go to dashboard
      router.push("/admin/dashboard");
    } else {
      setError("Invalid username or password");
    }
  };

  return (
    <main className="min-h-screen bg-black text-white flex items-center justify-center px-6">
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        <div className="absolute left-1/2 top-1/3 h-80 w-80 -translate-x-1/2 rounded-full bg-cyan-400/[0.06] blur-3xl" />
      </div>

      <div className="relative w-full max-w-md">

        {/* Header */}
        <div className="mb-8 text-center">

          <div className="mx-auto mb-5 flex h-14 w-14 items-center justify-center rounded-full border border-cyan-400/30 bg-cyan-400/[0.06]">
            <span className="text-xl text-cyan-300">
              ◉
            </span>
          </div>

          <p className="mb-3 text-[10px] uppercase tracking-[0.35em] text-cyan-300/70">
            Secure Management
          </p>

          <h1 className="text-3xl font-medium tracking-tight">
            Admin access.
          </h1>

          <p className="mt-3 text-sm text-white/40">
            Sign in to manage voice profiles and permissions.
          </p>

        </div>

        {/* Login Card */}
        <form
          onSubmit={handleLogin}
          className="rounded-3xl border border-white/10 bg-white/[0.025] p-8 shadow-2xl backdrop-blur-xl"
        >

          <div className="space-y-5">

            {/* Username */}
            <div>

              <label className="mb-2 block text-xs text-white/50">
                Username
              </label>

              <input
                type="text"
                value={username}
                onChange={(e) => {
                  setUsername(e.target.value);
                  setError("");
                }}
                placeholder="Enter username"
                autoComplete="username"
                className="w-full rounded-xl border border-white/10 bg-white/[0.04] px-4 py-3 text-sm text-white outline-none transition placeholder:text-white/20 focus:border-cyan-400/40 focus:bg-white/[0.06]"
              />

            </div>

            {/* Password */}
            <div>

              <label className="mb-2 block text-xs text-white/50">
                Password
              </label>

              <input
                type="password"
                value={password}
                onChange={(e) => {
                  setPassword(e.target.value);
                  setError("");
                }}
                placeholder="Enter password"
                autoComplete="current-password"
                className="w-full rounded-xl border border-white/10 bg-white/[0.04] px-4 py-3 text-sm text-white outline-none transition placeholder:text-white/20 focus:border-cyan-400/40 focus:bg-white/[0.06]"
              />

            </div>

            {/* Error */}
            {error && (
              <div className="rounded-xl border border-red-400/20 bg-red-400/[0.05] px-4 py-3 text-xs text-red-300">
                {error}
              </div>
            )}

            {/* Login */}
            <button
              type="submit"
              className="w-full rounded-xl bg-white px-4 py-3 text-sm font-medium text-black transition-all duration-300 hover:bg-cyan-100 hover:shadow-[0_0_30px_rgba(34,211,238,0.15)]"
            >
              Sign in
            </button>

          </div>

        </form>

        {/* Back */}
        <button
          onClick={() => router.push("/")}
          className="mx-auto mt-6 block text-xs text-white/30 transition hover:text-cyan-300"
        >
          ← Return to Assistant
        </button>

        <p className="mt-8 text-center text-[10px] uppercase tracking-[0.25em] text-white/20">
          V3 • Voice RBAC Management
        </p>

      </div>
    </main>
  );
}