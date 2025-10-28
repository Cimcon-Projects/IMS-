'use client';

import { useEffect, useState } from 'react';
import { useLanguage } from '@/contexts/LanguageContext';
import { useTranslations } from '@/lib/i18n';
import { ConfigurationAPI } from '@/lib/configurationApi';
import DataGrid, { Column } from './DataGrid';
import type { Village } from '@/types/configuration';

export default function Villages() {
  const { language } = useLanguage();
  const { t } = useTranslations(language);
  const [villages, setVillages] = useState<Village[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchVillages = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await ConfigurationAPI.fetchVillages(language);
      setVillages(data);
    } catch (err: any) {
      setError(err.message || 'Failed to load villages');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchVillages();
  }, [language]);

  const columns: Column<Village>[] = [
    {
      key: 'id',
      header: t('id'),
      width: '80px',
    },
    {
      key: 'name_display',
      header: t('villageName'),
    },
    {
      key: 'tc_name',
      header: t('tc'),
      width: '180px',
    },
    {
      key: 'wua_name',
      header: t('wua'),
      width: '180px',
    },
    {
      key: 'zone_name',
      header: t('zone'),
      width: '120px',
    },
  ];

  return (
    <div className="h-full flex flex-col">
      <div className="mb-6 flex-shrink-0">
        <h3 className="text-lg font-semibold tracking-tight">{t('villagesTitle')}</h3>
        <p className="text-sm text-black/60">{t('villagesDescription')}</p>
      </div>

      <div className="flex-1 overflow-hidden">
        <DataGrid
          data={villages}
          columns={columns}
          loading={loading}
          error={error}
          emptyMessage={t('noVillagesFound')}
          onRetry={fetchVillages}
        />
      </div>
    </div>
  );
}
