import { fetchApi } from './client';

export interface ProfileRow {
  agent_name: string;
  system_prompt?: string;
  has_memories?: boolean;
}

export const profilesApi = {
  getProfiles: async (): Promise<ProfileRow[]> => {
    return fetchApi<ProfileRow[]>('/profiles/');
  },
  updateProfile: async (agentName: string, content: string) => {
    return fetchApi(`/profiles/${encodeURIComponent(agentName)}/config`, {
      method: 'PUT',
      body: JSON.stringify({ content })
    });
  },
  getConfig: async () => {
    return fetchApi('/profiles/config');
  }
};
