import { useState, useEffect } from 'react';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip as RechartsTooltip,
  Legend, ResponsiveContainer, LineChart, Line,
} from 'recharts';
import { Zap, DollarSign, Clock, Filter } from 'lucide-react';
import { usageApi } from '../../lib/api/usage_api';
import type { UsageSummaryRow } from '../../lib/api/usage_api';

export function UsageScreen() {
  const [summary, setSummary] = useState<UsageSummaryRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [since, setSince] = useState('7d');
  const [bucket, setBucket] = useState<'hour' | 'day'>('day');

  useEffect(() => {
    const fetchSummary = async () => {
      setLoading(true);
      try {
        const res = await usageApi.getSummary(since, bucket);
        setSummary(res.rows);
      } catch (err: unknown) {
        setError(err instanceof Error ? err.message : String(err));
      } finally {
        setLoading(false);
      }
    };
    fetchSummary();
  }, [since, bucket]);

  const totals = summary.reduce(
    (acc, row) => ({
      prompt: acc.prompt + row.prompt_tokens,
      completion: acc.completion + row.completion_tokens,
      total: acc.total + row.total_tokens,
      cost: acc.cost + row.total_cost,
      requests: acc.requests + row.request_count,
    }),
    { prompt: 0, completion: 0, total: 0, cost: 0, requests: 0 }
  );

  if (error) return <div className="text-red-400 p-6">Error: {error}</div>;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center space-x-3">
          <Zap className="text-yellow-500" size={24} />
          <h2 className="text-2xl font-bold text-gray-100">Token Usage</h2>
        </div>
        <div className="flex items-center space-x-3">
          <Filter size={16} className="text-gray-400" />
          <select
            value={since}
            onChange={(e) => setSince(e.target.value)}
            className="bg-gray-800 border border-gray-700 rounded px-3 py-1 text-sm text-gray-200"
          >
            <option value="1d">Last 24h</option>
            <option value="7d">Last 7 days</option>
            <option value="30d">Last 30 days</option>
            <option value="90d">Last 90 days</option>
          </select>
          <select
            value={bucket}
            onChange={(e) => setBucket(e.target.value as 'hour' | 'day')}
            className="bg-gray-800 border border-gray-700 rounded px-3 py-1 text-sm text-gray-200"
          >
            <option value="hour">Hourly</option>
            <option value="day">Daily</option>
          </select>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <StatCard icon={<Zap size={20} className="text-blue-400" />} label="Total Tokens" value={totals.total.toLocaleString()} />
        <StatCard icon={<DollarSign size={20} className="text-green-400" />} label="Total Cost" value={`$${totals.cost.toFixed(4)}`} />
        <StatCard icon={<Clock size={20} className="text-purple-400" />} label="Requests" value={totals.requests.toLocaleString()} />
        <StatCard
          icon={<DollarSign size={20} className="text-amber-400" />}
          label="Avg Cost/Req"
          value={totals.requests > 0 ? `$${(totals.cost / totals.requests).toFixed(6)}` : '$0'}
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-5">
          <h3 className="text-lg font-medium text-gray-100 mb-4">Token Usage Over Time</h3>
          <div className="h-72">
            {loading ? (
              <div className="text-gray-400 flex items-center justify-center h-full">Loading...</div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={summary}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                  <XAxis dataKey="bucket" stroke="#9ca3af" fontSize={11} />
                  <YAxis stroke="#9ca3af" fontSize={11} />
                  <RechartsTooltip contentStyle={{ backgroundColor: '#111827', borderColor: '#374151', color: '#f3f4f6' }} />
                  <Legend />
                  <Bar dataKey="prompt_tokens" fill="#3b82f6" name="Prompt" stackId="a" />
                  <Bar dataKey="completion_tokens" fill="#10b981" name="Completion" stackId="a" />
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>

        <div className="bg-gray-900 border border-gray-800 rounded-xl p-5">
          <h3 className="text-lg font-medium text-gray-100 mb-4">Cost Over Time</h3>
          <div className="h-72">
            {loading ? (
              <div className="text-gray-400 flex items-center justify-center h-full">Loading...</div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={summary}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                  <XAxis dataKey="bucket" stroke="#9ca3af" fontSize={11} />
                  <YAxis stroke="#9ca3af" fontSize={11} tickFormatter={(v) => `$${v.toFixed(2)}`} />
                  <RechartsTooltip contentStyle={{ backgroundColor: '#111827', borderColor: '#374151', color: '#f3f4f6' }} />
                  <Legend />
                  <Line type="monotone" dataKey="total_cost" stroke="#f59e0b" name="Cost (USD)" strokeWidth={2} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

function StatCard({ icon, label, value }: { icon: React.ReactNode; label: string; value: string }) {
  return (
    <div className="bg-gray-900 border border-gray-800 rounded-xl p-4">
      <div className="flex items-center space-x-2 mb-1">{icon}<span className="text-gray-400 text-sm">{label}</span></div>
      <div className="text-xl font-bold text-gray-100">{value}</div>
    </div>
  );
}
