'use client';

import { useEffect, useState } from 'react';
import { useLanguage } from '@/contexts/LanguageContext';
import { useTranslations } from '@/lib/i18n';
import { ConfigurationAPI } from '@/lib/configurationApi';
import DataGrid, { Column } from './DataGrid';
import type { WUA } from '@/types/configuration';

export default function WUA() {
  const { language } = useLanguage();
  const { t } = useTranslations(language);
  const [wuas, setWuas] = useState<WUA[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchWUAs = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await ConfigurationAPI.fetchWUA(language);
      setWuas(data);
    } catch (err: any) {
      setError(err.message || 'Failed to load WUAs');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchWUAs();
  }, [language]);

  const columns: Column<WUA>[] = [
    {
      key: 'id',
      header: t('id'),
      width: '80px',
    },
    {
      key: 'name_display',
      header: t('wuaName'),
    },
    {
      key: 'total_tc',
      header: t('totalTC'),
      width: '120px',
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
        <h3 className="text-lg font-semibold tracking-tight">{t('wuaTitle')}</h3>
        <p className="text-sm text-black/60">{t('wuaDescription')}</p>
      </div>

      <div className="flex-1 overflow-hidden">
        <DataGrid
          data={wuas}
          columns={columns}
          loading={loading}
          error={error}
          emptyMessage={t('noWUAsFound')}
          onRetry={fetchWUAs}
        />
      </div>
    </div>
  );
}
