
import { Routes, Route, Navigate } from 'react-router-dom';

import { DashboardScreen } from './features/dashboard/DashboardScreen';
import { AnalyticsScreen } from './features/dashboard/AnalyticsScreen';
import { NativeDashboardScreen } from './features/dashboard/NativeDashboardScreen';
import { TerminalScreen } from './features/terminal/TerminalScreen';
import { KanbanScreen } from './features/kanban/KanbanScreen';
import { SandboxScreen } from './features/sandbox/SandboxScreen';
import { WardenScreen } from './features/warden/WardenScreen';
import { VaultScreen } from './features/vault/VaultScreen';
import { ProfilesScreen } from './features/profiles/ProfilesScreen';
import { ObsidianScreen } from './features/memory/ObsidianScreen';
import { SessionsScreen } from './features/sessions/SessionsScreen';
import { ChatScreen } from './features/chat/ChatScreen';
import { TunnelsScreen } from './features/tunnels/TunnelsScreen';
import { SettingsScreen } from './features/settings/SettingsScreen';
import { ChannelsScreen } from './features/channels/ChannelsScreen';
import { WebhooksScreen } from './features/webhooks/WebhooksScreen';
import { MCPScreen } from './features/mcp/MCPScreen';
import { PluginsScreen } from './features/plugins/PluginsScreen';
import { SkillsScreen } from './features/skills/SkillsScreen';
import { ModelsScreen } from './features/models/ModelsScreen';
import { ThemesScreen } from './features/themes/ThemesScreen';
import { CheckpointsScreen } from './features/misc/CheckpointsScreen';
import { ShellHooksScreen } from './features/misc/ShellHooksScreen';
import { UsageScreen } from './features/usage/UsageScreen';

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<Navigate to="/dashboard" replace />} />
      <Route path="/dashboard" element={<DashboardScreen />} />
      <Route path="/analytics" element={<AnalyticsScreen />} />
      <Route path="/usage" element={<UsageScreen />} />
      <Route path="/native-dashboard" element={<NativeDashboardScreen />} />
      <Route path="/terminal" element={<TerminalScreen />} />
      <Route path="/kanban" element={<KanbanScreen />} />
      <Route path="/sandbox" element={<SandboxScreen />} />
      <Route path="/warden" element={<WardenScreen />} />
      <Route path="/vault" element={<VaultScreen />} />
      <Route path="/tunnels" element={<TunnelsScreen />} />
      <Route path="/channels" element={<ChannelsScreen />} />
      <Route path="/chat" element={<ChatScreen />} />
      <Route path="/profiles" element={<ProfilesScreen />} />
      <Route path="/obsidian" element={<ObsidianScreen />} />
      <Route path="/sessions" element={<SessionsScreen />} />
      <Route path="/skills" element={<SkillsScreen />} />
      <Route path="/plugins" element={<PluginsScreen />} />
      <Route path="/models" element={<ModelsScreen />} />
      <Route path="/mcps" element={<MCPScreen />} />
      <Route path="/webhooks" element={<WebhooksScreen />} />
      <Route path="/themes" element={<ThemesScreen />} />
      <Route path="/settings" element={<SettingsScreen />} />
      <Route path="/checkpoints" element={<CheckpointsScreen />} />
      <Route path="/hooks" element={<ShellHooksScreen />} />
      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  );
}
