'use client';

import { useEffect, useMemo, useState } from 'react';
import EditUser from './EditUser';
import { useUserContext } from '@/contexts/UserContext';
import { API_ENDPOINTS } from '@/lib/apiConfig';

interface User {
  id: number;
  name: string;
  email: string;
  role: string;
}

interface UserListProps {
  apiUrl?: string;
  onUserUpdated?: () => void;
  onUserCreated?: () => void;
}

export default function UserList({ apiUrl, onUserUpdated, onUserCreated }: UserListProps) {
  const { users, loading, error, fetchUsers, addUser, updateUser } = useUserContext();
  const [editingUser, setEditingUser] = useState<User | null>(null);
  
  // Add User modal state
  const [showAddUser, setShowAddUser] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [addError, setAddError] = useState<string | null>(null);
  const [addSuccess, setAddSuccess] = useState<string | null>(null);

  // Add User form state
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [role, setRole] = useState('Operator');

  const API_URL = apiUrl || API_ENDPOINTS.USER_MANAGEMENT_USERS;

  const canSubmit = useMemo(() => {
    return !!name.trim() && !!email.trim() && !!role.trim();
  }, [name, email, role]);

  // Auto-dismiss success after 5s
  useEffect(() => {
    if (!addSuccess) return;
    const t = setTimeout(() => {
      setAddSuccess(null);
      setShowAddUser(false);
    }, 5000);
    return () => clearTimeout(t);
  }, [addSuccess]);

  const handleEditUser = (user: User) => {
    setEditingUser(user);
  };

  const handleUserUpdated = (updatedUser: User) => {
    setEditingUser(null);
    updateUser(updatedUser);
    onUserUpdated?.();
  };

  const handleCloseEdit = () => {
    setEditingUser(null);
  };

  const handleAddUser = () => {
    setShowAddUser(true);
    setAddError(null);
    setAddSuccess(null);
  };

  const handleCloseAddUser = () => {
    setShowAddUser(false);
    setAddError(null);
    setName('');
    setEmail('');
    setRole('Operator');
  };

  async function onSubmitAddUser(e: React.FormEvent) {
    e.preventDefault();
    if (!canSubmit || submitting) return;

    setSubmitting(true);
    setAddError(null);
    setAddSuccess(null);
    try {
      const body = { name: name.trim(), email: email.trim(), role: role.trim() };

      const res = await fetch(API_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      });

      const json = await res.json();
      if (!res.ok) throw new Error(json?.error || 'Failed to create user');

      setAddSuccess(`User created: ${json.username} (${json.email})`);
      setName('');
      setEmail('');
      setRole('Operator');
      
      // Add user to context
      addUser({
        id: json.id,
        name: json.name,
        email: json.email,
        role: json.role
      });
      
      onUserCreated?.();
    } catch (err: any) {
      setAddError(err.message || 'Something went wrong');
    } finally {
      setSubmitting(false);
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center py-8">
        <div className="inline-block h-8 w-8 animate-spin rounded-full border-4 border-solid border-blue-600 border-r-transparent"></div>
        <span className="ml-2 text-sm text-gray-600">Loading users...</span>
      </div>
    );
  }

  if (error) {
    return (
      <div className="rounded-md border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700">
        {error}
        <button 
          onClick={fetchUsers}
          className="ml-2 text-red-800 underline hover:no-underline"
        >
          Try again
        </button>
      </div>
    );
  }

  return (
    <div className="flex flex-col h-full">
      {/* Fixed Header */}
      <div className="flex items-center justify-between mb-4 flex-shrink-0">
        <div>
          <h3 className="text-lg font-semibold tracking-tight">User Management</h3>
          <p className="text-sm text-black/60">View and manage all users in the system</p>
        </div>
        <button
          onClick={handleAddUser}
          className="inline-flex items-center gap-2 rounded-md bg-blue-600 px-3 py-2 text-sm font-medium text-white shadow-sm hover:bg-blue-700 active:bg-blue-800 transition-colors"
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
          </svg>
          Add User
        </button>
      </div>

      {/* Scrollable Content Area with proper height calculation */}
      <div className="flex-1 overflow-hidden border border-black/[.06] rounded-lg">
        {users.length === 0 ? (
          <div className="flex items-center justify-center h-full text-gray-500">
            No users found. Create your first user to get started.
          </div>
        ) : (
          <div className="h-full overflow-auto">
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-gray-50 sticky top-0 z-10">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Name
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Email
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Role
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-200">
                {users.map((user) => (
                  <tr key={user.id} className="hover:bg-gray-50">
                    <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                      {user.name}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                      {user.email}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800">
                        {user.role}
                      </span>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm font-medium">
                      <button
                        onClick={() => handleEditUser(user)}
                        className="text-blue-600 hover:text-blue-900 transition-colors"
                      >
                        Edit
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Add User Modal */}
      {showAddUser && (
        <div className="fixed inset-0 z-50 flex items-center justify-center">
          {/* Backdrop */}
          <div
            className="absolute inset-0 bg-black/40 backdrop-blur-sm"
            onClick={handleCloseAddUser}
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
                onClick={handleCloseAddUser}
                aria-label="Close"
              >
                ✕
              </button>
            </div>

            {/* Toasts */}
            {addSuccess && (
              <div className="mb-4 rounded-md border border-emerald-300 bg-emerald-50 px-3 py-2 text-sm text-emerald-700">
                {addSuccess}
              </div>
            )}
            {addError && (
              <div className="mb-4 rounded-md border border-rose-300 bg-rose-50 px-3 py-2 text-sm text-rose-700">
                {addError}
              </div>
            )}

            <form onSubmit={onSubmitAddUser} className="space-y-4">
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
                  onClick={handleCloseAddUser}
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

      {/* Edit User Modal */}
      {editingUser && (
        <EditUser
          user={editingUser}
          onUserUpdated={handleUserUpdated}
          onClose={handleCloseEdit}
          apiUrl={apiUrl}
        />
      )}
    </div>
  );
}
