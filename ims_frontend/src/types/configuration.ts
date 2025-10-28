// Configuration Data Types

export interface Zone {
  id: number;
  name: string;
  name_display: string;
  zone_eng: string;
  zone_hn?: string;
}

export interface WUA {
  id: number;
  name: string;
  name_display: string;
  total_tc: number;
  zone_id: number;
  zone_name: string;
}

export interface TC {
  id: number;
  name: string;
  name_display: string;
  wua_id: number;
  wua_name: string;
  zone_id: number;
  zone_name: string;
}

export interface Village {
  id: number;
  name: string;
  name_display: string;
  tc_id: number;
  tc_name: string;
  wua_id: number;
  wua_name: string;
  zone_id: number;
  zone_name: string;
}

export interface OMS {
  id: number;
  name: string;
  name_display: string;
  village_id: number;
  village_name: string;
  tc_id: number;
  tc_name: string;
  wua_id: number;
  wua_name: string;
  zone_id: number;
  zone_name: string;
}

export interface Farmer {
  id: number;
  farmer_code: string;
  name: string;
  name_display: string;
  khasra_no: string;
  area_ha: number;
  oms_id: number;
  oms_name: string;
  village_id: number;
  village_name: string;
  tc_id: number;
  tc_name: string;
  wua_id: number;
  wua_name: string;
  zone_id: number;
  zone_name: string;
}

export type EntityType = 'zones' | 'wua' | 'tc' | 'villages' | 'oms' | 'farmers';
// Language type is now defined in contexts/LanguageContext.tsx
export type { Language } from '@/contexts/LanguageContext';

export interface ApiResponse<T> {
  success: boolean;
  entity: string;
  language: string;
  count: number;
  data: T[];
  error?: string;
}
