import { fetchApi } from './client';

interface Webhook {
  id: string;
  name: string;
  target_url: string;
  event_filter?: string;
  enabled?: boolean;
}

interface ShellHookRow {
  event: string;
  command: string;
  matcher?: string;
  timeout?: number;
  enabled?: boolean;
}

export const hooksApi = {
  // Webhooks
  getWebhooks: async (): Promise<Webhook[]> => {
    return fetchApi<Webhook[]>('/ops/hooks/webhooks');
  },
  createWebhook: async (data: { name: string; target_url: string; event_filter?: string }): Promise<{ one_time_secret?: string }> => {
    return fetchApi<{ one_time_secret?: string }>('/ops/hooks/webhooks', {
      method: 'POST',
      body: JSON.stringify(data)
    });
  },
  toggleWebhook: async (hookId: string) => {
    return fetchApi(`/ops/hooks/webhooks/${hookId}/toggle`, { method: 'POST' });
  },

  // Shell Hooks
  getShellHooks: async (): Promise<ShellHookRow[]> => {
    return fetchApi<ShellHookRow[]>('/ops/hooks/shell');
  },
  createShellHook: async (hook: { event: string; command: string; matcher: string; timeout?: number }) => {
    return fetchApi('/ops/hooks/shell', {
      method: 'POST',
      body: JSON.stringify(hook)
    });
  },
  deleteShellHook: async (event: string) => {
    return fetchApi(`/ops/hooks/shell/${encodeURIComponent(event)}`, { method: 'DELETE' });
  },
  approveShellHook: async (event: string) => {
    return fetchApi(`/ops/hooks/shell/${encodeURIComponent(event)}/approve`, { method: 'POST' });
  }
};
