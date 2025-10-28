"use client";

import { useRouter } from "next/navigation";
import React, { useState } from "react";
import Image from "next/image";
import Header from "@/components/Header";
import { API_BASE_URL } from "@/lib/apiConfig";

const API_BASE = API_BASE_URL;

export default function Home() {
  const router = useRouter();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const res = await fetch(`${API_BASE}/user_management/login/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password }),
        credentials: "include",
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data?.error || "Login failed");
      }
      localStorage.setItem("authUser", JSON.stringify(data));
      router.push("/oms-dashboard");
    } catch (err: any) {
      setError(err.message || "Login failed");
    } finally {
      setSubmitting(false);
    }
  };

  // Guest login handler
  const handleGuestLogin = async () => {
    setError(null);
    setSubmitting(true);
    try {
      const res = await fetch(`${API_BASE}/user_management/guest-login/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data?.error || "Guest login failed");
      }
      localStorage.setItem("authUser", JSON.stringify(data));
      router.push("/oms-dashboard");
    } catch (err: any) {
      setError(err.message || "Guest login failed");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen text-gray-900 relative flex flex-col">
      {/* Background image with gradient overlay */}
      <div className="fixed inset-0 -z-10">
        <Image
          src="/image-2.jpg"
          alt="Background"
          fill
          priority
          className="object-cover"
        />
        <div className="absolute inset-0 bg-gradient-to-t from-black/30 via-black/10 to-transparent" />
      </div>

      <Header variant="login" />

      {/* Main container */}
      <div className="flex flex-1 items-center justify-center px-4">
        <div className="w-full max-w-sm">
          {/* Compact login card */}
          <div className="bg-white/95 rounded-xl shadow-lg border border-gray-200 p-6 backdrop-blur-sm">
            <h1 className="text-xl font-semibold text-center mb-1 text-gray-800">
              Welcome Back
            </h1>

            <form onSubmit={handleSubmit} className="space-y-4">
              {/* Username */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Username
                </label>
                <input
                  type="text"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  placeholder="Enter username"
                  className="w-full px-3 py-2 rounded-md border border-gray-300 
                  focus:border-blue-500 focus:ring focus:ring-blue-200 
                  transition text-gray-900 placeholder-gray-400 text-sm"
                />
              </div>

              {/* Password */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Password
                </label>
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter password"
                  className="w-full px-3 py-2 rounded-md border border-gray-300 
                  focus:border-blue-500 focus:ring focus:ring-blue-200 
                  transition text-gray-900 placeholder-gray-400 text-sm"
                />
              </div>

              {/* Error */}
              {error && (
                <div className="text-red-600 text-xs font-medium">{error}</div>
              )}

              {/* Login Button */}
              <button
                type="submit"
                disabled={submitting}
                className="w-full py-2 rounded-md bg-blue-600 hover:bg-blue-700 
                active:scale-[0.98] transition transform text-white font-medium 
                shadow-md disabled:opacity-60 text-sm"
              >
                {submitting ? "Signing in..." : "Login"}
              </button>
            </form>

            {/* Divider */}
            <div className="flex items-center my-4">
              <div className="flex-grow border-t border-gray-300"></div>
              <span className="px-2 text-xs text-gray-400">or</span>
              <div className="flex-grow border-t border-gray-300"></div>
            </div>

            {/* Guest Login */}
            <button
              type="button"
              onClick={handleGuestLogin}
              disabled={submitting}
              className="w-full py-2 rounded-md bg-gray-100 hover:bg-gray-200 
              active:scale-[0.98] transition transform text-gray-700 font-medium 
              shadow-sm disabled:opacity-60 text-sm"
            >
              {submitting ? "Signing in..." : "Continue as Guest"}
            </button>


          </div>
        </div>
      </div>
    </div>
  );
}
