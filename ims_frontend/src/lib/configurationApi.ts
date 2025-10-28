// Configuration API Utility

import type { 
  Zone, 
  WUA, 
  TC, 
  Village, 
  OMS, 
  Farmer, 
  EntityType, 
  Language, 
  ApiResponse 
} from '@/types/configuration';
import { API_ENDPOINTS, getConfigurationEndpoint } from '@/lib/apiConfig';

const API_BASE_URL = API_ENDPOINTS.CONFIGURATION;

interface FetchConfigParams {
  entity: EntityType;
  lang?: Language;
  zone_id?: number;
  wua_id?: number;
  tc_id?: number;
  village_id?: number;
  oms_id?: number;
}

export class ConfigurationAPI {
  /**
   * Fetch configuration data from the backend
   */
  static async fetchData<T>(params: FetchConfigParams): Promise<ApiResponse<T>> {
    const queryParams = new URLSearchParams();
    queryParams.append('entity', params.entity);
    
    if (params.lang) queryParams.append('lang', params.lang);
    if (params.zone_id) queryParams.append('zone_id', params.zone_id.toString());
    if (params.wua_id) queryParams.append('wua_id', params.wua_id.toString());
    if (params.tc_id) queryParams.append('tc_id', params.tc_id.toString());
    if (params.village_id) queryParams.append('village_id', params.village_id.toString());
    if (params.oms_id) queryParams.append('oms_id', params.oms_id.toString());

    const url = `${API_BASE_URL}/data/?${queryParams.toString()}`;

    try {
      const response = await fetch(url, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || 'Failed to fetch data');
      }

      return data;
    } catch (error) {
      console.error('API Error:', error);
      throw error;
    }
  }

  /**
   * Fetch zones
   */
  static async fetchZones(lang: Language = 'en'): Promise<Zone[]> {
    const response = await this.fetchData<Zone>({ entity: 'zones', lang });
    return response.data;
  }

  /**
   * Fetch WUA (optionally filtered by zone)
   */
  static async fetchWUA(lang: Language = 'en', zone_id?: number): Promise<WUA[]> {
    const response = await this.fetchData<WUA>({ entity: 'wua', lang, zone_id });
    return response.data;
  }

  /**
   * Fetch TC (optionally filtered by WUA)
   */
  static async fetchTC(lang: Language = 'en', wua_id?: number): Promise<TC[]> {
    const response = await this.fetchData<TC>({ entity: 'tc', lang, wua_id });
    return response.data;
  }

  /**
   * Fetch Villages (optionally filtered by TC)
   */
  static async fetchVillages(lang: Language = 'en', tc_id?: number): Promise<Village[]> {
    const response = await this.fetchData<Village>({ entity: 'villages', lang, tc_id });
    return response.data;
  }

  /**
   * Fetch OMS (optionally filtered by Village)
   */
  static async fetchOMS(lang: Language = 'en', village_id?: number): Promise<OMS[]> {
    const response = await this.fetchData<OMS>({ entity: 'oms', lang, village_id });
    return response.data;
  }

  /**
   * Fetch Farmers (optionally filtered by OMS)
   */
  static async fetchFarmers(lang: Language = 'en', oms_id?: number): Promise<Farmer[]> {
    const response = await this.fetchData<Farmer>({ entity: 'farmers', lang, oms_id });
    return response.data;
  }

  /**
   * Update zone name
   */
  static async updateZone(zoneId: number, data: { zone_eng?: string; zone_hn?: string }): Promise<Zone> {
    const url = `${API_BASE_URL}/zones/${zoneId}/`;

    try {
      const response = await fetch(url, {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(data),
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.error || 'Failed to update zone');
      }

      return result.data;
    } catch (error) {
      console.error('API Error:', error);
      throw error;
    }
  }

  /**
   * Update WUA name and/or zone
   */
  static async updateWUA(wuaId: number, data: { wua_eng?: string; wua_hn?: string; zone_id?: number }): Promise<WUA> {
    const url = `${API_BASE_URL}/wuas/${wuaId}/`;

    try {
      const response = await fetch(url, {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(data),
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.error || 'Failed to update WUA');
      }

      return result.data;
    } catch (error) {
      console.error('API Error:', error);
      throw error;
    }
  }

  /**
   * Update TC name and/or WUA
   */
  static async updateTC(tcId: number, data: { tc_eng?: string; tc_hn?: string; wua_id?: number }): Promise<TC> {
    const url = `${API_BASE_URL}/tcs/${tcId}/`;

    try {
      const response = await fetch(url, {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(data),
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.error || 'Failed to update TC');
      }

      return result.data;
    } catch (error) {
      console.error('API Error:', error);
      throw error;
    }
  }

  /**
   * Update Village name and/or TC
   */
  static async updateVillage(villageId: number, data: { village_eng?: string; village_hn?: string; tc_id?: number }): Promise<Village> {
    const url = `${API_BASE_URL}/villages/${villageId}/`;

    try {
      const response = await fetch(url, {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(data),
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.error || 'Failed to update Village');
      }

      return result.data;
    } catch (error) {
      console.error('API Error:', error);
      throw error;
    }
  }

  /**
   * Update OMS name and/or Village
   */
  static async updateOMS(omsId: number, data: { oms_eng?: string; oms_hn?: string; village_id?: number }): Promise<OMS> {
    const url = `${API_BASE_URL}/oms/${omsId}/`;

    try {
      const response = await fetch(url, {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(data),
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.error || 'Failed to update OMS');
      }

      return result.data;
    } catch (error) {
      console.error('API Error:', error);
      throw error;
    }
  }

  /**
   * Update Farmer name and/or OMS
   */
  static async updateFarmer(farmerId: number, data: { farmer_eng?: string; farmer_hn?: string; oms_id?: number }): Promise<Farmer> {
    const url = `${API_BASE_URL}/farmers/${farmerId}/`;

    try {
      const response = await fetch(url, {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(data),
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.error || 'Failed to update Farmer');
      }

      return result.data;
    } catch (error) {
      console.error('API Error:', error);
      throw error;
    }
  }
}
