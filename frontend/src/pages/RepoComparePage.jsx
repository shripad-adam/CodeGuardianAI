import React, { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { ArrowLeft, GitCompare, TrendingUp, TrendingDown, Minus, AlertCircle } from 'lucide-react';
import { githubApi } from '../api/githubApi';
import { Badge } from '../components/common/Badge';
import { FindingCard } from '../components/review/FindingCard';
import { getFriendlyErrorMessage } from '../utils/errorMessages';

export const RepoComparePage = () => {
  const [searchParams] = useSearchParams();
  const initialRepo = searchParams.get('repo') || '';

  const [analyses, setAnalyses] = useState([]);
  const [selectedRepo, setSelectedRepo] = useState(initialRepo);
  const [baseId, setBaseId] = useState('');
  const [targetId, setTargetId] = useState('');
  const [comparison, setComparison] = useState(null);
  const [loading, setLoading] = useState(true);
  const [comparing, setComparing] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    const load = async () => {
      setLoading(true);
      try {
        const res = await githubApi.listAnalyses({ page: 1, page_size: 50 });
        const items = res.items || [];
        setAnalyses(items);

        const repoToUse = initialRepo || (items[0]?.repo_full_name || '');
        setSelectedRepo(repoToUse);
        const matching = items.filter((i) => i.repo_full_name === repoToUse);
        if (matching.length >= 2) {
          setTargetId(matching[0].id);
          setBaseId(matching[1].id);
        }
      } catch (err) {
        setError(getFriendlyErrorMessage(err, 'Unable to load repository analysis history. Please refresh and try again.'));
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [initialRepo]);

  const repoNames = Array.from(new Set(analyses.map((a) => a.repo_full_name)));
  const repoAnalyses = analyses.filter((a) => a.repo_full_name === selectedRepo);

  const handleCompare = async () => {
    if (!baseId || !targetId || baseId === targetId) {
      setError('Select two different commit analyses for comparison.');
      return;
    }
    setError('');
    setComparing(true);
    try {
      const res = await githubApi.compareCommits(baseId, targetId);
      setComparison(res);
    } catch (err) {
      setError(getFriendlyErrorMessage(err, 'Unable to compare the selected commit snapshots. Please verify both analyses exist.'));
    } finally {
      setComparing(false);
    }
  };

  useEffect(() => {
    if (baseId && targetId && baseId !== targetId) {
      handleCompare();
    }
  }, [baseId, targetId]);

  const renderDelta = (val) => {
    if (val > 0) {
      return (
        <span className="inline-flex items-center gap-1 text-emerald-400 font-mono font-bold text-xs">
          <TrendingUp className="w-3.5 h-3.5" /> +{val}
        </span>
      );
    }
    if (val < 0) {
      return (
        <span className="inline-flex items-center gap-1 text-rose-400 font-mono font-bold text-xs">
          <TrendingDown className="w-3.5 h-3.5" /> {val}
        </span>
      );
    }
    return (
      <span className="inline-flex items-center gap-1 text-slate-400 font-mono text-xs">
        <Minus className="w-3.5 h-3.5" /> 0
      </span>
    );
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="w-10 h-10 border-4 border-cyan-500/20 border-t-cyan-400 rounded-full animate-spin"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6 pb-12 w-full min-w-0">
      <div className="flex items-center gap-3 pb-4 border-b border-[#202538]">
        <Link
          to="/github"
          className="p-2 rounded-lg bg-[#141724] border border-[#23283b] text-slate-400 hover:text-white"
        >
          <ArrowLeft className="w-4 h-4" />
        </Link>
        <div>
          <h1 className="text-xl sm:text-2xl font-bold text-white tracking-tight flex items-center gap-2">
            <GitCompare className="w-5 h-5 text-purple-400" />
            <span>Commit Quality Comparison</span>
          </h1>
          <p className="text-xs sm:text-sm text-slate-400 mt-0.5">
            Track quality score deltas, newly introduced issues, and resolved defects across commits
          </p>
        </div>
      </div>

      {error && (
        <div className="p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/30 flex items-center gap-2 text-rose-400 text-xs">
          <AlertCircle className="w-4 h-4 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Selection Bar */}
      <div className="bg-[#141724] border border-[#23283b] rounded-xl p-4 grid grid-cols-1 md:grid-cols-3 gap-3">
        <div>
          <label className="block text-[11px] font-mono uppercase text-slate-400 mb-1">Repository</label>
          <select
            value={selectedRepo}
            onChange={(e) => {
              const r = e.target.value;
              setSelectedRepo(r);
              const list = analyses.filter((a) => a.repo_full_name === r);
              setTargetId(list[0]?.id || '');
              setBaseId(list[1]?.id || '');
              setComparison(null);
            }}
            className="w-full bg-[#0f111a] border border-[#252b3f] text-white text-xs font-mono py-2 px-3 rounded-lg"
          >
            {repoNames.map((name) => (
              <option key={name} value={name}>
                {name}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-[11px] font-mono uppercase text-slate-400 mb-1">Base Commit (Before)</label>
          <select
            value={baseId}
            onChange={(e) => setBaseId(e.target.value)}
            className="w-full bg-[#0f111a] border border-[#252b3f] text-white text-xs font-mono py-2 px-3 rounded-lg"
          >
            <option value="">Select base scan...</option>
            {repoAnalyses.map((a) => (
              <option key={a.id} value={a.id}>
                {a.commit_sha.slice(0, 7)} ({a.branch}) — {a.overall_score}/100
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-[11px] font-mono uppercase text-slate-400 mb-1">Target Commit (After)</label>
          <select
            value={targetId}
            onChange={(e) => setTargetId(e.target.value)}
            className="w-full bg-[#0f111a] border border-[#252b3f] text-white text-xs font-mono py-2 px-3 rounded-lg"
          >
            <option value="">Select target scan...</option>
            {repoAnalyses.map((a) => (
              <option key={a.id} value={a.id}>
                {a.commit_sha.slice(0, 7)} ({a.branch}) — {a.overall_score}/100
              </option>
            ))}
          </select>
        </div>
      </div>

      {comparing && (
        <div className="p-8 text-center text-xs text-slate-400">Comparing commit snapshots...</div>
      )}

      {comparison && !comparing && (
        <div className="space-y-6">
          {/* Score Delta Cards */}
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
            {Object.entries(comparison.score_deltas).map(([pillar, delta]) => (
              <div key={pillar} className="bg-[#141724] border border-[#23283b] rounded-xl p-3.5 space-y-1">
                <span className="text-[11px] uppercase font-mono text-slate-400 block">{pillar}</span>
                <div className="flex items-center justify-between">
                  <span className="text-base font-bold font-mono text-white">
                    {pillar === 'overall' ? comparison.target_analysis.overall_score : ''}
                  </span>
                  {renderDelta(delta)}
                </div>
              </div>
            ))}
          </div>

          {/* Newly Introduced vs Resolved Issues */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <div className="space-y-3">
              <h3 className="text-sm font-semibold text-rose-400">
                Newly Introduced Issues ({comparison.newly_introduced_issues.length})
              </h3>
              {comparison.newly_introduced_issues.length > 0 ? (
                comparison.newly_introduced_issues.slice(0, 15).map((f, idx) => (
                  <FindingCard key={idx} finding={f} defaultOpen={false} />
                ))
              ) : (
                <div className="p-6 bg-[#141724] border border-[#23283b] rounded-xl text-xs text-emerald-400">
                  Zero newly introduced issues in target commit!
                </div>
              )}
            </div>

            <div className="space-y-3">
              <h3 className="text-sm font-semibold text-emerald-400">
                Resolved Issues ({comparison.resolved_issues.length})
              </h3>
              {comparison.resolved_issues.length > 0 ? (
                comparison.resolved_issues.slice(0, 15).map((f, idx) => (
                  <FindingCard key={idx} finding={f} defaultOpen={false} />
                ))
              ) : (
                <div className="p-6 bg-[#141724] border border-[#23283b] rounded-xl text-xs text-slate-400">
                  No previously flagged issues resolved between these commits.
                </div>
              )}
            </div>
          </div>

          {/* Changed Files Summary */}
          {comparison.changed_files_summary.length > 0 && (
            <div className="bg-[#141724] border border-[#23283b] rounded-xl overflow-hidden">
              <div className="p-4 border-b border-[#202538] text-xs font-mono uppercase text-slate-400">
                File Score Changes
              </div>
              <div className="divide-y divide-[#202538]">
                {comparison.changed_files_summary.map((item, idx) => (
                  <div key={idx} className="p-3.5 flex items-center justify-between gap-3 text-xs font-mono">
                    <span className="text-white truncate">{item.file_path}</span>
                    <div className="flex items-center gap-3 flex-shrink-0">
                      <Badge variant="neutral" size="xs">{item.status}</Badge>
                      {item.score_delta !== null && renderDelta(item.score_delta)}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
