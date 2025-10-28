'use client';

import { useState, useEffect } from 'react';
import { useLanguage } from '@/contexts/LanguageContext';
import { useTranslations } from '@/lib/i18n';
import { ConfigurationAPI } from '@/lib/configurationApi';
import ZonesDC from '@/components/configuration/ZonesDC';
import WUADC from '@/components/configuration/WUADC';
import TCDC from '@/components/configuration/TCDC';
import VillagesDC from '@/components/configuration/VillagesDC';
import OMSDC from '@/components/configuration/OMSDC';
import SOV from '@/components/configuration/SOV';
import FarmerRecords from '@/components/configuration/FarmerRecords';
import ImportExcelModal from '@/components/configuration/ImportExcelModal';
import type { Zone } from '@/types/configuration';

type TabType = 'zones-dc' | 'wua' | 'tc' | 'villages' | 'oms' | 'sov' | 'farmer-records';

export default function ConfigurationPage() {
  const { language } = useLanguage();
  const { t } = useTranslations(language);
  const [activeTab, setActiveTab] = useState<TabType>('zones-dc');
  const [showImportModal, setShowImportModal] = useState(false);
  const [zones, setZones] = useState<Zone[]>([]);
  const [refreshKey, setRefreshKey] = useState(0);

  // Fetch zones for import modal
  useEffect(() => {
    const fetchZones = async () => {
      try {
        const data = await ConfigurationAPI.fetchZones(language);
        setZones(data);
      } catch (error) {
        console.error('Failed to fetch zones:', error);
      }
    };
    fetchZones();
  }, [language]);

  const tabs = [
    { id: 'zones-dc' as TabType, label: t('zonesDC'), component: ZonesDC },
    { id: 'wua' as TabType, label: t('wua'), component: WUADC },
    { id: 'tc' as TabType, label: t('tc'), component: TCDC },
    { id: 'villages' as TabType, label: t('villages'), component: VillagesDC },
    { id: 'oms' as TabType, label: t('oms'), component: OMSDC },
    { id: 'sov' as TabType, label: t('sov'), component: SOV },
    { id: 'farmer-records' as TabType, label: t('farmerRecords'), component: FarmerRecords },
  ];

  const ActiveComponent = tabs.find(tab => tab.id === activeTab)?.component || ZonesDC;

  const handleImportSuccess = () => {
    // Refresh data by incrementing key
    setRefreshKey(prev => prev + 1);
  };

  return (
    <div className="h-full flex flex-col p-4">
      {/* Header with Import Button */}
      <div className="mb-4 flex items-center justify-between">
        <h2 className="text-lg font-semibold tracking-tight">{t('configurationTitle')}</h2>
        
        <button
          onClick={() => setShowImportModal(true)}
          className="inline-flex items-center gap-2 rounded-md bg-green-600 px-4 py-2 text-sm font-medium text-white shadow-sm hover:bg-green-700 active:bg-green-800 transition-colors"
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
          </svg>
          {language === 'en' ? 'Import Excel' : 'एक्सेल आयात करें'}
        </button>
      </div>

      {/* Tab Navigation */}
      <div className="mb-4 border-b border-gray-200">
        <nav className="flex gap-1" aria-label="Tabs">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`
                px-4 py-2 text-sm font-medium border-b-2 transition-colors
                ${activeTab === tab.id
                  ? 'border-blue-600 text-blue-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                }
              `}
            >
              {tab.label}
            </button>
          ))}
        </nav>
      </div>

      {/* Content Area */}
      <div className="flex-1 overflow-hidden">
        <ActiveComponent key={refreshKey} />
      </div>

      {/* Import Modal */}
      {showImportModal && (
        <ImportExcelModal
          zones={zones}
          onClose={() => setShowImportModal(false)}
          onSuccess={handleImportSuccess}
        />
      )}
    </div>
  );
}