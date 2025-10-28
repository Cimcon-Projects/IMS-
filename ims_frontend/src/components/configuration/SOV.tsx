'use client';

export default function SOV() {
  return (
    <div className="h-full flex flex-col">
      <div className="mb-6 flex-shrink-0">
        <h3 className="text-lg font-semibold tracking-tight">SOV (Schedule of Volumes)</h3>
        <p className="text-sm text-black/60">Manage SOV configuration</p>
      </div>

      <div className="flex-1 bg-white rounded-lg shadow-sm border border-black/[.06] p-6">
        <div className="flex items-center justify-center h-full text-gray-400">
          <div className="text-center">
            <svg className="mx-auto h-12 w-12 text-gray-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
            <p className="mt-2 text-sm">SOV content will be added here</p>
          </div>
        </div>
      </div>
    </div>
  );
}
