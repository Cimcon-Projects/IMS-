/**
 * Centralized API Configuration
 * 
 * This file contains all API base URLs used throughout the application.
 * Developers should only need to modify this file when changing API endpoints.
 * 
 * The API_BASE_URL is read from the environment variable NEXT_PUBLIC_API_BASE_URL
 * and falls back to a default value if not set.
 */

// Main API Base URL - Must be set in .env.local as NEXT_PUBLIC_API_BASE_URL
// No fallback - this forces developers to configure .env.local properly
export const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL!;

// Validate that the API URL is configured
if (!API_BASE_URL) {
  throw new Error(
    'NEXT_PUBLIC_API_BASE_URL is not defined. Please set it in .env.local file.\n' +
    'Example: NEXT_PUBLIC_API_BASE_URL=http://199.199.51.251:8000'
  );
}

// Specific API endpoints
export const API_ENDPOINTS = {
  // Configuration endpoints
  CONFIGURATION: `${API_BASE_URL}/configuration`,
  CONFIGURATION_DATA: `${API_BASE_URL}/configuration/data/`,
  CONFIGURATION_ZONES: `${API_BASE_URL}/configuration/zones`,
  CONFIGURATION_WUAS: `${API_BASE_URL}/configuration/wuas`,
  CONFIGURATION_TCS: `${API_BASE_URL}/configuration/tcs`,
  CONFIGURATION_VILLAGES: `${API_BASE_URL}/configuration/villages`,
  CONFIGURATION_OMS: `${API_BASE_URL}/configuration/oms`,
  CONFIGURATION_FARMERS: `${API_BASE_URL}/configuration/farmers`,
  CONFIGURATION_PROCESS_HINDI_EXCEL: `${API_BASE_URL}/configuration/process-hindi-excel/`,
  
  // User Management endpoints
  USER_MANAGEMENT_USERS: `${API_BASE_URL}/user_management/users/`,
  USER_MANAGEMENT_USERS_LIST: `${API_BASE_URL}/user_management/users/list/`,
  USER_MANAGEMENT_LOGIN: `${API_BASE_URL}/user_management/login/`,
  USER_MANAGEMENT_GUEST_LOGIN: `${API_BASE_URL}/user_management/guest-login/`,
} as const;

/**
 * Helper function to get a user-specific endpoint
 * @param userId - The user ID
 * @returns The full URL for the user endpoint
 */
export const getUserEndpoint = (userId: number): string => {
  return `${API_BASE_URL}/user_management/users/${userId}/`;
};

/**
 * Helper function to build configuration entity endpoints
 * @param entity - The entity type (zones, wuas, tcs, villages, oms, farmers)
 * @param id - Optional entity ID
 * @returns The full URL for the entity endpoint
 */
export const getConfigurationEndpoint = (
  entity: 'zones' | 'wuas' | 'tcs' | 'villages' | 'oms' | 'farmers',
  id?: number
): string => {
  const baseUrl = `${API_BASE_URL}/configuration/${entity}`;
  return id ? `${baseUrl}/${id}/` : baseUrl;
};
