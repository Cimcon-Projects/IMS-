'use client';
import UserList from '@/components/user-management/UserList';
import { useState } from 'react';

export default function UserManagementPage() {
  const [refreshKey, setRefreshKey] = useState(0);

  const handleUserCreated = () => {
    setRefreshKey(prev => prev + 1);
  };

  const handleUserUpdated = () => {
    setRefreshKey(prev => prev + 1);
  };

  return (
    <div className="h-full flex flex-col p-4">
      {/* Single User Management Container - Fixed height */}
      <div className="bg-white rounded-lg shadow-sm border border-black/[.06] p-6" style={{ height: 'calc(100vh - 140px)' }}>
        <UserList 
          key={refreshKey} 
          onUserUpdated={handleUserUpdated}
          onUserCreated={handleUserCreated}
        />
      </div>
    </div>
  );
}