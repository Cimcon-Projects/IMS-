// i18n Translations for static text
// This file contains translations for UI labels, buttons, and static text
// Database content (zones, villages, farmers, etc.) comes from separate columns

import type { Language } from '@/contexts/LanguageContext';

export const translations = {
  en: {
    // Header
    home: 'Home',
    notifications: 'Notifications',
    logout: 'Logout',
    
    // Sidebar
    dashboard: 'Dashboard',
    configuration: 'Configuration',
    userManagement: 'User Management',
    reports: 'Reports',
    settings: 'Settings',
    
    // Configuration Page
    configurationTitle: 'Configuration',
    configurationDescription: 'Manage system configuration',
    
    // Tabs
    zonesDC: 'Zones – DC',
    wua: 'WUA',
    tc: 'TC',
    villages: 'Villages',
    oms: 'OMS',
    sov: 'SOV',
    farmerRecords: 'Farmer Records',
    
    // Zone Tab
    zonesDCTitle: 'Zones – DC (Distributory Committee)',
    zonesDCDescription: 'Manage distributory committee zones',
    
    // WUA Tab
    wuaTitle: 'Water User Associations',
    wuaDescription: 'Manage water user associations',
    
    // TC Tab
    tcTitle: 'TC (Tertiary Canal)',
    tcDescription: 'Manage tertiary canal configuration',
    
    // Villages Tab
    villagesTitle: 'Villages',
    villagesDescription: 'Manage village information',
    
    // OMS Tab
    omsTitle: 'OMS (Operation & Maintenance Section)',
    omsDescription: 'Manage OMS configuration',
    
    // SOV Tab
    sovTitle: 'SOV (Schedule of Volumes)',
    sovDescription: 'Manage SOV configuration',
    
    // Farmer Records Tab
    farmerRecordsTitle: 'Farmer Records',
    farmerRecordsDescription: 'Manage farmer records and information',
    
    // Table Headers
    id: 'ID',
    zoneName: 'Zone Name',
    wuaName: 'WUA Name',
    totalTC: 'Total TC',
    zone: 'Zone',
    tcName: 'TC Name',
    villageName: 'Village Name',
    omsName: 'OMS Name',
    village: 'Village',
    farmerCode: 'Farmer Code',
    farmerName: 'Farmer Name',
    khasraNo: 'Khasra No',
    areaHa: 'Area (Ha)',
    
    // Data Grid
    loadingData: 'Loading data...',
    errorLoadingData: 'Error loading data',
    tryAgain: 'Try again',
    noDataAvailable: 'No data available',
    noZonesFound: 'No zones found',
    noWUAsFound: 'No WUAs found',
    noTCsFound: 'No TCs found',
    noVillagesFound: 'No villages found',
    noOMSFound: 'No OMS found',
    noFarmerRecordsFound: 'No farmer records found',
    
    // User Management
    userManagementTitle: 'User Management',
    userManagementDescription: 'View and manage all users in the system',
    addUser: 'Add User',
    name: 'Name',
    email: 'Email',
    role: 'Role',
    actions: 'Actions',
    edit: 'Edit',
    
    // Common
    loading: 'Loading...',
    error: 'Error',
    success: 'Success',
    cancel: 'Cancel',
    save: 'Save',
    delete: 'Delete',
    confirm: 'Confirm',
    close: 'Close',
  },
  hi: {
    // Header
    home: 'होम',
    notifications: 'सूचनाएं',
    logout: 'लॉगआउट',
    
    // Sidebar
    dashboard: 'डैशबोर्ड',
    configuration: 'कॉन्फ़िगरेशन',
    userManagement: 'उपयोगकर्ता प्रबंधन',
    reports: 'रिपोर्ट',
    settings: 'सेटिंग्स',
    
    // Configuration Page
    configurationTitle: 'कॉन्फ़िगरेशन',
    configurationDescription: 'सिस्टम कॉन्फ़िगरेशन प्रबंधित करें',
    
    // Tabs
    zonesDC: 'ज़ोन – डीसी',
    wua: 'जल उपभोक्ता संस्था',
    tc: 'टीसी',
    villages: 'गाँव',
    oms: 'ओएमएस',
    sov: 'एसओवी',
    farmerRecords: 'किसान रिकॉर्ड',
    
    // Zone Tab
    zonesDCTitle: 'ज़ोन – डीसी (वितरण समिति)',
    zonesDCDescription: 'वितरण समिति क्षेत्रों का प्रबंधन करें',
    
    // WUA Tab
    wuaTitle: 'जल उपभोक्ता संस्थाएं',
    wuaDescription: 'जल उपभोक्ता संस्थाओं का प्रबंधन करें',
    
    // TC Tab
    tcTitle: 'टीसी (तृतीयक नहर)',
    tcDescription: 'तृतीयक नहर कॉन्फ़िगरेशन प्रबंधित करें',
    
    // Villages Tab
    villagesTitle: 'गाँव',
    villagesDescription: 'गाँव की जानकारी प्रबंधित करें',
    
    // OMS Tab
    omsTitle: 'ओएमएस (संचालन और रखरखाव अनुभाग)',
    omsDescription: 'ओएमएस कॉन्फ़िगरेशन प्रबंधित करें',
    
    // SOV Tab
    sovTitle: 'एसओवी (मात्रा की अनुसूची)',
    sovDescription: 'एसओवी कॉन्फ़िगरेशन प्रबंधित करें',
    
    // Farmer Records Tab
    farmerRecordsTitle: 'किसान रिकॉर्ड',
    farmerRecordsDescription: 'किसान रिकॉर्ड और जानकारी प्रबंधित करें',
    
    // Table Headers
    id: 'आईडी',
    zoneName: 'ज़ोन का नाम',
    wuaName: 'जल उपभोक्ता संस्था का नाम',
    totalTC: 'कुल टीसी',
    zone: 'ज़ोन',
    tcName: 'टीसी का नाम',
    villageName: 'गाँव का नाम',
    omsName: 'ओएमएस का नाम',
    village: 'गाँव',
    farmerCode: 'किसान कोड',
    farmerName: 'किसान का नाम',
    khasraNo: 'खसरा नंबर',
    areaHa: 'क्षेत्रफल (हेक्टेयर)',
    
    // Data Grid
    loadingData: 'डेटा लोड हो रहा है...',
    errorLoadingData: 'डेटा लोड करने में त्रुटि',
    tryAgain: 'पुनः प्रयास करें',
    noDataAvailable: 'कोई डेटा उपलब्ध नहीं है',
    noZonesFound: 'कोई ज़ोन नहीं मिला',
    noWUAsFound: 'कोई जल उपभोक्ता संस्था नहीं मिली',
    noTCsFound: 'कोई टीसी नहीं मिली',
    noVillagesFound: 'कोई गाँव नहीं मिला',
    noOMSFound: 'कोई ओएमएस नहीं मिला',
    noFarmerRecordsFound: 'कोई किसान रिकॉर्ड नहीं मिला',
    
    // User Management
    userManagementTitle: 'उपयोगकर्ता प्रबंधन',
    userManagementDescription: 'सिस्टम में सभी उपयोगकर्ताओं को देखें और प्रबंधित करें',
    addUser: 'उपयोगकर्ता जोड़ें',
    name: 'नाम',
    email: 'ईमेल',
    role: 'भूमिका',
    actions: 'क्रियाएं',
    edit: 'संपादित करें',
    
    // Common
    loading: 'लोड हो रहा है...',
    error: 'त्रुटि',
    success: 'सफलता',
    cancel: 'रद्द करें',
    save: 'सहेजें',
    delete: 'हटाएं',
    confirm: 'पुष्टि करें',
    close: 'बंद करें',
  },
};

export type TranslationKey = keyof typeof translations.en;

// Helper function to get translated text
export function t(key: TranslationKey, lang: Language = 'en'): string {
  return translations[lang][key] || translations.en[key] || key;
}

// Hook for using translations in components
export function useTranslations(lang: Language) {
  return {
    t: (key: TranslationKey) => t(key, lang),
    translations: translations[lang],
  };
}
