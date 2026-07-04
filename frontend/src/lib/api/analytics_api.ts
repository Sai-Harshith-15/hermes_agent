import { fetchApi } from './client';

export const analyticsApi = {
  getDaily: async () => {
    return fetchApi('/analytics/daily');
  },
  getSummary: async (since?: string, by: string = 'day') => {
    const params = new URLSearchParams();
    if (since) params.set('since', since);
    params.set('by', by);
    return fetchApi(`/telemetry/analytics?${params.toString()}`);
  }
};
