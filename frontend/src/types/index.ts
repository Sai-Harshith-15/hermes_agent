// Centralized TypeScript interfaces for Hermes Mission Control
// Replacing 51 `any` usages with proper types.

export interface HostMetrics {
  cpu_pct?: number;
  cpu_usage?: number;
  mem_pct?: number;
  mem_used?: number;
  ram_used?: number;
  ram_total?: number;
  storage_used?: number;
  storage_total?: number;
  disk_pct?: number;
  uptime_seconds?: number;
  daemon_status?: string;
}

export interface AgentLog {
  ts?: string;
  level?: string;
  log_level?: string;
  msg?: string;
  message?: string;
  agent?: string;
  source?: string;
  timestamp?: string;
}

export interface ApiKey {
  id?: string | number;
  provider: string;
  label: string;
  key: string;
  created_at?: string;
  status?: 'active' | 'inactive' | 'revoked' | 'Active' | 'Rate-Limited' | 'Fallback Ready';
  key_id?: string;
  masked_key?: string;
  current_usage_pct?: number;
  rpm_limit?: number;
}

export type VaultEntry = ApiKey;

export interface Session {
  id: string;
  name?: string;
  status: 'active' | 'idle' | 'closed' | 'running' | 'Active' | string;
  started_at?: string;
  agent?: string;
  profile_name?: string;
  start_time?: string;
  model_route?: string;
}

export interface SessionMessage {
  id: string | number;
  role: 'user' | 'agent' | 'system' | 'tool' | string;
  content?: string;
  message?: string;
  ts?: string;
  timestamp?: string;
  tool_name?: string;
  token_cost?: number;
}

export interface Task {
  id: string | number;
  title?: string;
  description?: string;
  status: 'todo' | 'in_progress' | 'review' | 'done' | string;
  priority?: 'low' | 'medium' | 'high' | string;
  assignee?: string;
  created_at?: string;
  updated_at?: string;
  agent_name?: string;
  payload?: Record<string, unknown>;
  epic?: string;
}

export interface KanbanColumn {
  id: string;
  title: string;
  task_ids: Array<string | number>;
}

export interface DashboardTask extends Task {
  status: 'todo' | 'in_progress' | 'review' | 'done' | string;
}

export interface WardenJob {
  id: string | number;
  name: string;
  schedule: string;
  last_run?: string;
  next_run?: string;
  status?: 'active' | 'paused' | 'failed';
}

export interface WardenEvent {
  id: string | number;
  timestamp: string;
  severity: 'CRITICAL' | 'WARNING' | 'INFO';
  agent: string;
  message: string;
  event_type?: string;
  key_ref?: string;
  agent_ref?: string;
  reasoning?: string;
  action_taken?: string;
}

export interface MCPServer {
  id?: string | number;
  name: string;
  url: string;
  enabled?: boolean;
  status?: 'online' | 'offline' | 'unknown';
}

export interface PluginManifest {
  id?: string;
  name: string;
  version: string;
  enabled: boolean;
  entry?: string;
  entrypoint?: string;
  entry_path?: string;
  description?: string;
  author?: string;
}

export interface Checkpoint {
  id: string | number;
  filename?: string;
  label?: string;
  created_at?: string;
  size_bytes?: number;
}

export interface Profile {
  id: string | number;
  name: string;
  role: string;
  capabilities: string[];
}

export interface Skill {
  id: string | number;
  name: string;
  description: string;
  learned_at?: string;
  confidence?: number;
  content?: string;
  enabled?: boolean;
}

export interface ShellHook {
  id?: string | number;
  event: string;
  command: string;
  matcher?: string;
  timeout?: number;
  enabled?: boolean;
}

export interface Theme {
  id: string;
  name: string;
  colors?: Record<string, string>;
}

export interface UsageMetric {
  ts: string;
  task_id?: string;
  agent_name?: string;
  session_id?: string;
  workflow_id?: string;
  tokens_in?: number;
  tokens_out?: number;
  cost_usd?: number;
}

export interface NavItemProps {
  id: string;
  icon: React.ComponentType<{ size?: number }>;
  label: string;
  current: string;
  set: (id: string) => void;
}
