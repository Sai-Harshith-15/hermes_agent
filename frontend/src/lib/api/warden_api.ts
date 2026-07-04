import { fetchApi } from './client';
import type { WardenEvent } from '../../types';

export const wardenApi = {
  getEvents: async (): Promise<WardenEvent[]> => {
    return fetchApi<WardenEvent[]>('/warden/events');
  },
  triggerProbe: async () => {
    return fetchApi('/warden/trigger_probe', { method: 'POST' });
  },
  triggerLoopDetection: async () => {
    return fetchApi('/warden/trigger_loop_detection', { method: 'POST' });
  },
  heal: async (eventId: string | number, action: string) => {
    return fetchApi('/warden/heal', {
      method: 'POST',
      body: JSON.stringify({ event_id: eventId, action })
    });
  }
};
