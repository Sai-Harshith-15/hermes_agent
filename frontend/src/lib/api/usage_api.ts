import { fetchApi } from './client';

export interface UsageRow {
  prompt_tokens: number;
  completion_tokens: number;
  total_tokens: number;
  total_cost: number;
  request_count: number;
  agent_name?: string;
  task_id?: string;
  session_id?: string;
  key_id?: number;
}

export interface UsageSummaryRow {
  bucket: string;
  prompt_tokens: number;
  completion_tokens: number;
  total_tokens: number;
  total_cost: number;
  request_count: number;
}

export const usageApi = {
  getByTask: (taskId: string, since?: string) =>
    fetchApi<{ task_id: string; rows: UsageRow[] }>(
      `/telemetry/usage/by-task?task_id=${encodeURIComponent(taskId)}${since ? `&since=${since}` : ''}`
    ),

  getByAgent: (agentName: string, since?: string) =>
    fetchApi<{ agent_name: string; rows: UsageRow[] }>(
      `/telemetry/usage/by-agent?agent_name=${encodeURIComponent(agentName)}${since ? `&since=${since}` : ''}`
    ),

  getBySession: (sessionId: string) =>
    fetchApi<{ session_id: string; rows: UsageRow[] }>(
      `/telemetry/usage/by-session?session_id=${encodeURIComponent(sessionId)}`
    ),

  getByWorkflow: (workflowId: string, since?: string) =>
    fetchApi<{ workflow_id: string; rows: UsageRow[] }>(
      `/telemetry/usage/by-workflow?workflow_id=${encodeURIComponent(workflowId)}${since ? `&since=${since}` : ''}`
    ),

  getSummary: (since?: string, bucket: 'hour' | 'day' = 'day') =>
    fetchApi<{ bucket: string; since: string; rows: UsageSummaryRow[] }>(
      `/telemetry/usage/summary?bucket=${bucket}${since ? `&since=${since}` : ''}`
    ),
};
