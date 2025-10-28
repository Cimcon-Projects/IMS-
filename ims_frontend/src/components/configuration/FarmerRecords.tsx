'use client';

import { useEffect, useState } from 'react';
import { useLanguage } from '@/contexts/LanguageContext';
import { useTranslations } from '@/lib/i18n';
import { ConfigurationAPI } from '@/lib/configurationApi';
import DataGrid, { Column } from './DataGrid';
import type { Farmer, OMS } from '@/types/configuration';

export default function FarmerRecords() {
  const { language } = useLanguage();
  const { t } = useTranslations(language);
  const [farmers, setFarmers] = useState<Farmer[]>([]);
  const [omsList, setOMSList] = useState<OMS[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [editingFarmer, setEditingFarmer] = useState<Farmer | null>(null);
  const [editedNameEng, setEditedNameEng] = useState('');
  const [editedNameHn, setEditedNameHn] = useState('');
  const [selectedOMSId, setSelectedOMSId] = useState<number | null>(null);
  const [saving, setSaving] = useState(false);
  const [translating, setTranslating] = useState(false);
  const [debounceTimer, setDebounceTimer] = useState<NodeJS.Timeout | null>(null);
  const [activeField, setActiveField] = useState<'eng' | 'hn' | null>(null);
  const [autoTranslateMode, setAutoTranslateMode] = useState(true);

  const fetchFarmers = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await ConfigurationAPI.fetchFarmers(language);
      setFarmers(data);
    } catch (err: any) {
      setError(err.message || 'Failed to load farmers');
    } finally {
      setLoading(false);
    }
  };

  const fetchOMSList = async () => {
    try {
      const omsEn = await ConfigurationAPI.fetchOMS('en');
      setOMSList(omsEn);
    } catch (err) {
      console.error('Failed to fetch OMS:', err);
    }
  };

  useEffect(() => {
    fetchFarmers();
    fetchOMSList();
  }, [language]);

  const handleEdit = async (farmer: Farmer) => {
    setEditingFarmer(farmer);
    setAutoTranslateMode(true);
    setSelectedOMSId(farmer.oms_id);
    
    try {
      const farmersDataEn = await ConfigurationAPI.fetchFarmers('en');
      const farmerDataEn = farmersDataEn.find(f => f.id === farmer.id);
      if (farmerDataEn) {
        setEditedNameEng(farmerDataEn.name || '');
      }
      
      const farmersDataHn = await ConfigurationAPI.fetchFarmers('hi');
      const farmerDataHn = farmersDataHn.find(f => f.id === farmer.id);
      if (farmerDataHn) {
        setEditedNameHn(farmerDataHn.name || '');
      }
    } catch (err) {
      console.error('Failed to fetch Farmer data:', err);
      setEditedNameEng(farmer.name_display);
      setEditedNameHn('');
    }
  };

  const translateText = async (text: string, targetLang: 'hi' | 'en'): Promise<string> => {
    if (!text.trim()) return '';
    
    try {
      const sourceLang = targetLang === 'hi' ? 'en' : 'hi';
      const response = await fetch(
        `https://translate.googleapis.com/translate_a/single?client=gtx&sl=${sourceLang}&tl=${targetLang}&dt=t&q=${encodeURIComponent(text)}`
      );
      const data = await response.json();
      return data[0][0][0] || text;
    } catch (error) {
      console.error('Translation error:', error);
      return text;
    }
  };

  const handleEngNameChange = (value: string) => {
    setEditedNameEng(value);
    setActiveField('eng');
    
    if (debounceTimer) {
      clearTimeout(debounceTimer);
    }
    
    if (value.trim() && autoTranslateMode) {
      setTranslating(true);
      const timer = setTimeout(async () => {
        const translated = await translateText(value, 'hi');
        if (activeField === 'eng' && autoTranslateMode) {
          setEditedNameHn(translated);
        }
        setTranslating(false);
      }, 800);
      setDebounceTimer(timer);
    } else if (!value.trim()) {
      setEditedNameHn('');
      setTranslating(false);
    }
  };

  const handleHnNameChange = (value: string) => {
    setEditedNameHn(value);
    setActiveField('hn');
    
    if (debounceTimer) {
      clearTimeout(debounceTimer);
    }
    
    if (value.trim() && autoTranslateMode) {
      setTranslating(true);
      const timer = setTimeout(async () => {
        const translated = await translateText(value, 'en');
        if (activeField === 'hn' && autoTranslateMode) {
          setEditedNameEng(translated);
        }
        setTranslating(false);
      }, 800);
      setDebounceTimer(timer);
    } else if (!value.trim()) {
      setEditedNameEng('');
      setTranslating(false);
    }
  };

  const toggleTranslateMode = () => {
    setAutoTranslateMode(!autoTranslateMode);
  };

  const handleSave = async () => {
    if (!editingFarmer || (!editedNameEng.trim() && !editedNameHn.trim())) return;

    setSaving(true);
    try {
      const updateData: { farmer_eng?: string; farmer_hn?: string; oms_id?: number } = {};
      
      if (editedNameEng.trim()) {
        updateData.farmer_eng = editedNameEng.trim();
      }
      if (editedNameHn.trim()) {
        updateData.farmer_hn = editedNameHn.trim();
      }
      if (selectedOMSId !== null && selectedOMSId !== editingFarmer.oms_id) {
        updateData.oms_id = selectedOMSId;
      }
      
      await ConfigurationAPI.updateFarmer(editingFarmer.id, updateData);
      
      await fetchFarmers();
      
      setEditingFarmer(null);
      setEditedNameEng('');
      setEditedNameHn('');
      setSelectedOMSId(null);
    } catch (err: any) {
      alert(err.message || 'Failed to update Farmer');
    } finally {
      setSaving(false);
    }
  };

  const handleCancel = () => {
    setEditingFarmer(null);
    setEditedNameEng('');
    setEditedNameHn('');
    setSelectedOMSId(null);
  };

  const columns: Column<Farmer>[] = [
    {
      key: 'farmer_code',
      header: t('farmerCode'),
      width: '130px',
    },
    {
      key: 'name_display',
      header: t('farmerName'),
      width: '200px',
    },
    {
      key: 'khasra_no',
      header: t('khasraNo'),
      width: '120px',
    },
    {
      key: 'area_ha',
      header: t('areaHa'),
      width: '100px',
      render: (row) => row.area_ha.toFixed(4),
    },
    {
      key: 'oms_name',
      header: t('oms'),
      width: '120px',
    },
    {
      key: 'village_name',
      header: t('village'),
      width: '150px',
    },
    {
      key: 'tc_name',
      header: t('tc'),
      width: '150px',
    },
    {
      key: 'wua_name',
      header: t('wua'),
      width: '150px',
    },
    {
      key: 'zone_name',
      header: t('zone'),
      width: '100px',
    },
    {
      key: 'actions',
      header: language === 'en' ? 'Actions' : 'क्रियाएँ',
      width: '120px',
      render: (farmer: Farmer) => (
        <button
          onClick={() => handleEdit(farmer)}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium text-blue-600 hover:text-blue-700 hover:bg-blue-50 rounded-md transition-colors"
          title={language === 'en' ? 'Edit Farmer' : 'किसान संपादित करें'}
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15.232 5.232l3.536 3.536m-2.036-5.036a2.5 2.5 0 113.536 3.536L6.5 21.036H3v-3.572L16.732 3.732z" />
          </svg>
          {language === 'en' ? 'Edit' : 'संपादित करें'}
        </button>
      ),
    },
  ];

  return (
    <div className="h-full flex flex-col">
      <div className="mb-6 flex-shrink-0">
        <h3 className="text-lg font-semibold tracking-tight">{t('farmerRecordsTitle')}</h3>
        <p className="text-sm text-black/60">{t('farmerRecordsDescription')}</p>
      </div>

      <div className="flex-1 overflow-hidden">
        <DataGrid
          data={farmers}
          columns={columns}
          loading={loading}
          error={error}
          emptyMessage={t('noFarmerRecordsFound')}
          onRetry={fetchFarmers}
        />
      </div>

      {/* Edit Farmer Modal */}
      {editingFarmer && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
          <div className="bg-white rounded-lg shadow-xl w-full max-w-lg mx-4">
            <div className="px-5 py-3 border-b border-gray-200">
              <h3 className="text-base font-semibold text-gray-900">
                {language === 'en' ? 'Edit Farmer' : 'किसान संपादित करें'}
              </h3>
            </div>
            
            <div className="px-5 py-3 space-y-3">
              {/* Translation Mode Toggle */}
              <div className="flex items-center justify-center">
                <button
                  type="button"
                  onClick={toggleTranslateMode}
                  className={`group relative inline-flex items-center gap-2 px-4 py-2 rounded-lg font-semibold text-xs transition-all duration-300 shadow-md hover:shadow-lg transform hover:scale-105 ${
                    autoTranslateMode 
                      ? 'bg-gradient-to-r from-blue-500 to-indigo-600 text-white hover:from-blue-600 hover:to-indigo-700' 
                      : 'bg-gradient-to-r from-gray-600 to-gray-700 text-white hover:from-gray-700 hover:to-gray-800'
                  }`}
                  title={autoTranslateMode 
                    ? (language === 'en' ? 'Click to switch to Manual mode' : 'मैनुअल मोड पर स्विच करने के लिए क्लिक करें') 
                    : (language === 'en' ? 'Click to switch to Auto mode' : 'ऑटो मोड पर स्विच करने के लिए क्लिक करें')
                  }
                >
                  {autoTranslateMode ? (
                    <>
                      <svg className="w-4 h-4 animate-pulse" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                      </svg>
                      <span>{language === 'en' ? 'Auto Translate' : 'ऑटो अनुवाद'}</span>
                      <span className="px-1.5 py-0.5 bg-white/20 rounded-full text-[10px]">
                        {language === 'en' ? 'ON' : 'चालू'}
                      </span>
                    </>
                  ) : (
                    <>
                      <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15.232 5.232l3.536 3.536m-2.036-5.036a2.5 2.5 0 113.536 3.536L6.5 21.036H3v-3.572L16.732 3.732z" />
                      </svg>
                      <span>{language === 'en' ? 'Manual Mode' : 'मैनुअल मोड'}</span>
                      <span className="px-1.5 py-0.5 bg-white/20 rounded-full text-[10px]">
                        {language === 'en' ? 'ON' : 'चालू'}
                      </span>
                    </>
                  )}
                </button>
              </div>

              {/* OMS Dropdown */}
              <div>
                <label className="block text-xs font-medium text-gray-700 mb-1">
                  {language === 'en' ? 'OMS' : 'OMS'}
                </label>
                <select
                  value={selectedOMSId || ''}
                  onChange={(e) => setSelectedOMSId(Number(e.target.value))}
                  className="w-full px-3 py-1.5 text-sm text-black border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent bg-white appearance-none cursor-pointer"
                  disabled={saving}
                  style={{ backgroundImage: `url("data:image/svg+xml,%3csvg xmlns='http://www.w3.org/2000/svg' fill='none' viewBox='0 0 20 20'%3e%3cpath stroke='%236b7280' stroke-linecap='round' stroke-linejoin='round' stroke-width='1.5' d='M6 8l4 4 4-4'/%3e%3c/svg%3e")`, backgroundPosition: 'right 0.5rem center', backgroundRepeat: 'no-repeat', backgroundSize: '1.5em 1.5em' }}
                >
                  {omsList.map((oms) => (
                    <option key={oms.id} value={oms.id} className="text-black bg-white">
                      {oms.name_display} ({oms.village_name})
                    </option>
                  ))}
                </select>
              </div>

              {/* English Name Field */}
              <div>
                <label className="block text-xs font-medium text-gray-700 mb-1">
                  {language === 'en' ? 'Farmer Name (English)' : 'किसान का नाम (अंग्रेज़ी)'}
                </label>
                <input
                  type="text"
                  value={editedNameEng}
                  onChange={(e) => handleEngNameChange(e.target.value)}
                  className="w-full px-3 py-1.5 text-sm border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  placeholder={language === 'en' ? 'Enter farmer name in English' : 'अंग्रेज़ी में किसान का नाम दर्ज करें'}
                  disabled={saving}
                  autoComplete="off"
                />
              </div>

              {/* Hindi Name Field */}
              <div>
                <label className="block text-xs font-medium text-gray-700 mb-1">
                  {language === 'en' ? 'Farmer Name (Hindi)' : 'किसान का नाम (हिंदी)'}
                </label>
                <input
                  type="text"
                  value={editedNameHn}
                  onChange={(e) => handleHnNameChange(e.target.value)}
                  className="w-full px-3 py-1.5 text-sm border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  placeholder={language === 'en' ? 'Enter farmer name in Hindi' : 'हिंदी में किसान का नाम दर्ज करें'}
                  disabled={saving}
                  autoComplete="off"
                />
              </div>

              <div className="bg-blue-50 border border-blue-200 rounded-md p-2">
                <p className="text-[11px] text-blue-800 leading-snug">
                  <span className="font-semibold">💡 {language === 'en' ? 'Tip:' : 'सुझाव:'}</span>
                  {' '}
                  {language === 'en' 
                    ? 'Click button above to switch modes. Auto (blue) translates automatically, Manual (gray) gives full control. You can also change the OMS.'
                    : 'मोड बदलने के लिए बटन क्लिक करें। ऑटो (नीला) स्वचालित अनुवाद करता है, मैनुअल (ग्रे) पूर्ण नियंत्रण देता है। आप OMS भी बदल सकते हैं।'
                  }
                  {translating && (
                    <span className="ml-2 text-blue-600 font-medium">
                      {language === 'en' ? '🔄 Translating...' : '🔄 अनुवाद हो रहा है...'}
                    </span>
                  )}
                </p>
              </div>
            </div>
            
            <div className="px-5 py-2.5 border-t border-gray-200 flex justify-end gap-2">
              <button
                onClick={handleCancel}
                disabled={saving}
                className="px-3 py-1.5 text-xs font-medium text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
              >
                {language === 'en' ? 'Cancel' : 'रद्द करें'}
              </button>
              <button
                onClick={handleSave}
                disabled={saving || translating || (!editedNameEng.trim() && !editedNameHn.trim())}
                className="px-3 py-1.5 text-xs font-medium text-white bg-blue-600 rounded-md hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
              >
                {saving 
                  ? (language === 'en' ? 'Saving...' : 'सहेजा जा रहा है...')
                  : (language === 'en' ? 'Save' : 'सहेजें')
                }
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
