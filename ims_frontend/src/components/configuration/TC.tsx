'use client';

import { useEffect, useState } from 'react';
import { useLanguage } from '@/contexts/LanguageContext';
import { useTranslations } from '@/lib/i18n';
import { ConfigurationAPI } from '@/lib/configurationApi';
import DataGrid, { Column } from './DataGrid';
import type { TC } from '@/types/configuration';

export default function TC() {
  const { language } = useLanguage();
  const { t } = useTranslations(language);
  const [tcs, setTcs] = useState<TC[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchTCs = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await ConfigurationAPI.fetchTC(language);
      setTcs(data);
    } catch (err: any) {
      setError(err.message || 'Failed to load TCs');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchTCs();
  }, [language]);

  const columns: Column<TC>[] = [
    {
      key: 'id',
      header: t('id'),
      width: '80px',
    },
    {
      key: 'name_display',
      header: t('tcName'),
    },
    {
      key: 'wua_name',
      header: t('wua'),
      width: '200px',
    },
    {
      key: 'zone_name',
      header: t('zone'),
      width: '150px',
    },
  ];

  return (
    <div className="h-full flex flex-col">
      <div className="mb-6 flex-shrink-0">
        <h3 className="text-lg font-semibold tracking-tight">{t('tcTitle')}</h3>
        <p className="text-sm text-black/60">{t('tcDescription')}</p>
      </div>

      <div className="flex-1 overflow-hidden">
        <DataGrid
          data={tcs}
          columns={columns}
          loading={loading}
          error={error}
          emptyMessage={t('noTCsFound')}
          onRetry={fetchTCs}
        />
      </div>
    </div>
  );
}
