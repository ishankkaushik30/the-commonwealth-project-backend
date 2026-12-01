/**
 * The Wealth Project — Global App & Session Context
 * Parent Legal Entity: J Qube Innovations Private Limited
 */

import React, { createContext, useContext, useState, useEffect } from 'react';
import { apiClient } from '../api/client';
import { SessionMode, SupportedLocale, ApiLogEntry } from '../api/types';

interface AppContextType {
  mode: SessionMode;
  setMode: (mode: SessionMode) => void;
  token: string | null;
  setToken: (token: string | null) => void;
  guestSessionId: string;
  resetGuestSession: () => void;
  locale: SupportedLocale;
  setLocale: (locale: SupportedLocale) => void;
  logs: ApiLogEntry[];
  clearLogs: () => void;
  isInspectorOpen: boolean;
  setIsInspectorOpen: (open: boolean) => void;
  isPledgeAcknowledged: boolean;
  setIsPledgeAcknowledged: (ack: boolean) => void;
  monthlyIncomeTier: string;
  setMonthlyIncomeTier: (tier: string) => void;
}

const AppContext = createContext<AppContextType | undefined>(undefined);

export const AppProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [mode, setModeState] = useState<SessionMode>(apiClient.getSessionMode());
  const [token, setTokenState] = useState<string | null>(apiClient.getAuthToken());
  const [guestSessionId, setGuestSessionId] = useState<string>(apiClient.getGuestSessionId());
  const [locale, setLocaleState] = useState<SupportedLocale>(apiClient.getLocale());
  const [logs, setLogs] = useState<ApiLogEntry[]>([]);
  const [isInspectorOpen, setIsInspectorOpen] = useState<boolean>(false);
  const [isPledgeAcknowledged, setIsPledgeAcknowledged] = useState<boolean>(false);
  const [monthlyIncomeTier, setMonthlyIncomeTier] = useState<string>('TIER_2_20K_TO_50K');

  useEffect(() => {
    const unsubscribe = apiClient.subscribeLogs((newLogs) => {
      setLogs(newLogs);
    });
    return () => {
      unsubscribe();
    };
  }, []);

  const setMode = (newMode: SessionMode) => {
    apiClient.setSessionMode(newMode);
    setModeState(newMode);
  };

  const setToken = (newToken: string | null) => {
    apiClient.setAuthToken(newToken);
    setTokenState(newToken);
    setModeState(apiClient.getSessionMode());
  };

  const resetGuestSession = () => {
    apiClient.resetGuestSession();
    setGuestSessionId(apiClient.getGuestSessionId());
  };

  const setLocale = (newLocale: SupportedLocale) => {
    apiClient.setLocale(newLocale);
    setLocaleState(newLocale);
  };

  const clearLogs = () => {
    apiClient.clearLogs();
  };

  return (
    <AppContext.Provider
      value={{
        mode,
        setMode,
        token,
        setToken,
        guestSessionId,
        resetGuestSession,
        locale,
        setLocale,
        logs,
        clearLogs,
        isInspectorOpen,
        setIsInspectorOpen,
        isPledgeAcknowledged,
        setIsPledgeAcknowledged,
        monthlyIncomeTier,
        setMonthlyIncomeTier,
      }}
    >
      {children}
    </AppContext.Provider>
  );
};

export const useApp = () => {
  const context = useContext(AppContext);
  if (!context) {
    throw new Error('useApp must be used within an AppProvider');
  }
  return context;
};
