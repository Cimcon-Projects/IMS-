'use client';

import { useEffect, useState } from 'react';
import { useLanguage } from '@/contexts/LanguageContext';
import { useTranslations } from '@/lib/i18n';
import { ConfigurationAPI } from '@/lib/configurationApi';
import DataGrid, { Column } from './DataGrid';
import type { OMS, Village } from '@/types/configuration';

export default function OMSDC() {
  const { language } = useLanguage();
  const { t } = useTranslations(language);
  const [omsList, setOMSList] = useState<OMS[]>([]);
  const [villages, setVillages] = useState<Village[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [editingOMS, setEditingOMS] = useState<OMS | null>(null);
  const [editedNameEng, setEditedNameEng] = useState('');
  const [editedNameHn, setEditedNameHn] = useState('');
  const [selectedVillageId, setSelectedVillageId] = useState<number | null>(null);
  const [saving, setSaving] = useState(false);
  const [translating, setTranslating] = useState(false);
  const [debounceTimer, setDebounceTimer] = useState<NodeJS.Timeout | null>(null);
  const [activeField, setActiveField] = useState<'eng' | 'hn' | null>(null);
  const [autoTranslateMode, setAutoTranslateMode] = useState(true);

  const fetchOMSList = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await ConfigurationAPI.fetchOMS(language);
      setOMSList(data);
    } catch (err: any) {
      setError(err.message || 'Failed to load OMS');
    } finally {
      setLoading(false);
    }
  };

  const fetchVillages = async () => {
    try {
      const villagesEn = await ConfigurationAPI.fetchVillages('en');
      setVillages(villagesEn);
    } catch (err) {
      console.error('Failed to fetch villages:', err);
    }
  };

  useEffect(() => {
    fetchOMSList();
    fetchVillages();
  }, [language]);

  const handleEdit = async (oms: OMS) => {
    setEditingOMS(oms);
    setAutoTranslateMode(true);
    setSelectedVillageId(oms.village_id);
    
    try {
      const omsDataEn = await ConfigurationAPI.fetchOMS('en');
      const omsItemEn = omsDataEn.find(o => o.id === oms.id);
      if (omsItemEn) {
        setEditedNameEng(omsItemEn.name || '');
      }
      
      const omsDataHn = await ConfigurationAPI.fetchOMS('hi');
      const omsItemHn = omsDataHn.find(o => o.id === oms.id);
      if (omsItemHn) {
        setEditedNameHn(omsItemHn.name || '');
      }
    } catch (err) {
      console.error('Failed to fetch OMS data:', err);
      setEditedNameEng(oms.name_display);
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
    if (!editingOMS || (!editedNameEng.trim() && !editedNameHn.trim())) return;

    setSaving(true);
    try {
      const updateData: { oms_eng?: string; oms_hn?: string; village_id?: number } = {};
      
      if (editedNameEng.trim()) {
        updateData.oms_eng = editedNameEng.trim();
      }
      if (editedNameHn.trim()) {
        updateData.oms_hn = editedNameHn.trim();
      }
      if (selectedVillageId !== null && selectedVillageId !== editingOMS.village_id) {
        updateData.village_id = selectedVillageId;
      }
      
      await ConfigurationAPI.updateOMS(editingOMS.id, updateData);
      
      await fetchOMSList();
      
      setEditingOMS(null);
      setEditedNameEng('');
      setEditedNameHn('');
      setSelectedVillageId(null);
    } catch (err: any) {
      alert(err.message || 'Failed to update OMS');
    } finally {
      setSaving(false);
    }
  };

  const handleCancel = () => {
    setEditingOMS(null);
    setEditedNameEng('');
    setEditedNameHn('');
    setSelectedVillageId(null);
  };

  const columns: Column<OMS>[] = [
    {
      key: 'id',
      header: t('id'),
      width: '80px',
    },
    {
      key: 'name_display',
      header: t('omsName'),
    },
    {
      key: 'village_name',
      header: t('village'),
      width: '180px',
    },
    {
      key: 'tc_name',
      header: t('tc'),
      width: '150px',
    },
    {
      key: 'actions',
      header: language === 'en' ? 'Actions' : 'क्रियाएँ',
      width: '120px',
      render: (oms: OMS) => (
        <button
          onClick={() => handleEdit(oms)}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium text-blue-600 hover:text-blue-700 hover:bg-blue-50 rounded-md transition-colors"
          title={language === 'en' ? 'Edit OMS' : 'OMS संपादित करें'}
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
        <h3 className="text-lg font-semibold tracking-tight">{t('omsTitle')}</h3>
        <p className="text-sm text-black/60">{t('omsDescription')}</p>
      </div>

      <div className="flex-1 overflow-hidden">
        <DataGrid
          data={omsList}
          columns={columns}
          loading={loading}
          error={error}
          emptyMessage={t('noOMSFound')}
          onRetry={fetchOMSList}
        />
      </div>

      {/* Edit OMS Modal */}
      {editingOMS && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
          <div className="bg-white rounded-lg shadow-xl w-full max-w-lg mx-4">
            <div className="px-5 py-3 border-b border-gray-200">
              <h3 className="text-base font-semibold text-gray-900">
                {language === 'en' ? 'Edit OMS' : 'OMS संपादित करें'}
              </h3>
            </div>
            
            <div className="px-5 py-3 space-y-3">
              <div className="flex items-center justify-center">
                <button
                  type="button"
                  onClick={toggleTranslateMode}
                  className={`group relative inline-flex items-center gap-2 px-4 py-2 rounded-lg font-semibold text-xs transition-all duration-300 shadow-md hover:shadow-lg transform hover:scale-105 ${
                    autoTranslateMode 
                      ? 'bg-gradient-to-r from-blue-500 to-indigo-600 text-white hover:from-blue-600 hover:to-indigo-700' 
                      : 'bg-gradient-to-r from-gray-600 to-gray-700 text-white hover:from-gray-700 hover:to-gray-800'
                  }`}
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

              <div>
                <label className="block text-xs font-medium text-gray-700 mb-1">
                  {language === 'en' ? 'Village' : 'गाँव'}
                </label>
                <select
                  value={selectedVillageId || ''}
                  onChange={(e) => setSelectedVillageId(Number(e.target.value))}
                  className="w-full px-3 py-1.5 text-sm text-gray-900 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent bg-white appearance-none cursor-pointer"
                  disabled={saving}
                  style={{ backgroundImage: `url("data:image/svg+xml,%3csvg xmlns='http://www.w3.org/2000/svg' fill='none' viewBox='0 0 20 20'%3e%3cpath stroke='%236b7280' stroke-linecap='round' stroke-linejoin='round' stroke-width='1.5' d='M6 8l4 4 4-4'/%3e%3c/svg%3e")`, backgroundPosition: 'right 0.5rem center', backgroundRepeat: 'no-repeat', backgroundSize: '1.5em 1.5em' }}
                >
                  {villages.map((village) => (
                    <option key={village.id} value={village.id} className="text-gray-900 bg-white">
                      {village.name_display} ({village.tc_name})
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-medium text-gray-700 mb-1">
                  {language === 'en' ? 'OMS Name (English)' : 'OMS का नाम (अंग्रेज़ी)'}
                </label>
                <input
                  type="text"
                  value={editedNameEng}
                  onChange={(e) => handleEngNameChange(e.target.value)}
                  className="w-full px-3 py-1.5 text-sm border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  placeholder={language === 'en' ? 'Enter OMS name in English' : 'अंग्रेज़ी में OMS का नाम दर्ज करें'}
                  disabled={saving}
                  autoComplete="off"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-gray-700 mb-1">
                  {language === 'en' ? 'OMS Name (Hindi)' : 'OMS का नाम (हिंदी)'}
                </label>
                <input
                  type="text"
                  value={editedNameHn}
                  onChange={(e) => handleHnNameChange(e.target.value)}
                  className="w-full px-3 py-1.5 text-sm border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  placeholder={language === 'en' ? 'Enter OMS name in Hindi' : 'हिंदी में OMS का नाम दर्ज करें'}
                  disabled={saving}
                  autoComplete="off"
                />
              </div>

              <div className="bg-blue-50 border border-blue-200 rounded-md p-2">
                <p className="text-[11px] text-blue-800 leading-snug">
                  <span className="font-semibold">💡 {language === 'en' ? 'Tip:' : 'सुझाव:'}</span>
                  {' '}
                  {language === 'en' 
                    ? 'Click button above to switch modes. Auto (blue) translates automatically, Manual (gray) gives full control. You can also change the Village.'
                    : 'मोड बदलने के लिए बटन क्लिक करें। ऑटो (नीला) स्वचालित अनुवाद करता है, मैनुअल (ग्रे) पूर्ण नियंत्रण देता है। आप गाँव भी बदल सकते हैं।'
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
