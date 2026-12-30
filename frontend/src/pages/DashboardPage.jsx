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
  Github,
  GitBranch,
  GitCommit,
  FolderGit2,
  AlertCircle,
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
import { getFriendlyErrorMessage } from '../utils/errorMessages';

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
      setError(getFriendlyErrorMessage(err, 'Unable to load dashboard analytics right now. Please refresh in a moment.'));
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
    <div className="space-y-6 sm:space-y-8 w-full min-w-0">
      {/* Header Banner */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 sm:gap-4 pb-5 sm:pb-6 border-b border-[#202538]">
        <div>
          <h1 className="text-xl sm:text-2xl font-bold text-white tracking-tight flex items-center gap-2 flex-wrap">
            <span className="gradient-text">Welcome</span> <span className="gradient-text">{user?.full_name || user?.username}</span>
          </h1>
          <p className="text-xs sm:text-sm text-slate-400 mt-1">
            Automated code intelligence overview and code quality health
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5 sm:gap-3 w-full sm:w-auto">
          <button
            onClick={fetchMetrics}
            className="p-2 sm:p-2.5 rounded-lg bg-[#141724] border border-[#23283b] text-slate-400 hover:text-white hover:bg-[#1e2336] transition-colors min-h-[40px] min-w-[40px] flex items-center justify-center"
            title="Refresh statistics"
            aria-label="Refresh statistics"
          >
            <RefreshCw className="w-4 h-4" />
          </button>
          <Link
            to="/github"
            className="flex-1 sm:flex-initial flex items-center justify-center gap-2 py-2 sm:py-2.5 px-3.5 rounded-lg bg-[#141724] hover:bg-[#1e2336] border border-[#2a3149] text-slate-200 font-medium text-xs sm:text-sm transition-colors min-h-[40px]"
          >
            <Github className="w-4 h-4 text-cyan-400 flex-shrink-0" />
            <span className="truncate">GitHub Scan</span>
          </Link>
          <Link
            to="/reviews/new"
            className="flex-1 sm:flex-initial flex items-center justify-center gap-2 py-2 sm:py-2.5 px-3.5 sm:px-4 rounded-lg bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-white font-medium text-xs sm:text-sm shadow-lg shadow-cyan-500/20 transition-all duration-200 min-h-[40px]"
          >
            <Sparkles className="w-4 h-4 flex-shrink-0" />
            <span className="truncate">Submit New Code</span>
          </Link>
        </div>
      </div>

      {/* Error Banner */}
      {error && (
        <div className="p-3.5 sm:p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 flex items-center gap-3 text-rose-300 text-xs sm:text-sm">
          <AlertCircle className="w-4 h-4 text-rose-400 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* KPI Stat Cards (1 col mobile, 2 cols tablet, 4 cols desktop) */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3.5 sm:gap-4">
        <StatCard
          title="Total Audits"
          value={metrics?.total_reviews ?? 0}
          icon={FileCode}
          color="cyan"
          subtitle={`${metrics?.total_code_reviews ?? 0} snippets · ${metrics?.total_repo_analyses ?? 0} GitHub repos`}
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
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5 sm:gap-6">
        {/* Score Distribution Chart */}
        <div className="lg:col-span-2 bg-[#141724] border border-[#23283b] rounded-xl p-4 sm:p-6 min-w-0">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-4 sm:mb-6">
            <div>
              <h3 className="font-semibold text-white text-sm sm:text-base">Quality Score Distribution</h3>
              <p className="text-xs text-slate-400">Snippet reviews & GitHub repo scans grouped by quality tier</p>
            </div>
            <span className="text-[11px] sm:text-xs font-mono text-cyan-400 px-2 py-0.5 sm:py-1 rounded bg-cyan-500/10 border border-cyan-500/20 self-start sm:self-auto">
              0 - 100 Scale
            </span>
          </div>

          <div className="h-56 sm:h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={metrics?.score_distribution || []} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                <XAxis dataKey="range" stroke="#64748b" fontSize={11} tickLine={false} />
                <YAxis stroke="#64748b" fontSize={11} tickLine={false} allowDecimals={false} />
                <Tooltip
                  cursor={false}
                  contentStyle={{
                    backgroundColor: '#161926',
                    borderColor: '#23283b',
                    borderRadius: '8px',
                    color: '#f1f5f9',
                    fontFamily: 'JetBrains Mono',
                    fontSize: '12px',
                  }}
                  itemStyle={{ color: '#00d2ff' }}
                  labelStyle={{ color: '#94a3b8' }}
                />
                <Bar
                  dataKey="count"
                  name="Audits"
                  fill="#00d2ff"
                  radius={[6, 6, 0, 0]}
                  activeBar={{ fill: '#38bdf8' }}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Language Breakdown Donut */}
        <div className="bg-[#141724] border border-[#23283b] rounded-xl p-4 sm:p-6 flex flex-col justify-between min-w-0">
          <div>
            <div className="flex items-center justify-between mb-3 sm:mb-4">
              <div>
                <h3 className="font-semibold text-white text-sm sm:text-base">Languages & Stacks Analyzed</h3>
                <p className="text-xs text-slate-400">Distribution across snippets & repositories</p>
              </div>
            </div>

            {metrics?.language_breakdown?.length > 0 ? (
              <div className="h-44 sm:h-48 w-full flex items-center justify-center">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={metrics.language_breakdown}
                      dataKey="count"
                      nameKey="language"
                      cx="50%"
                      cy="50%"
                      innerRadius={45}
                      outerRadius={70}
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
                        fontFamily: 'JetBrains Mono',
                        fontSize: '12px',
                      }}
                      itemStyle={{ color: '#f1f5f9' }}
                    />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <div className="h-44 sm:h-48 flex items-center justify-center text-xs text-slate-500">
                No language or stack data yet
              </div>
            )}
          </div>

          <div className="space-y-2 mt-3 sm:mt-4 pt-3 sm:pt-4 border-t border-[#202538]">
            {metrics?.language_breakdown?.map((lang, idx) => (
              <div key={lang.language} className="flex items-center justify-between text-xs">
                <div className="flex items-center gap-2 truncate">
                  <span
                    className="w-2.5 h-2.5 rounded-full flex-shrink-0"
                    style={{ backgroundColor: COLORS[idx % COLORS.length] }}
                  ></span>
                  <span className="text-slate-300 font-medium capitalize truncate">{lang.language}</span>
                </div>
                <div className="flex items-center gap-2.5 sm:gap-3 flex-shrink-0 font-mono">
                  <span className="text-slate-400">{lang.count} audits</span>
                  <span className="text-cyan-400 font-semibold">{lang.avg_score} avg</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* GitHub Repository Analyzer Section */}
      <div className="bg-[#141724] border border-[#23283b] rounded-xl overflow-hidden shadow-xl">
        <div className="p-4 sm:p-6 border-b border-[#202538] flex flex-col lg:flex-row lg:items-center justify-between gap-3">
          <div>
            <h3 className="font-semibold text-white text-sm sm:text-base flex items-center gap-2">
              <Github className="w-4 h-4 text-cyan-400 flex-shrink-0" />
              <span>GitHub Repository Analyzer</span>
            </h3>
            <p className="text-xs text-slate-400 mt-0.5">
              Multi-file repository scans, stack detection, and commit-level quality audits
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2 sm:gap-3">
            <div className="flex flex-wrap items-center gap-1.5 sm:gap-2 text-[11px] font-mono">
              <span className="px-2 py-1 rounded bg-[#0f111a] border border-[#23283b] text-slate-300">
                {metrics?.total_repo_analyses ?? 0} Scans
              </span>
              <span className="px-2 py-1 rounded bg-[#0f111a] border border-[#23283b] text-cyan-400">
                {metrics?.total_files_scanned ?? 0} Files
              </span>
              <span className="px-2 py-1 rounded bg-[#0f111a] border border-[#23283b] text-emerald-400">
                {metrics?.total_repo_analyses > 0 ? `${metrics.repo_average_score}/100 Avg` : '-- Avg'}
              </span>
              {metrics?.repo_critical_issues > 0 && (
                <span className="px-2 py-1 rounded bg-rose-500/10 border border-rose-500/20 text-rose-400">
                  {metrics.repo_critical_issues} Crit
                </span>
              )}
            </div>

            <Link
              to="/github"
              className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-cyan-500/10 hover:bg-cyan-500/20 border border-cyan-500/20 text-xs text-cyan-400 font-medium transition-colors"
            >
              <FolderGit2 className="w-3.5 h-3.5" />
              <span>Analyze Repo</span>
            </Link>
            <Link
              to="/history?tab=github"
              className="flex items-center gap-1.5 text-xs text-cyan-400 hover:text-cyan-300 font-medium transition-colors flex-shrink-0"
            >
              <span>View All</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
        </div>

        {metrics?.recent_repo_analyses?.length > 0 ? (
          <>
            {/* Mobile View: Responsive Cards (< 640px) */}
            <div className="block sm:hidden divide-y divide-[#202538]">
              {metrics.recent_repo_analyses.map((repo) => {
                const score = repo.overall_score;
                const scoreBadgeVariant = score >= 80 ? 'success' : score >= 50 ? 'major' : 'critical';

                return (
                  <div key={repo.id} className="p-4 space-y-2.5 hover:bg-[#1a1f30] transition-colors">
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex items-center gap-2 min-w-0">
                        <Github className="w-4 h-4 text-cyan-400 flex-shrink-0" />
                        <h4 className="font-medium text-white text-sm truncate">{repo.repo_full_name}</h4>
                      </div>
                      <Badge variant={scoreBadgeVariant} size="xs">
                        {score}/100
                      </Badge>
                    </div>

                    <div className="flex flex-wrap items-center gap-2 text-xs text-slate-400 font-mono">
                      <span className="uppercase px-1.5 py-0.5 rounded bg-[#1f2538] border border-[#2a324b] text-[10px] text-cyan-300">
                        {repo.project_type}
                      </span>
                      <span className="inline-flex items-center gap-1">
                        <GitBranch className="w-3 h-3 text-slate-500" />
                        {repo.branch}
                      </span>
                      {repo.commit_sha && (
                        <span className="inline-flex items-center gap-1 text-slate-500">
                          <GitCommit className="w-3 h-3" />
                          {repo.commit_sha.slice(0, 7)}
                        </span>
                      )}
                      <span>{repo.files_scanned} files</span>
                      <span>
                        {repo.total_issues} issues
                        {repo.critical_count > 0 && (
                          <span className="text-rose-400 font-bold ml-1">({repo.critical_count} crit)</span>
                        )}
                      </span>
                    </div>

                    <div className="flex items-center justify-between pt-1">
                      <span className="text-[11px] text-slate-500">
                        {new Date(repo.created_at).toLocaleDateString()}
                      </span>
                      <button
                        onClick={() => navigate(`/github/analyses/${repo.id}`)}
                        className="px-3 py-1.5 text-xs font-medium rounded-md bg-cyan-500/10 text-cyan-400 hover:bg-cyan-500/20 border border-cyan-500/20 transition-colors"
                      >
                        View Report
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>

            {/* Tablet & Desktop View: Table (>= 640px) */}
            <div className="hidden sm:block overflow-x-auto">
              <table className="w-full text-left text-sm text-slate-300">
                <thead className="bg-[#0f111a] text-xs font-mono uppercase text-slate-400 border-b border-[#202538]">
                  <tr>
                    <th className="px-6 py-3.5">Repository</th>
                    <th className="px-6 py-3.5">Project Stack</th>
                    <th className="px-6 py-3.5">Branch / Commit</th>
                    <th className="px-6 py-3.5">Files</th>
                    <th className="px-6 py-3.5">Score</th>
                    <th className="px-6 py-3.5">Issues</th>
                    <th className="px-6 py-3.5">Date</th>
                    <th className="px-6 py-3.5 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#202538]">
                  {metrics.recent_repo_analyses.map((repo) => {
                    const score = repo.overall_score;
                    const scoreBadgeVariant = score >= 80 ? 'success' : score >= 50 ? 'major' : 'critical';

                    return (
                      <tr key={repo.id} className="hover:bg-[#1a1f30] transition-colors">
                        <td className="px-6 py-4 font-medium text-white">
                          <div className="flex items-center gap-2">
                            <Github className="w-4 h-4 text-cyan-400 flex-shrink-0" />
                            <span className="truncate max-w-xs">{repo.repo_full_name}</span>
                          </div>
                        </td>
                        <td className="px-6 py-4">
                          <span className="font-mono text-xs text-cyan-300 uppercase px-2 py-0.5 rounded bg-[#1f2538] border border-[#2a324b]">
                            {repo.project_type}
                          </span>
                        </td>
                        <td className="px-6 py-4 font-mono text-xs text-slate-400">
                          <div className="flex items-center gap-2">
                            <span className="inline-flex items-center gap-1 text-slate-300">
                              <GitBranch className="w-3.5 h-3.5 text-slate-500" />
                              {repo.branch}
                            </span>
                            {repo.commit_sha && (
                              <span className="text-slate-500">@{repo.commit_sha.slice(0, 7)}</span>
                            )}
                          </div>
                        </td>
                        <td className="px-6 py-4 font-mono text-xs text-slate-400">{repo.files_scanned}</td>
                        <td className="px-6 py-4">
                          <Badge variant={scoreBadgeVariant}>
                            {score}/100
                          </Badge>
                        </td>
                        <td className="px-6 py-4">
                          <span className="font-mono text-xs text-slate-300">
                            {repo.total_issues}{' '}
                            {repo.critical_count > 0 && (
                              <span className="text-rose-400 font-bold">({repo.critical_count} crit)</span>
                            )}
                          </span>
                        </td>
                        <td className="px-6 py-4 text-xs text-slate-400">
                          {new Date(repo.created_at).toLocaleDateString()}
                        </td>
                        <td className="px-6 py-4 text-right">
                          <button
                            onClick={() => navigate(`/github/analyses/${repo.id}`)}
                            className="px-3 py-1 text-xs font-medium rounded-md bg-cyan-500/10 text-cyan-400 hover:bg-cyan-500/20 border border-cyan-500/20 transition-colors"
                          >
                            View Report
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </>
        ) : (
          <div className="p-6 sm:p-8 text-center">
            <div className="w-11 h-11 rounded-2xl bg-[#1e2336] border border-[#2a324b] flex items-center justify-center mx-auto mb-3 text-slate-500">
              <Github className="w-5 h-5" />
            </div>
            <h4 className="text-sm sm:text-base font-medium text-white mb-1">No GitHub Repositories Scanned Yet</h4>
            <p className="text-xs sm:text-sm text-slate-400 max-w-md mx-auto mb-4">
              Connect your GitHub account to inspect branches, detect project types, and run multi-file security & quality audits.
            </p>
            <Link
              to="/github"
              className="inline-flex items-center gap-2 py-2 px-4 rounded-lg bg-[#1e2336] hover:bg-[#262d45] border border-[#2e3754] text-cyan-400 font-medium text-xs sm:text-sm transition-colors"
            >
              <Github className="w-4 h-4" />
              <span>Open GitHub Analyzer</span>
            </Link>
          </div>
        )}
      </div>

      {/* Recent Reviews Section */}
      <div className="bg-[#141724] border border-[#23283b] rounded-xl overflow-hidden shadow-xl">
        <div className="p-4 sm:p-6 border-b border-[#202538] flex items-center justify-between gap-3">
          <div>
            <h3 className="font-semibold text-white text-sm sm:text-base">Recent Code Audits</h3>
            <p className="text-xs text-slate-400">Latest reviews processed by CodeGuardian AI</p>
          </div>
          <Link
            to="/history"
            className="flex items-center gap-1.5 text-xs text-cyan-400 hover:text-cyan-300 font-medium transition-colors flex-shrink-0"
          >
            <span>View All</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>

        {metrics?.recent_reviews?.length > 0 ? (
          <>
            {/* Mobile View: Responsive Cards (< 640px) */}
            <div className="block sm:hidden divide-y divide-[#202538]">
              {metrics.recent_reviews.map((r) => {
                const score = r.overall_score;
                const scoreBadgeVariant = score >= 80 ? 'success' : score >= 50 ? 'major' : 'critical';

                return (
                  <div key={r.id} className="p-4 space-y-2.5 hover:bg-[#1a1f30] transition-colors">
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex items-center gap-2 min-w-0">
                        <Code2 className="w-4 h-4 text-cyan-400 flex-shrink-0" />
                        <h4 className="font-medium text-white text-sm truncate">{r.title}</h4>
                      </div>
                      <Badge variant={scoreBadgeVariant} size="xs">
                        {score}/100
                      </Badge>
                    </div>

                    <div className="flex items-center justify-between text-xs text-slate-400 font-mono">
                      <span className="uppercase px-1.5 py-0.5 rounded bg-[#1f2538] border border-[#2a324b] text-[10px] text-slate-300">
                        {r.language}
                      </span>
                      <span>{r.line_count} lines</span>
                      <span>
                        {r.total_issues} issues
                        {r.critical_count > 0 && <span className="text-rose-400 font-bold ml-1">({r.critical_count} crit)</span>}
                      </span>
                    </div>

                    <div className="flex items-center justify-between pt-1">
                      <span className="text-[11px] text-slate-500">
                        {new Date(r.created_at).toLocaleDateString()}
                      </span>
                      <button
                        onClick={() => navigate(`/reviews/${r.id}`)}
                        className="px-3 py-1.5 text-xs font-medium rounded-md bg-cyan-500/10 text-cyan-400 hover:bg-cyan-500/20 border border-cyan-500/20 transition-colors"
                      >
                        View Audit
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>

            {/* Tablet & Desktop View: Table (>= 640px) */}
            <div className="hidden sm:block overflow-x-auto">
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
                          <Code2 className="w-4 h-4 text-cyan-400 flex-shrink-0" />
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
          </>
        ) : (
          <div className="p-8 sm:p-12 text-center">
            <div className="w-12 h-12 rounded-2xl bg-[#1e2336] border border-[#2a324b] flex items-center justify-center mx-auto mb-3 text-slate-500">
              <Code2 className="w-6 h-6" />
            </div>
            <h4 className="text-base font-medium text-white mb-1">No Code Reviews Yet</h4>
            <p className="text-xs sm:text-sm text-slate-400 max-w-sm mx-auto mb-4">
              Submit your first source code file or snippet to trigger automated AI and static analysis.
            </p>
            <Link
              to="/reviews/new"
              className="inline-flex items-center gap-2 py-2 px-4 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-medium text-xs sm:text-sm transition-colors"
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
