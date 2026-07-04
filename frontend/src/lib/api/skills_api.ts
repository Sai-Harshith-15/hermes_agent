import { fetchApi } from './client';
import type { Skill } from '../../types';

export const skillsApi = {
  getSkills: async (): Promise<Skill[]> => {
    return fetchApi<Skill[]>('/skills/');
  },
  getCuratorStatus: async (): Promise<{ status: string }> => {
    return fetchApi<{ status: string }>('/skills/curator');
  },
  toggleCurator: async (action: 'pause' | 'resume') => {
    return fetchApi(`/skills/curator/toggle?action=${action}`, { method: 'POST' });
  },
  toggleSkill: async (skillId: string, enabled: boolean) => {
    return fetchApi('/skills/toggle', {
      method: 'POST',
      body: JSON.stringify({ skill_id: skillId, enabled })
    });
  },
  installSkill: async (skillId: string) => {
    return fetchApi('/skills/install', {
      method: 'POST',
      body: JSON.stringify({ skill_id: skillId })
    });
  },
  updateAll: async () => {
    return fetchApi('/skills/update-all', { method: 'POST' });
  }
};
