import { fetchApi } from './client';

interface TunnelInfo {
  id?: number;
  name?: string;
  url: string;
  target?: string;
  status?: string;
}

export const tunnelsApi = {
  getTunnelUrl: async (): Promise<TunnelInfo | TunnelInfo[]> => {
    return fetchApi<TunnelInfo | TunnelInfo[]>('/tunnels/url');
  }
};
