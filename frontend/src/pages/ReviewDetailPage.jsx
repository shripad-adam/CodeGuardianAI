import React, { useEffect, useState } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import {
  Download,
  Trash2,
  ArrowLeft,
  FileCode,
  ShieldCheck,
  CheckCircle2,
  TrendingUp,
  Cpu,
  Bot,
  Filter,
} from 'lucide-react';

import { reviewApi } from '../api/reviewApi';
import { ScoreGauge } from '../components/common/ScoreGauge';
import { Badge } from '../components/common/Badge';
import { FindingCard } from '../components/review/FindingCard';
import { DiffCodeViewer } from '../components/editor/DiffCodeViewer';
import { MonacoCodeEditor } from '../components/editor/MonacoCodeEditor';

export const ReviewDetailPage = () => {
  const { id } = useParams();
  const navigate = useNavigate();

  const [review, setReview] = useState(null);
  const [loading, setLoading] = useState(true);
  const [downloadingPdf, setDownloadingPdf] = useState(false);
  const [activeTab, setActiveTab] = useState('findings'); // findings, diff, code
  const [severityFilter, setSeverityFilter] = useState('all');
  const [categoryFilter, setCategoryFilter] = useState('all');

  const fetchReview = async () => {
    setLoading(true);
    try {
      const data = await reviewApi.getReviewDetail(id);
      setReview(data);
    } catch (err) {
      console.error('Failed to load review:', err);
      navigate('/dashboard');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchReview();
  }, [id]);

  const handleDownloadPdf = async () => {
    setDownloadingPdf(true);
    try {
      await reviewApi.downloadPdf(id);
    } catch (err) {
      console.error('PDF download error:', err);
    } finally {
      setDownloadingPdf(false);
    }
  };

  const handleDelete = async () => {
    if (!window.confirm('Are you sure you want to delete this review audit?')) return;
    try {
      await reviewApi.deleteReview(id);
      navigate('/dashboard');
    } catch (err) {
      console.error('Delete error:', err);
    }
  };

  if (loading || !review) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="flex flex-col items-center gap-3">
          <div className="w-10 h-10 border-4 border-cyan-500/20 border-t-cyan-400 rounded-full animate-spin"></div>
          <span className="text-sm font-medium text-slate-400">Loading Code Audit Report...</span>
        </div>
      </div>
    );
  }

  // Filter findings
  const filteredFindings = (review.findings || []).filter((f) => {
    const matchesSev = severityFilter === 'all' || f.severity.toLowerCase() === severityFilter.toLowerCase();
    const matchesCat = categoryFilter === 'all' || f.category.toLowerCase() === categoryFilter.toLowerCase();
    return matchesSev && matchesCat;
  });

  const scores = review.scores || {};
  const summary = review.summary || {};

  return (
    <div className="space-y-8 pb-12">
      {/* Top Navigation & Action Buttons */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 pb-4 border-b border-[#202538]">
        <div className="flex items-center gap-3">
          <Link
            to="/dashboard"
            className="p-2 rounded-lg bg-[#141724] border border-[#23283b] text-slate-400 hover:text-white transition-colors"
          >
            <ArrowLeft className="w-4 h-4" />
          </Link>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-xl font-bold text-white tracking-tight">{review.title}</h1>
              <span className="font-mono text-xs text-slate-300 uppercase px-2 py-0.5 rounded bg-[#1f2538] border border-[#2a324b]">
                {review.language}
              </span>
            </div>
            <p className="text-xs text-slate-400 mt-1">
              Audit ID: <span className="font-mono text-slate-500">{review.id}</span> &bull; {review.line_count} lines &bull; {new Date(review.created_at).toLocaleString()}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={handleDownloadPdf}
            disabled={downloadingPdf}
            className="flex items-center gap-2 py-2 px-3.5 rounded-lg bg-[#141724] hover:bg-[#1e2336] border border-cyan-500/30 text-cyan-400 text-xs font-medium shadow-md shadow-cyan-500/10 transition-colors disabled:opacity-50"
          >
            <Download className="w-4 h-4" />
            <span>{downloadingPdf ? 'Generating PDF...' : 'Download PDF Report'}</span>
          </button>

          <button
            onClick={handleDelete}
            className="p-2 rounded-lg bg-[#141724] hover:bg-rose-500/10 border border-[#23283b] hover:border-rose-500/30 text-slate-400 hover:text-rose-400 transition-colors"
            title="Delete this audit"
          >
            <Trash2 className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Scorecard Overview Banner */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 bg-[#141724] border border-[#23283b] rounded-2xl p-6">
        {/* Radial Gauge */}
        <div className="lg:col-span-3 flex flex-col items-center justify-center p-4 border-b lg:border-b-0 lg:border-r border-[#202538]">
          <ScoreGauge score={scores.overall} size={140} strokeWidth={12} />
          <span className="text-xs font-semibold text-slate-400 mt-3 uppercase tracking-wider">
            Overall Quality Score
          </span>
        </div>

        {/* 5 Quality Pillars Progress Breakdown */}
        <div className="lg:col-span-5 flex flex-col justify-center space-y-3 px-2">
          <h3 className="text-xs font-mono uppercase text-slate-400 tracking-wider">
            Category-Wise Quality Breakdown
          </h3>

          {[
            { label: 'Correctness', value: scores.correctness, weight: '25%' },
            { label: 'Security', value: scores.security, weight: '25%' },
            { label: 'Performance', value: scores.performance, weight: '20%' },
            { label: 'Maintainability', value: scores.maintainability, weight: '15%' },
            { label: 'Readability', value: scores.readability, weight: '15%' },
          ].map((pillar) => (
            <div key={pillar.label} className="space-y-1">
              <div className="flex justify-between text-xs">
                <span className="text-slate-300 font-medium">
                  {pillar.label} <span className="text-slate-500 text-[11px]">({pillar.weight})</span>
                </span>
                <span className="font-mono text-cyan-400 font-semibold">{pillar.value}/100</span>
              </div>
              <div className="h-1.5 w-full bg-[#0f111a] rounded-full overflow-hidden">
                <div
                  className={`h-full rounded-full transition-all duration-500 ${
                    pillar.value >= 80 ? 'bg-emerald-400' : pillar.value >= 50 ? 'bg-amber-400' : 'bg-rose-500'
                  }`}
                  style={{ width: `${pillar.value}%` }}
                ></div>
              </div>
            </div>
          ))}
        </div>

        {/* Summary Indicators & Explanation */}
        <div className="lg:col-span-4 flex flex-col justify-between border-t lg:border-t-0 lg:border-l border-[#202538] pl-0 lg:pl-6 pt-4 lg:pt-0">
          <div className="space-y-3">
            <h3 className="text-xs font-mono uppercase text-slate-400 tracking-wider">Audit Summary</h3>
            <div className="grid grid-cols-2 gap-2 text-xs">
              <div className="p-2.5 rounded-lg bg-[#0f111a] border border-[#1e2336]">
                <span className="text-slate-400 block text-[11px]">Critical Defects</span>
                <span className="text-lg font-bold font-mono text-rose-400">{summary.critical_count}</span>
              </div>
              <div className="p-2.5 rounded-lg bg-[#0f111a] border border-[#1e2336]">
                <span className="text-slate-400 block text-[11px]">Warnings & Minor</span>
                <span className="text-lg font-bold font-mono text-amber-400">{summary.warning_count}</span>
              </div>
              <div className="p-2.5 rounded-lg bg-[#0f111a] border border-[#1e2336] flex items-center gap-2">
                <Cpu className="w-4 h-4 text-blue-400" />
                <div>
                  <span className="text-slate-400 block text-[10px]">Static Linters</span>
                  <span className="font-mono font-bold text-white">{summary.static_analysis_count}</span>
                </div>
              </div>
              <div className="p-2.5 rounded-lg bg-[#0f111a] border border-[#1e2336] flex items-center gap-2">
                <Bot className="w-4 h-4 text-purple-400" />
                <div>
                  <span className="text-slate-400 block text-[10px]">Gemini AI</span>
                  <span className="font-mono font-bold text-white">{summary.ai_analysis_count}</span>
                </div>
              </div>
            </div>
          </div>

          <p className="text-[11px] text-slate-400 mt-4 leading-relaxed border-t border-[#1e2336] pt-3">
            {review.score_explanation}
          </p>
        </div>
      </div>

      {/* Tabs Navigation */}
      <div className="flex items-center gap-2 border-b border-[#202538]">
        <button
          onClick={() => setActiveTab('findings')}
          className={`py-3 px-5 text-sm font-medium border-b-2 transition-colors flex items-center gap-2 ${
            activeTab === 'findings'
              ? 'border-cyan-400 text-cyan-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <span>Review Findings</span>
          <span className="text-xs font-mono px-2 py-0.5 rounded-full bg-[#1e2336] text-slate-300">
            {review.findings?.length || 0}
          </span>
        </button>

        <button
          onClick={() => setActiveTab('diff')}
          className={`py-3 px-5 text-sm font-medium border-b-2 transition-colors flex items-center gap-2 ${
            activeTab === 'diff'
              ? 'border-cyan-400 text-cyan-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <TrendingUp className="w-4 h-4" />
          <span>Code Optimization Diff</span>
        </button>

        <button
          onClick={() => setActiveTab('code')}
          className={`py-3 px-5 text-sm font-medium border-b-2 transition-colors flex items-center gap-2 ${
            activeTab === 'code'
              ? 'border-cyan-400 text-cyan-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <FileCode className="w-4 h-4" />
          <span>Original Source</span>
        </button>
      </div>

      {/* Tab 1: Findings */}
      {activeTab === 'findings' && (
        <div className="space-y-4">
          {/* Filters Bar */}
          <div className="flex flex-wrap items-center justify-between gap-3 bg-[#141724] border border-[#23283b] rounded-xl p-3">
            <div className="flex items-center gap-2 text-xs text-slate-400 font-medium">
              <Filter className="w-3.5 h-3.5 text-cyan-400" />
              <span>Filter by Severity:</span>
              <div className="flex items-center gap-1 ml-1">
                {['all', 'critical', 'major', 'minor', 'info'].map((lvl) => (
                  <button
                    key={lvl}
                    onClick={() => setSeverityFilter(lvl)}
                    className={`px-2.5 py-1 rounded-md text-xs font-mono capitalize transition-colors ${
                      severityFilter === lvl
                        ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/30'
                        : 'text-slate-400 hover:text-white hover:bg-[#1e2336]'
                    }`}
                  >
                    {lvl}
                  </button>
                ))}
              </div>
            </div>

            <span className="text-xs text-slate-500 font-mono">
              Showing {filteredFindings.length} of {review.findings?.length || 0} items
            </span>
          </div>

          {/* Finding Cards List */}
          {filteredFindings.length > 0 ? (
            <div className="space-y-3">
              {filteredFindings.map((finding) => (
                <FindingCard key={finding.id} finding={finding} />
              ))}
            </div>
          ) : (
            <div className="p-12 text-center bg-[#141724] border border-[#23283b] rounded-xl">
              <ShieldCheck className="w-10 h-10 text-emerald-400 mx-auto mb-2" />
              <h4 className="text-base font-semibold text-white">No Issues Matching Filters</h4>
              <p className="text-xs text-slate-400 mt-1">Try resetting the severity or category filter.</p>
            </div>
          )}
        </div>
      )}

      {/* Tab 2: Optimization Diff */}
      {activeTab === 'diff' && (
        <div className="space-y-6">
          {review.optimized_code ? (
            <>
              {/* Complexity Metrics Pill */}
              <div className="bg-[#141724] border border-[#23283b] rounded-xl p-5 flex flex-wrap items-center justify-between gap-4">
                <div>
                  <h4 className="text-sm font-semibold text-white">Algorithmic Complexity Optimization</h4>
                  <p className="text-xs text-slate-400 mt-0.5">Big-O time and space scaling comparison</p>
                </div>

                <div className="flex items-center gap-4 text-xs font-mono">
                  <div className="px-3 py-1.5 rounded-lg bg-[#0f111a] border border-[#23283b]">
                    <span className="text-slate-400">Time Before: </span>
                    <span className="text-rose-400 font-bold">{review.optimized_code.time_complexity_before || 'O(N)'}</span>
                  </div>
                  <span className="text-cyan-400 font-bold">&rarr;</span>
                  <div className="px-3 py-1.5 rounded-lg bg-[#0f111a] border border-[#23283b]">
                    <span className="text-slate-400">Time After: </span>
                    <span className="text-emerald-400 font-bold">{review.optimized_code.time_complexity_after || 'O(N)'}</span>
                  </div>
                </div>
              </div>

              {/* Improvements List */}
              {review.optimized_code.improvements?.length > 0 && (
                <div className="bg-[#141724] border border-[#23283b] rounded-xl p-5 space-y-2.5">
                  <h4 className="text-xs font-mono uppercase text-slate-400 tracking-wider">
                    Key Refactorings Applied
                  </h4>
                  <ul className="space-y-1.5 text-xs text-slate-300">
                    {review.optimized_code.improvements.map((imp, idx) => (
                      <li key={idx} className="flex items-start gap-2">
                        <CheckCircle2 className="w-4 h-4 text-cyan-400 flex-shrink-0 mt-0.5" />
                        <span>{imp}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Monaco Side-by-Side Diff Editor */}
              <DiffCodeViewer
                originalCode={review.code_snippet}
                optimizedCode={review.optimized_code.optimized_code}
                language={review.language}
                height="600px"
              />
            </>
          ) : (
            <div className="p-12 text-center bg-[#141724] border border-[#23283b] rounded-xl">
              <p className="text-sm text-slate-400">No optimized version generated for this review.</p>
            </div>
          )}
        </div>
      )}

      {/* Tab 3: Original Code */}
      {activeTab === 'code' && (
        <div className="space-y-3">
          <div className="flex items-center justify-between text-xs text-slate-400 font-mono px-2">
            <span>Submitted Source Code ({review.language})</span>
            <span>{review.line_count} lines</span>
          </div>
          <MonacoCodeEditor
            code={review.code_snippet}
            language={review.language}
            readOnly={true}
            height="600px"
          />
        </div>
      )}
    </div>
  );
};
