'use client';

import { useState, useRef } from 'react';
import { useLanguage } from '@/contexts/LanguageContext';
import { useTranslations } from '@/lib/i18n';
import { API_ENDPOINTS } from '@/lib/apiConfig';

interface Zone {
  id: number;
  name: string;
  name_display: string;
}

interface ImportExcelModalProps {
  zones: Zone[];
  onClose: () => void;
  onSuccess: () => void;
}

export default function ImportExcelModal({ zones, onClose, onSuccess }: ImportExcelModalProps) {
  const { language } = useLanguage();
  const { t } = useTranslations(language);
  const fileInputRef = useRef<HTMLInputElement>(null);
  
  const [selectedZone, setSelectedZone] = useState<string>('');
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [uploadProgress, setUploadProgress] = useState<string>('');

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      // Validate file type
      if (!file.name.endsWith('.xlsx') && !file.name.endsWith('.xls')) {
        setError('Please select a valid Excel file (.xlsx or .xls)');
        setSelectedFile(null);
        return;
      }
      setSelectedFile(file);
      setError(null);
    }
  };

  const handleImport = async () => {
    // Validation
    if (!selectedZone) {
      setError('Please select a zone');
      return;
    }
    
    if (!selectedFile) {
      setError('Please select an Excel file');
      return;
    }

    setUploading(true);
    setError(null);
    setSuccess(null);
    setUploadProgress('Uploading file...');

    try {
      // Create FormData
      const formData = new FormData();
      formData.append('file', selectedFile);
      formData.append('zone_name', selectedZone);

      // Upload to backend
      const response = await fetch(API_ENDPOINTS.CONFIGURATION_PROCESS_HINDI_EXCEL, {
        method: 'POST',
        body: formData,
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || 'Failed to import Excel file');
      }

      // Success
      setUploadProgress('');
      setSuccess(`Successfully imported! Created ${data.import_stats?.farmers_created || 0} farmers across ${data.import_stats?.wuas_created || 0} WUAs.`);
      
      // Call success callback after a delay
      setTimeout(() => {
        onSuccess();
        onClose();
      }, 2000);

    } catch (err: any) {
      setUploadProgress('');
      setError(err.message || 'Failed to import Excel file');
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center">
      {/* Backdrop */}
      <div
        className="absolute inset-0 bg-black/40 backdrop-blur-sm"
        onClick={!uploading ? onClose : undefined}
      />
      
      {/* Modal */}
      <div className="relative z-10 w-[95%] max-w-lg rounded-xl border border-black/10 bg-white p-6 shadow-2xl">
        {/* Header */}
        <div className="mb-4 flex items-start justify-between">
          <div>
            <h3 className="text-lg font-semibold">
              {language === 'en' ? 'Import Hindi Excel' : 'हिंदी एक्सेल आयात करें'}
            </h3>
            <p className="text-sm text-gray-600 mt-1">
              {language === 'en' 
                ? 'Upload Excel file with Hindi data to import into database' 
                : 'डेटाबेस में आयात करने के लिए हिंदी डेटा के साथ एक्सेल फ़ाइल अपलोड करें'}
            </p>
          </div>
          <button
            className="rounded-md p-1 text-black/60 hover:bg-black/5 disabled:opacity-50"
            onClick={onClose}
            disabled={uploading}
            aria-label="Close"
          >
            ✕
          </button>
        </div>

        {/* Success Message */}
        {success && (
          <div className="mb-4 rounded-md border border-green-300 bg-green-50 px-4 py-3 text-sm text-green-700">
            <div className="flex items-start">
              <svg className="h-5 w-5 text-green-400 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              <p>{success}</p>
            </div>
          </div>
        )}

        {/* Error Message */}
        {error && (
          <div className="mb-4 rounded-md border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700">
            <div className="flex items-start">
              <svg className="h-5 w-5 text-red-400 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              <p>{error}</p>
            </div>
          </div>
        )}

        {/* Form */}
        <div className="space-y-4">
          {/* Zone Selection */}
          <div>
            <label className="mb-2 block text-sm font-medium">
              {language === 'en' ? 'Select Zone' : 'ज़ोन चुनें'} <span className="text-red-500">*</span>
            </label>
            <select
              value={selectedZone}
              onChange={(e) => setSelectedZone(e.target.value)}
              disabled={uploading}
              className="w-full rounded-md border border-gray-300 bg-white px-3 py-2 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-200 transition disabled:opacity-50 disabled:cursor-not-allowed"
            >
              <option value="">
                {language === 'en' ? '-- Select a zone --' : '-- एक ज़ोन चुनें --'}
              </option>
              {zones.map((zone) => (
                <option key={zone.id} value={zone.name}>
                  {zone.name_display}
                </option>
              ))}
            </select>
          </div>

          {/* File Upload */}
          <div>
            <label className="mb-2 block text-sm font-medium">
              {language === 'en' ? 'Excel File' : 'एक्सेल फ़ाइल'} <span className="text-red-500">*</span>
            </label>
            <div className="flex items-center gap-2">
              <input
                ref={fileInputRef}
                type="file"
                accept=".xlsx,.xls"
                onChange={handleFileSelect}
                disabled={uploading}
                className="hidden"
              />
              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                disabled={uploading}
                className="flex-1 rounded-md border border-gray-300 bg-white px-3 py-2 text-sm text-left hover:bg-gray-50 transition disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {selectedFile ? (
                  <span className="flex items-center gap-2">
                    <svg className="w-4 h-4 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                    </svg>
                    {selectedFile.name}
                  </span>
                ) : (
                  <span className="text-gray-500">
                    {language === 'en' ? 'Choose Excel file...' : 'एक्सेल फ़ाइल चुनें...'}
                  </span>
                )}
              </button>
              {selectedFile && !uploading && (
                <button
                  type="button"
                  onClick={() => {
                    setSelectedFile(null);
                    if (fileInputRef.current) fileInputRef.current.value = '';
                  }}
                  className="rounded-md p-2 text-red-600 hover:bg-red-50 transition"
                  title="Remove file"
                >
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                  </svg>
                </button>
              )}
            </div>
            <p className="mt-1 text-xs text-gray-500">
              {language === 'en' 
                ? 'Accepted formats: .xlsx, .xls' 
                : 'स्वीकृत प्रारूप: .xlsx, .xls'}
            </p>
          </div>

          {/* Upload Progress */}
          {uploadProgress && (
            <div className="rounded-md bg-blue-50 border border-blue-200 px-4 py-3">
              <div className="flex items-center gap-3">
                <div className="inline-block h-5 w-5 animate-spin rounded-full border-2 border-solid border-blue-600 border-r-transparent"></div>
                <p className="text-sm text-blue-700">{uploadProgress}</p>
              </div>
            </div>
          )}
        </div>

        {/* Actions */}
        <div className="mt-6 flex items-center justify-end gap-3">
          <button
            type="button"
            onClick={onClose}
            disabled={uploading}
            className="rounded-md border border-gray-300 bg-white px-4 py-2 text-sm font-medium hover:bg-gray-50 transition disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {language === 'en' ? 'Cancel' : 'रद्द करें'}
          </button>
          <button
            type="button"
            onClick={handleImport}
            disabled={uploading || !selectedZone || !selectedFile}
            className="inline-flex items-center gap-2 rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white shadow-sm hover:bg-blue-700 active:bg-blue-800 disabled:opacity-50 disabled:cursor-not-allowed transition"
          >
            {uploading && (
              <span className="inline-block h-4 w-4 animate-spin rounded-full border-2 border-white/70 border-t-transparent" />
            )}
            {uploading 
              ? (language === 'en' ? 'Importing...' : 'आयात हो रहा है...') 
              : (language === 'en' ? 'Import' : 'आयात करें')}
          </button>
        </div>
      </div>
    </div>
  );
}
