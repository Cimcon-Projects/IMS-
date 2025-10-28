'use client';

import { useEffect, useMemo, useState } from 'react';
import { API_ENDPOINTS } from '@/lib/apiConfig';

type Props = {
  apiUrl?: string; // optional override
  onUserCreated?: () => void; // Callback for when a user is created
};

export default function CreateUser({ apiUrl, onUserCreated }: Props) {
  const [open, setOpen] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [role, setRole] = useState('Operator');

  const API_URL = apiUrl || API_ENDPOINTS.USER_MANAGEMENT_USERS;

  const canSubmit = useMemo(() => {
    return !!name.trim() && !!email.trim() && !!role.trim();
  }, [name, email, role]);

  // Auto-dismiss success after 5s and ensure page returns to normal state
  useEffect(() => {
    if (!success) return;
    const t = setTimeout(() => {
      setSuccess(null);
-     setOpen(false);
    }, 5000);
    return () => clearTimeout(t);
  }, [success]);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!canSubmit || submitting) return;

    setSubmitting(true);
    setError(null);
    setSuccess(null);
    try {
      const body = { name: name.trim(), email: email.trim(), role: role.trim() };

      const res = await fetch(API_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      });

      const json = await res.json();
      if (!res.ok) throw new Error(json?.error || 'Failed to create user');

      setSuccess(`User created: ${json.username} (${json.email})`);
      setName('');
      setEmail('');
      setRole('Operator');
      setOpen(false);
      onUserCreated?.(); // Notify parent component
    } catch (err: any) {
      setError(err.message || 'Something went wrong');
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="relative space-y-4">
      {/* Page header */}
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-lg font-semibold tracking-tight">Create users and assign roles</h3>
          <p className="text-sm text-black/60">Add a user with name, email, and role. A default password is set server-side.</p>
        </div>
        <button
          className="inline-flex items-center gap-2 rounded-md bg-blue-600 px-3 py-2 text-sm font-medium text-white shadow-sm hover:bg-blue-700 active:bg-blue-800 transition-colors"
          onClick={() => setOpen(true)}
        >
          <span className="i-ph-plus-bold" />
          Add User
        </button>
      </div>

      {/* Toasts */}
      {success && (
        <div className="pointer-events-auto w-full md:w-auto md:max-w-md rounded-md border border-emerald-300 bg-emerald-50 px-3 py-2 text-sm text-emerald-700 shadow-sm">
          {success} 
        </div>
      )}
      {error && (
        <div className="pointer-events-auto w-full md:w-auto md:max-w-md rounded-md border border-rose-300 bg-rose-50 px-3 py-2 text-sm text-rose-700 shadow-sm">
          {error}
        </div>
      )}

      {/* Modal */}
      {open && (
        <div className="fixed inset-0 z-50 flex items-center justify-center">
          {/* Backdrop */}
          <div
            className="absolute inset-0 bg-black/40 backdrop-blur-sm"
            onClick={() => {
              setOpen(false);
              setError(null);
            }}
          />
          {/* Card */}
          <div className="relative z-10 w-[95%] max-w-2xl rounded-xl border border-black/10 bg-white p-5 shadow-2xl">
            <div className="mb-4 flex items-start justify-between">
              <div>
                <h4 className="text-base font-semibold">New User</h4>
                <p className="text-xs text-black/60">Provide a name, email, and select a role.</p>
              </div>
              <button
                className="rounded-md p-1 text-black/60 hover:bg-black/5"
                onClick={() => {
                  setOpen(false);
                  setError(null);
                }}
                aria-label="Close"
              >
                ✕
              </button>
            </div>

            <form onSubmit={onSubmit} className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="md:col-span-2">
                  <label className="mb-1 block text-sm font-medium">Name</label>
                  <input
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="Saurabh Wani"
                    className="w-full rounded-md border border-black/15 px-3 py-2 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-200 transition"
                  />
                </div>

                <div>
                  <label className="mb-1 block text-sm font-medium">Email</label>
                  <input
                    required
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="saurabh@example.com"
                    className="w-full rounded-md border border-black/15 px-3 py-2 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-200 transition"
                  />
                </div>

                <div>
                  <label className="mb-1 block text-sm font-medium">Role</label>
                  <select
                    value={role}
                    onChange={(e) => setRole(e.target.value)}
                    className="w-full rounded-md border border-black/15 bg-white px-3 py-2 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-200 transition"
                  >
                    <option>Administrator</option>
                    <option>Operator</option>
                    <option>Viewer</option>
                  </select>
                </div>
              </div>

              <div className="mt-2 flex items-center justify-end gap-2">
                <button
                  type="button"
                  className="rounded-md border border-black/15 bg-white px-3 py-2 text-sm hover:bg-black/5 transition"
                  onClick={() => {
                    setOpen(false);
                    setError(null);
                  }}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={!canSubmit || submitting}
                  className="inline-flex items-center gap-2 rounded-md bg-green-600 px-3 py-2 text-sm font-medium text-white shadow-sm hover:bg-green-700 active:bg-green-800 disabled:opacity-60 transition"
                >
                  {submitting && (
                    <span className="inline-block h-4 w-4 animate-spin rounded-full border-2 border-white/70 border-t-transparent" />
                  )}
                  {submitting ? 'Creating...' : 'Create User'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}