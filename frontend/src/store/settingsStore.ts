import { create } from 'zustand';
import type { HostMetrics, AgentLog } from '../types';

interface SettingsState {
  hostMetrics: HostMetrics | null;
  logs: AgentLog[];
  wsConnected: boolean;
  setHostMetrics: (metrics: HostMetrics) => void;
  setLogs: (logs: AgentLog[]) => void;
  addLog: (log: AgentLog) => void;
  setWsConnected: (connected: boolean) => void;
}

export const useSettingsStore = create<SettingsState>((set) => ({
  hostMetrics: null,
  logs: [],
  wsConnected: false,
  setHostMetrics: (metrics) => set({ hostMetrics: metrics }),
  setLogs: (logs) => set({ logs: logs }),
  addLog: (log) => set((state) => ({ logs: [...state.logs, log] })),
  setWsConnected: (connected) => set({ wsConnected: connected }),
}));
