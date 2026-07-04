import { fetchApi } from './client';
import type { Task } from '../../types';

export const kanbanApi = {
  getTasks: async (limit: number = 100): Promise<Task[]> => {
    return fetchApi<Task[]>(`/kanban/tasks?limit=${limit}`);
  },
  getWorkflows: async (limit: number = 50) => {
    return fetchApi(`/kanban/workflows?limit=${limit}`);
  },
  updateTaskStatus: async (taskId: string | number, status: string) => {
    return fetchApi(`/kanban/tasks/${taskId}/status`, {
      method: 'POST',
      body: JSON.stringify({ status })
    });
  }
};
