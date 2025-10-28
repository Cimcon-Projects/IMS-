'use client';

import { useEffect, useMemo, useState } from 'react';
import { getUserEndpoint } from '@/lib/apiConfig';

interface User {
  id: number;
  name: string;
  email: string;
  role: string;
}

type Props = {
  user: User;
  onUserUpdated: (updatedUser: User) => void;
  onClose: () => void;
  apiUrl?: string;
};

export default function EditUser({ user, onUserUpdated, onClose, apiUrl }: Props) {
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [name, setName] = useState(user.name || '');
  const [email, setEmail] = useState(user.email || '');
  const [role, setRole] = useState(user.role || 'Operator');

  const API_URL = apiUrl || getUserEndpoint(user.id);

  const canSubmit = useMemo(() => {
    return !!name.trim() && !!email.trim() && !!role.trim();
  }, [name, email, role]);

  // Auto-dismiss success after 3s
  useEffect(() => {
    if (!success) return;
    const t = setTimeout(() => {
      setSuccess(null);
      onClose();
    }, 3000);
    return () => clearTimeout(t);
  }, [success, onClose]);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!canSubmit || submitting) return;

    setSubmitting(true);
    setError(null);
    setSuccess(null);
    
    try {
      const body = { 
        name: name.trim(), 
        email: email.trim(), 
        role: role.trim() 
      };

      const res = await fetch(API_URL, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      });

      const json = await res.json();
      if (!res.ok) throw new Error(json?.error || 'Failed to update user');

      setSuccess(`User updated successfully: ${json.name} (${json.email})`);
      
      // Create the updated user object and pass it to onUserUpdated
      const updatedUser: User = {
        id: user.id,
        name: json.name || name.trim(),
        email: json.email || email.trim(),
        role: json.role || role.trim()
      };
      
      onUserUpdated(updatedUser);
    } catch (err: any) {
      setError(err.message || 'Something went wrong');
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center">
      {/* Backdrop */}
      <div
        className="absolute inset-0 bg-black/40 backdrop-blur-sm"
        onClick={onClose}
      />
      
      {/* Card */}
      <div className="relative z-10 w-[95%] max-w-2xl rounded-xl border border-black/10 bg-white p-5 shadow-2xl">
        <div className="mb-4 flex items-start justify-between">
          <div>
            <h4 className="text-base font-semibold">Edit User</h4>
            <p className="text-xs text-black/60">Update user information and role.</p>
          </div>
          <button
            className="rounded-md p-1 text-black/60 hover:bg-black/5"
            onClick={onClose}
            aria-label="Close"
          >
            ✕
          </button>
        </div>

        {/* Toasts */}
        {success && (
          <div className="mb-4 rounded-md border border-emerald-300 bg-emerald-50 px-3 py-2 text-sm text-emerald-700">
            {success}
          </div>
        )}
        {error && (
          <div className="mb-4 rounded-md border border-rose-300 bg-rose-50 px-3 py-2 text-sm text-rose-700">
            {error}
          </div>
        )}

        <form onSubmit={onSubmit} className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="md:col-span-2">
              <label className="mb-1 block text-sm font-medium">Name</label>
              <input
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="John Doe"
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
                placeholder="john@example.com"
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
              onClick={onClose}
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={!canSubmit || submitting}
              className="inline-flex items-center gap-2 rounded-md bg-blue-600 px-3 py-2 text-sm font-medium text-white shadow-sm hover:bg-blue-700 active:bg-blue-800 disabled:opacity-60 transition"
            >
              {submitting && (
                <span className="inline-block h-4 w-4 animate-spin rounded-full border-2 border-white/70 border-t-transparent" />
              )}
              {submitting ? 'Updating...' : 'Update User'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
