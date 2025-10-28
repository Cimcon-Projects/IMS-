'use client';

import { useEffect, useState } from 'react';
import { useLanguage } from '@/contexts/LanguageContext';
import { useTranslations } from '@/lib/i18n';
import { ConfigurationAPI } from '@/lib/configurationApi';
import DataGrid, { Column } from './DataGrid';
import type { OMS } from '@/types/configuration';

export default function OMS() {
  const { language } = useLanguage();
  const { t } = useTranslations(language);
  const [omsList, setOmsList] = useState<OMS[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchOMS = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await ConfigurationAPI.fetchOMS(language);
      setOmsList(data);
    } catch (err: any) {
      setError(err.message || 'Failed to load OMS');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchOMS();
  }, [language]);

  const columns: Column<OMS>[] = [
    {
      key: 'id',
      header: t('id'),
      width: '80px',
    },
    {
      key: 'name_display',
      header: t('omsName'),
      width: '150px',
    },
    {
      key: 'village_name',
      header: t('village'),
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
          onRetry={fetchOMS}
        />
      </div>
    </div>
  );
}
