import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  FileCode,
  Award,
  AlertTriangle,
  ShieldAlert,
  ArrowRight,
  Code2,
  Sparkles,
  RefreshCw,
} from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
} from 'recharts';

import { useAuth } from '../context/AuthContext';
import { analyticsApi } from '../api/analyticsApi';
import { StatCard } from '../components/common/StatCard';
import { Badge } from '../components/common/Badge';

export const DashboardPage = () => {
  const { user } = useAuth();
  const navigate = useNavigate();

  const [metrics, setMetrics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchMetrics = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await analyticsApi.getDashboardMetrics();
      setMetrics(data);
    } catch (err) {
      console.error('Failed to load dashboard metrics:', err);
      setError('Could not load dashboard metrics.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchMetrics();
  }, []);

  const COLORS = ['#00d2ff', '#7928ca', '#10b981', '#f59e0b', '#f43f5e'];

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="flex flex-col items-center gap-3">
          <div className="w-10 h-10 border-4 border-cyan-500/20 border-t-cyan-400 rounded-full animate-spin"></div>
          <span className="text-sm font-medium text-slate-400">Loading Developer Dashboard...</span>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      {/* Header Banner */}
      <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-4 pb-6 border-b border-[#202538]">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight flex items-center gap-2">
            Welcome back, <span className="gradient-text">{user?.full_name || user?.username}</span>
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Automated code intelligence overview and code quality health
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={fetchMetrics}
            className="p-2.5 rounded-lg bg-[#141724] border border-[#23283b] text-slate-400 hover:text-white hover:bg-[#1e2336] transition-colors"
            title="Refresh statistics"
          >
            <RefreshCw className="w-4 h-4" />
          </button>
          <Link
            to="/reviews/new"
            className="flex items-center gap-2 py-2.5 px-4 rounded-lg bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-white font-medium text-sm shadow-lg shadow-cyan-500/20 transition-all duration-200"
          >
            <Sparkles className="w-4 h-4" />
            <span>Submit New Code</span>
          </Link>
        </div>
      </div>

      {/* KPI Stat Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          title="Total Reviews"
          value={metrics?.total_reviews ?? 0}
          icon={FileCode}
          color="cyan"
          subtitle="All analyzed repositories & snippets"
        />
        <StatCard
          title="Avg Quality Score"
          value={metrics?.total_reviews > 0 ? `${metrics.average_score}/100` : '--'}
          icon={Award}
          color="emerald"
          subtitle="Weighted across 5 quality pillars"
        />
        <StatCard
          title="Total Issues Detected"
          value={metrics?.total_issues ?? 0}
          icon={AlertTriangle}
          color="amber"
          subtitle="Static linters + AI findings"
        />
        <StatCard
          title="Critical Vulnerabilities"
          value={metrics?.critical_issues ?? 0}
          icon={ShieldAlert}
          color="rose"
          subtitle="High-impact security & logic flaws"
        />
      </div>

      {/* Charts Section */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Score Distribution Chart */}
        <div className="lg:col-span-2 bg-[#141724] border border-[#23283b] rounded-xl p-6">
          <div className="flex items-center justify-between mb-6">
            <div>
              <h3 className="font-semibold text-white text-base">Quality Score Distribution</h3>
              <p className="text-xs text-slate-400">Reviews grouped by explainable quality tier</p>
            </div>
            <span className="text-xs font-mono text-cyan-400 px-2 py-1 rounded bg-cyan-500/10 border border-cyan-500/20">
              0 - 100 Scale
            </span>
          </div>

          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={metrics?.score_distribution || []}>
                <XAxis dataKey="range" stroke="#64748b" fontSize={12} tickLine={false} />
                <YAxis stroke="#64748b" fontSize={12} tickLine={false} allowDecimals={false} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#161926',
                    borderColor: '#23283b',
                    borderRadius: '8px',
                    color: '#f1f5f9',
                    fontFamily: 'JetBrains Mono',
                  }}
                />
                <Bar dataKey="count" fill="#00d2ff" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Language Breakdown Donut */}
        <div className="bg-[#141724] border border-[#23283b] rounded-xl p-6 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between mb-4">
              <div>
                <h3 className="font-semibold text-white text-base">Languages Analyzed</h3>
                <p className="text-xs text-slate-400">Distribution across tech stacks</p>
              </div>
            </div>

            {metrics?.language_breakdown?.length > 0 ? (
              <div className="h-48 w-full flex items-center justify-center">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={metrics.language_breakdown}
                      dataKey="count"
                      nameKey="language"
                      cx="50%"
                      cy="50%"
                      innerRadius={50}
                      outerRadius={75}
                      paddingAngle={4}
                    >
                      {metrics.language_breakdown.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip
                      contentStyle={{
                        backgroundColor: '#161926',
                        borderColor: '#23283b',
                        borderRadius: '8px',
                        color: '#f1f5f9',
                      }}
                    />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <div className="h-48 flex items-center justify-center text-xs text-slate-500">
                No language data yet
              </div>
            )}
          </div>

          <div className="space-y-2 mt-4 pt-4 border-t border-[#202538]">
            {metrics?.language_breakdown?.map((lang, idx) => (
              <div key={lang.language} className="flex items-center justify-between text-xs">
                <div className="flex items-center gap-2">
                  <span
                    className="w-2.5 h-2.5 rounded-full"
                    style={{ backgroundColor: COLORS[idx % COLORS.length] }}
                  ></span>
                  <span className="text-slate-300 font-medium">{lang.language}</span>
                </div>
                <div className="flex items-center gap-3">
                  <span className="text-slate-400">{lang.count} revs</span>
                  <span className="font-mono text-cyan-400 font-semibold">{lang.avg_score} avg</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Recent Reviews Table */}
      <div className="bg-[#141724] border border-[#23283b] rounded-xl overflow-hidden">
        <div className="p-6 border-b border-[#202538] flex items-center justify-between">
          <div>
            <h3 className="font-semibold text-white text-base">Recent Code Audits</h3>
            <p className="text-xs text-slate-400">Latest reviews processed by CodeGuardian AI</p>
          </div>
          <Link
            to="/history"
            className="flex items-center gap-1.5 text-xs text-cyan-400 hover:text-cyan-300 font-medium transition-colors"
          >
            <span>View All Reviews</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>

        {metrics?.recent_reviews?.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm text-slate-300">
              <thead className="bg-[#0f111a] text-xs font-mono uppercase text-slate-400 border-b border-[#202538]">
                <tr>
                  <th className="px-6 py-3.5">Review Title</th>
                  <th className="px-6 py-3.5">Language</th>
                  <th className="px-6 py-3.5">Lines</th>
                  <th className="px-6 py-3.5">Score</th>
                  <th className="px-6 py-3.5">Issues</th>
                  <th className="px-6 py-3.5">Date</th>
                  <th className="px-6 py-3.5 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#202538]">
                {metrics.recent_reviews.map((r) => {
                  const score = r.overall_score;
                  const scoreBadgeVariant = score >= 80 ? 'success' : score >= 50 ? 'major' : 'critical';

                  return (
                    <tr key={r.id} className="hover:bg-[#1a1f30] transition-colors">
                      <td className="px-6 py-4 font-medium text-white flex items-center gap-2">
                        <Code2 className="w-4 h-4 text-cyan-400" />
                        <span className="truncate max-w-xs">{r.title}</span>
                      </td>
                      <td className="px-6 py-4">
                        <span className="font-mono text-xs text-slate-300 uppercase px-2 py-0.5 rounded bg-[#1f2538] border border-[#2a324b]">
                          {r.language}
                        </span>
                      </td>
                      <td className="px-6 py-4 font-mono text-xs text-slate-400">{r.line_count}</td>
                      <td className="px-6 py-4">
                        <Badge variant={scoreBadgeVariant}>
                          {score}/100
                        </Badge>
                      </td>
                      <td className="px-6 py-4">
                        <span className="font-mono text-xs text-slate-300">
                          {r.total_issues}{' '}
                          {r.critical_count > 0 && (
                            <span className="text-rose-400 font-bold">({r.critical_count} crit)</span>
                          )}
                        </span>
                      </td>
                      <td className="px-6 py-4 text-xs text-slate-400">
                        {new Date(r.created_at).toLocaleDateString()}
                      </td>
                      <td className="px-6 py-4 text-right">
                        <button
                          onClick={() => navigate(`/reviews/${r.id}`)}
                          className="px-3 py-1 text-xs font-medium rounded-md bg-cyan-500/10 text-cyan-400 hover:bg-cyan-500/20 border border-cyan-500/20 transition-colors"
                        >
                          View Audit
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="p-12 text-center">
            <div className="w-12 h-12 rounded-2xl bg-[#1e2336] border border-[#2a324b] flex items-center justify-center mx-auto mb-3 text-slate-500">
              <Code2 className="w-6 h-6" />
            </div>
            <h4 className="text-base font-medium text-white mb-1">No Code Reviews Yet</h4>
            <p className="text-sm text-slate-400 max-w-sm mx-auto mb-4">
              Submit your first source code file or snippet to trigger automated AI and static analysis.
            </p>
            <Link
              to="/reviews/new"
              className="inline-flex items-center gap-2 py-2 px-4 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-medium text-sm transition-colors"
            >
              <Sparkles className="w-4 h-4" />
              <span>Review Code Now</span>
            </Link>
          </div>
        )}
      </div>
    </div>
  );
};
