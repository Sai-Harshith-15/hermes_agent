import { fetchApi } from './client';
import type { ApiKey } from '../../types';

export const vaultApi = {
  getKeys: async (): Promise<ApiKey[]> => {
    return fetchApi<ApiKey[]>('/vault');
  },
  addKey: async (provider: string, key: string) => {
    return fetchApi('/vault/add', {
      method: 'POST',
      body: JSON.stringify({ provider, key })
    });
  },
  revealKey: async (key_id: string): Promise<{ key?: string }> => {
    return fetchApi<{ key?: string }>('/vault/reveal', {
      method: 'POST',
      body: JSON.stringify({ key_id })
    });
  },
  rotateKey: async (key_id: string): Promise<{ message?: string }> => {
    return fetchApi<{ message?: string }>('/vault/rotate', {
      method: 'POST',
      body: JSON.stringify({ key_id })
    });
  }
};
