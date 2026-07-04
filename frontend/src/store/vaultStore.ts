import { create } from 'zustand';
import type { ApiKey } from '../types';

interface VaultState {
  apiKeys: ApiKey[];
  setApiKeys: (keys: ApiKey[]) => void;
  addApiKey: (key: ApiKey) => void;
  updateApiKey: (key: ApiKey) => void;
}

export const useVaultStore = create<VaultState>((set) => ({
  apiKeys: [],
  setApiKeys: (keys) => set({ apiKeys: keys }),
  addApiKey: (key) => set((state) => ({ apiKeys: [...state.apiKeys, key] })),
  updateApiKey: (key) => set((state) => {
    const idx = state.apiKeys.findIndex(k => k.id === key.id);
    if (idx !== -1) {
      const copy = [...state.apiKeys];
      copy[idx] = key;
      return { apiKeys: copy };
    }
    return { apiKeys: [...state.apiKeys, key] };
  })
}));
