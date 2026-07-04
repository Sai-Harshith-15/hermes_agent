import { fetchApi } from './client';
import type { Session, SessionMessage } from '../../types';

export const sessionsApi = {
  getSessions: async (limit = 50): Promise<Session[]> => {
    return fetchApi<Session[]>(`/sessions/?limit=${limit}`);
  },
  getSessionDetail: async (sessionId: string) => {
    return fetchApi(`/sessions/${sessionId}`);
  },
  getMessages: async (sessionId: string, limit = 100): Promise<SessionMessage[]> => {
    return fetchApi<SessionMessage[]>(`/sessions/${sessionId}/messages?limit=${limit}`);
  },
  searchSessions: async (query: string): Promise<Session[]> => {
    return fetchApi<Session[]>(`/sessions/search?q=${encodeURIComponent(query)}`);
  },
  editMessage: async (sessionId: string, messageId: string, content: string) => {
    return fetchApi(`/sessions/${sessionId}/messages/${messageId}`, {
      method: 'PUT',
      body: JSON.stringify({ content })
    });
  },
  deleteMessage: async (sessionId: string, messageId: string) => {
    return fetchApi(`/sessions/${sessionId}/messages/${messageId}`, {
      method: 'DELETE'
    });
  },
  rewindSession: async (sessionId: string, messageId: string, timestamp: string) => {
    return fetchApi(`/sessions/${sessionId}/rewind`, {
      method: 'POST',
      body: JSON.stringify({ message_id: messageId, timestamp })
    });
  }
};
