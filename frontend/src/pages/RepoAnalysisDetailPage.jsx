import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import {
  ArrowLeft,
  Bot,
  Check,
  ChevronDown,
  ChevronUp,
  Copy,
  Cpu,
  Download,
  FileCode,
  Filter,
  FolderTree,
  GitBranch,
  GitCommit,
  GitCompare,
  ShieldCheck,
  Sparkles,
  Trash2,
  AlertCircle,
} from 'lucide-react';
import { githubApi } from '../api/githubApi';
import { getFriendlyErrorMessage } from '../utils/errorMessages';
import { buildRepoImprovementPrompt } from '../utils/repoPromptBuilder';
import { ScoreGauge } from '../components/common/ScoreGauge';
import { Badge } from '../components/common/Badge';
import { FindingCard } from '../components/review/FindingCard';
import { MetricsAndRecommendations } from '../components/review/MetricsAndRecommendations';

export const RepoAnalysisDetailPage = () => {
  const { id } = useParams();
  const navigate = useNavigate();

  const [analysis, setAnalysis] = useState(null);
  const [loading, setLoading] = useState(true);
  const [downloadingPdf, setDownloadingPdf] = useState(false);
  const [pdfError, setPdfError] = useState('');
  const [copiedPrompt, setCopiedPrompt] = useState(false);
  const [showPromptBody, setShowPromptBody] = useState(true);
  const [activeTab, setActiveTab] = useState('findings'); // findings | files | structure
  const [severityFilter, setSeverityFilter] = useState('all');
  const [fileFilter, setFileFilter] = useState('all');
  const [selectedFile, setSelectedFile] = useState(null);

  useEffect(() => {
    const load = async () => {
      setLoading(true);
      try {
        const data = await githubApi.getAnalysisDetail(id);
        setAnalysis(data);
        if (data.files && data.files.length > 0) {
          setSelectedFile(data.files[0]);
        }
      } catch (err) {
        console.error('Failed to load repo analysis:', err);
        navigate('/github');
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [id, navigate]);

  const handleDownloadPdf = async () => {
    if (!analysis) return;
    setDownloadingPdf(true);
    setPdfError('');
    try {
      await githubApi.downloadAnalysisPdf(id, analysis.repo_name || 'Repository');
    } catch (err) {
      setPdfError(getFriendlyErrorMessage(err, 'Unable to generate the PDF report at this time. Please try again.'));
    } finally {
      setDownloadingPdf(false);
    }
  };

  const handleDelete = async () => {
    if (!window.confirm('Are you sure you want to delete this repository analysis?')) return;
    try {
      await githubApi.deleteAnalysis(id);
      navigate('/github');
    } catch (err) {
      setPdfError(getFriendlyErrorMessage(err, 'Unable to delete this repository analysis.'));
    }
  };

  if (loading || !analysis) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="flex flex-col items-center gap-3">
          <div className="w-10 h-10 border-4 border-cyan-500/20 border-t-cyan-400 rounded-full animate-spin"></div>
          <span className="text-sm font-medium text-slate-400">Loading Repository Audit Report...</span>
        </div>
      </div>
    );
  }

  const scores = analysis.scores || {};
  const summary = analysis.summary || {};
  const allFindings = analysis.all_findings || [];
  const improvementPrompt = buildRepoImprovementPrompt(analysis);

  const handleCopyPrompt = async () => {
    try {
      await navigator.clipboard.writeText(improvementPrompt);
      setCopiedPrompt(true);
      setTimeout(() => setCopiedPrompt(false), 2000);
    } catch {
      // Fallback copy if clipboard permission blocked
      const el = document.createElement('textarea');
      el.value = improvementPrompt;
      document.body.appendChild(el);
      el.select();
      document.execCommand('copy');
      el.remove();
      setCopiedPrompt(true);
      setTimeout(() => setCopiedPrompt(false), 2000);
    }
  };

  const filteredFindings = allFindings.filter((f) => {
    const matchesSev = severityFilter === 'all' || f.severity.toLowerCase() === severityFilter;
    const matchesFile = fileFilter === 'all' || f.file_path === fileFilter;
    return matchesSev && matchesFile;
  });

  return (
    <div className="space-y-6 sm:space-y-8 pb-12 w-full min-w-0">
      {/* Header */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 pb-4 border-b border-[#202538]">
        <div className="flex items-start gap-3 min-w-0">
          <Link
            to="/github"
            className="p-2 rounded-lg bg-[#141724] border border-[#23283b] text-slate-400 hover:text-white transition-colors flex-shrink-0"
          >
            <ArrowLeft className="w-4 h-4" />
          </Link>
          <div className="min-w-0">
            <div className="flex items-center gap-2 flex-wrap">
              <h1 className="text-lg sm:text-xl font-bold text-white tracking-tight break-words">
                {analysis.repo_full_name}
              </h1>
              <span className="font-mono text-xs text-cyan-300 uppercase px-2 py-0.5 rounded bg-cyan-500/10 border border-cyan-500/20">
                {analysis.project_type}
              </span>
              {(analysis.detected_frameworks || []).map((fw) => (
                <span
                  key={fw}
                  className="font-mono text-[11px] text-purple-300 px-2 py-0.5 rounded bg-purple-500/10 border border-purple-500/20"
                >
                  {fw}
                </span>
              ))}
            </div>
            <div className="flex flex-wrap items-center gap-2.5 text-xs font-mono text-slate-400 mt-1">
              <span className="flex items-center gap-1">
                <GitBranch className="w-3.5 h-3.5 text-cyan-400" />
                {analysis.branch}
              </span>
              <span className="flex items-center gap-1">
                <GitCommit className="w-3.5 h-3.5 text-purple-400" />
                {analysis.commit_sha.slice(0, 7)}
              </span>
              <span>{analysis.files_scanned} files scanned</span>
              <span>{analysis.total_lines} lines</span>
            </div>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5 w-full sm:w-auto justify-end">
          <button
            type="button"
            onClick={handleDownloadPdf}
            disabled={downloadingPdf}
            className="flex-1 sm:flex-initial flex items-center justify-center gap-2 py-2 px-3.5 rounded-lg bg-[#141724] hover:bg-[#1e2336] border border-cyan-500/30 text-cyan-400 text-xs font-medium shadow-md shadow-cyan-500/10 transition-colors disabled:opacity-50 min-h-[38px]"
          >
            <Download className="w-4 h-4 flex-shrink-0" />
            <span className="truncate">{downloadingPdf ? 'Generating PDF...' : 'Download PDF Report'}</span>
          </button>
          <Link
            to={`/github/compare?repo=${encodeURIComponent(analysis.repo_full_name)}`}
            className="flex items-center justify-center gap-1.5 py-2 px-3.5 rounded-lg bg-[#141724] hover:bg-[#1e2336] border border-purple-500/30 text-purple-300 text-xs font-medium min-h-[38px]"
          >
            <GitCompare className="w-3.5 h-3.5" />
            <span>Compare Commits</span>
          </Link>
          <button
            type="button"
            onClick={handleDelete}
            className="p-2 rounded-lg bg-[#141724] hover:bg-rose-500/10 border border-[#23283b] hover:border-rose-500/30 text-slate-400 hover:text-rose-400 min-h-[38px] min-w-[38px] flex items-center justify-center"
            title="Delete repository analysis"
            aria-label="Delete repository analysis"
          >
            <Trash2 className="w-4 h-4" />
          </button>
        </div>
      </div>

      {pdfError && (
        <div className="p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/30 flex items-center gap-2 text-rose-400 text-xs">
          <AlertCircle className="w-4 h-4 flex-shrink-0" />
          <span>{pdfError}</span>
        </div>
      )}

      {/* AI Improvement Prompt Generator (Top of Review) */}
      <div className="bg-[#141724] border border-purple-500/30 rounded-2xl overflow-hidden shadow-xl">
        <div className="px-4 sm:px-5 py-3.5 border-b border-[#202538] flex flex-col sm:flex-row sm:items-center justify-between gap-3 bg-gradient-to-r from-purple-500/10 via-[#141724] to-cyan-500/10">
          <div className="flex items-center gap-2.5 min-w-0">
            <div className="w-8 h-8 rounded-lg bg-purple-500/15 border border-purple-500/30 flex items-center justify-center text-purple-300 flex-shrink-0">
              <Sparkles className="w-4 h-4" />
            </div>
            <div className="min-w-0">
              <h2 className="text-xs sm:text-sm font-bold text-white tracking-tight">
                AI Improvement Prompt for {analysis.repo_name}
              </h2>
              <p className="text-[11px] text-slate-400">
                Ready-to-paste remediation prompt generated from this repository&apos;s findings, metrics, and recommendations
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2 self-end sm:self-auto">
            <button
              type="button"
              onClick={handleCopyPrompt}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-cyan-500/15 hover:bg-cyan-500/25 border border-cyan-500/30 text-cyan-300 text-xs font-medium transition-colors min-h-[34px]"
            >
              {copiedPrompt ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
              <span>{copiedPrompt ? 'Copied Prompt' : 'Copy Prompt'}</span>
            </button>
            <button
              type="button"
              onClick={() => setShowPromptBody(!showPromptBody)}
              className="p-1.5 rounded-lg bg-[#0f111a] border border-[#252b3f] text-slate-400 hover:text-white transition-colors min-h-[34px] min-w-[34px] flex items-center justify-center"
              aria-label={showPromptBody ? 'Collapse improvement prompt' : 'Expand improvement prompt'}
            >
              {showPromptBody ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
            </button>
          </div>
        </div>

        {showPromptBody && (
          <div className="p-4 sm:p-5">
            <pre className="p-3.5 bg-[#0b0d14] border border-[#202538] rounded-xl text-slate-200 font-mono text-[11px] sm:text-xs whitespace-pre-wrap break-words max-h-64 overflow-y-auto leading-relaxed">
              {improvementPrompt}
            </pre>
          </div>
        )}
      </div>

      {/* Executive Summary Banner */}
      {analysis.executive_summary && (
        <div className="bg-[#141724] border border-cyan-500/20 rounded-xl p-4 sm:p-5 space-y-1.5">
          <span className="text-[11px] font-mono uppercase text-cyan-400 tracking-wider">
            Repository Executive Audit Summary
          </span>
          <p className="text-xs sm:text-sm text-slate-200 leading-relaxed">{analysis.executive_summary}</p>
        </div>
      )}

      {/* Repository 5-Pillar Scorecard */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 bg-[#141724] border border-[#23283b] rounded-2xl p-4 sm:p-6 shadow-xl">
        <div className="lg:col-span-3 flex flex-col items-center justify-center p-3 border-b lg:border-b-0 lg:border-r border-[#202538]">
          <ScoreGauge score={scores.overall} size={130} strokeWidth={11} />
          <span className="text-xs font-semibold text-slate-400 mt-3 uppercase tracking-wider text-center">
            Repository Quality Score
          </span>
        </div>

        <div className="lg:col-span-5 flex flex-col justify-center space-y-3 px-1 sm:px-2">
          <h3 className="text-xs font-mono uppercase text-slate-400 tracking-wider">
            5-Pillar Quality Breakdown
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
                  className={`h-full rounded-full ${
                    pillar.value >= 80 ? 'bg-emerald-400' : pillar.value >= 50 ? 'bg-amber-400' : 'bg-rose-500'
                  }`}
                  style={{ width: `${pillar.value}%` }}
                />
              </div>
            </div>
          ))}
        </div>

        <div className="lg:col-span-4 flex flex-col justify-between border-t lg:border-t-0 lg:border-l border-[#202538] pt-4 lg:pt-0 lg:pl-6">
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
              <Cpu className="w-4 h-4 text-blue-400 flex-shrink-0" />
              <div>
                <span className="text-slate-400 block text-[10px]">Static Findings</span>
                <span className="font-mono font-bold text-white">{summary.static_analysis_count}</span>
              </div>
            </div>
            <div className="p-2.5 rounded-lg bg-[#0f111a] border border-[#1e2336] flex items-center gap-2">
              <Bot className="w-4 h-4 text-purple-400 flex-shrink-0" />
              <div>
                <span className="text-slate-400 block text-[10px]">AI Findings</span>
                <span className="font-mono font-bold text-white">{summary.ai_analysis_count}</span>
              </div>
            </div>
          </div>
          <p className="text-[11px] text-slate-400 mt-3 leading-relaxed border-t border-[#1e2336] pt-3">
            {analysis.score_explanation}
          </p>
        </div>
      </div>

      {/* Complexity, Duplication, Breakdown & Recommendations */}
      <MetricsAndRecommendations
        metrics={analysis.metrics}
        scoreBreakdown={analysis.score_breakdown}
        recommendations={analysis.recommendations}
      />

      {/* Tabs */}
      <div className="flex items-center gap-2 border-b border-[#202538] overflow-x-auto no-scrollbar">
        <button
          onClick={() => setActiveTab('findings')}
          className={`py-3 px-4 text-xs sm:text-sm font-medium border-b-2 whitespace-nowrap ${
            activeTab === 'findings' ? 'border-cyan-400 text-cyan-400' : 'border-transparent text-slate-400 hover:text-white'
          }`}
        >
          Repository Findings ({allFindings.length})
        </button>
        <button
          onClick={() => setActiveTab('files')}
          className={`py-3 px-4 text-xs sm:text-sm font-medium border-b-2 whitespace-nowrap ${
            activeTab === 'files' ? 'border-cyan-400 text-cyan-400' : 'border-transparent text-slate-400 hover:text-white'
          }`}
        >
          File-Wise Analysis ({analysis.files?.length || 0})
        </button>
        <button
          onClick={() => setActiveTab('structure')}
          className={`py-3 px-4 text-xs sm:text-sm font-medium border-b-2 whitespace-nowrap ${
            activeTab === 'structure' ? 'border-cyan-400 text-cyan-400' : 'border-transparent text-slate-400 hover:text-white'
          }`}
        >
          Structure & Hotspots
        </button>
      </div>

      {/* Tab 1: All Findings */}
      {activeTab === 'findings' && (
        <div className="space-y-4">
          <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-3 bg-[#141724] border border-[#23283b] rounded-xl p-3">
            <div className="flex flex-wrap items-center gap-2 text-xs">
              <Filter className="w-3.5 h-3.5 text-cyan-400" />
              {['all', 'critical', 'major', 'minor', 'info'].map((lvl) => (
                <button
                  key={lvl}
                  onClick={() => setSeverityFilter(lvl)}
                  className={`px-2.5 py-1 rounded-md font-mono capitalize ${
                    severityFilter === lvl
                      ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/30'
                      : 'text-slate-400 hover:text-white hover:bg-[#1e2336]'
                  }`}
                >
                  {lvl}
                </button>
              ))}
            </div>

            <select
              value={fileFilter}
              onChange={(e) => setFileFilter(e.target.value)}
              className="w-full md:w-64 bg-[#0f111a] border border-[#252b3f] text-slate-300 text-xs font-mono py-1.5 px-3 rounded-lg"
            >
              <option value="all">All Scanned Files ({analysis.files?.length || 0})</option>
              {(analysis.files || []).map((f) => (
                <option key={f.file_path} value={f.file_path}>
                  {f.file_path} ({f.summary.total_issues})
                </option>
              ))}
            </select>
          </div>

          {filteredFindings.length > 0 ? (
            <div className="space-y-3">
              {filteredFindings.map((finding, idx) => (
                <FindingCard key={`${finding.file_path}-${idx}`} finding={finding} defaultOpen={idx < 3} />
              ))}
            </div>
          ) : (
            <div className="p-10 text-center bg-[#141724] border border-[#23283b] rounded-xl">
              <ShieldCheck className="w-10 h-10 text-emerald-400 mx-auto mb-2" />
              <p className="text-sm text-white font-semibold">No issues match the selected filters.</p>
            </div>
          )}
        </div>
      )}

      {/* Tab 2: File-Wise Breakdown */}
      {activeTab === 'files' && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
          <div className="lg:col-span-5 bg-[#141724] border border-[#23283b] rounded-xl overflow-hidden max-h-[560px] flex flex-col">
            <div className="p-3.5 border-b border-[#202538] text-xs font-mono uppercase text-slate-400">
              Scanned Source Files
            </div>
            <div className="overflow-y-auto divide-y divide-[#202538]">
              {(analysis.files || []).map((f) => (
                <button
                  key={f.file_path}
                  type="button"
                  onClick={() => setSelectedFile(f)}
                  className={`w-full text-left p-3.5 hover:bg-[#1a1f32] transition-colors flex items-center justify-between gap-2 ${
                    selectedFile?.file_path === f.file_path ? 'bg-cyan-500/10 border-l-2 border-l-cyan-400' : ''
                  }`}
                >
                  <div className="min-w-0">
                    <p className="text-xs font-mono text-white truncate">{f.file_path}</p>
                    <p className="text-[11px] text-slate-400 mt-0.5">
                      {f.line_count} lines &bull; {f.summary.total_issues} issues
                    </p>
                  </div>
                  <Badge
                    variant={f.scores.overall >= 80 ? 'success' : f.scores.overall >= 50 ? 'major' : 'critical'}
                    size="xs"
                  >
                    {f.scores.overall}/100
                  </Badge>
                </button>
              ))}
            </div>
          </div>

          <div className="lg:col-span-7 space-y-4">
            {selectedFile ? (
              <>
                <div className="bg-[#141724] border border-[#23283b] rounded-xl p-4 space-y-3">
                  <div className="flex items-center justify-between gap-2 flex-wrap">
                    <div>
                      <h4 className="font-mono text-sm font-bold text-white break-all">{selectedFile.file_path}</h4>
                      <span className="text-xs text-slate-400 font-mono">
                        Stack: {selectedFile.project_type} &bull; Peak CC: {selectedFile.metrics.max_cyclomatic_complexity}
                      </span>
                    </div>
                    <Badge
                      variant={selectedFile.scores.overall >= 80 ? 'success' : selectedFile.scores.overall >= 50 ? 'major' : 'critical'}
                    >
                      Score: {selectedFile.scores.overall}/100
                    </Badge>
                  </div>
                  {selectedFile.ai_summary && (
                    <p className="text-xs text-cyan-200/90 bg-cyan-500/5 border border-cyan-500/20 rounded-lg p-3">
                      {selectedFile.ai_summary}
                    </p>
                  )}
                </div>

                {selectedFile.findings.length > 0 ? (
                  <div className="space-y-3">
                    {selectedFile.findings.map((finding, idx) => (
                      <FindingCard key={idx} finding={finding} />
                    ))}
                  </div>
                ) : (
                  <div className="p-8 text-center bg-[#141724] border border-[#23283b] rounded-xl text-xs text-emerald-400">
                    Clean file! No static or AI defects detected.
                  </div>
                )}
              </>
            ) : null}
          </div>
        </div>
      )}

      {/* Tab 3: Structure & Hotspots */}
      {activeTab === 'structure' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          <div className="bg-[#141724] border border-[#23283b] rounded-xl p-4 sm:p-5 space-y-3">
            <h4 className="text-xs font-mono uppercase text-slate-400 flex items-center gap-1.5">
              <FolderTree className="w-4 h-4 text-cyan-400" />
              Repository File Structure
            </h4>
            <div className="max-h-80 overflow-y-auto space-y-1 font-mono text-xs text-slate-300 bg-[#0f111a] p-3 rounded-lg border border-[#202538]">
              {(analysis.structure_tree || []).map((node) => (
                <div key={node.path} className="flex items-center gap-2 py-0.5">
                  <FileCode className="w-3.5 h-3.5 text-slate-500 flex-shrink-0" />
                  <span className="truncate">{node.path}</span>
                </div>
              ))}
            </div>
          </div>

          <div className="bg-[#141724] border border-[#23283b] rounded-xl p-4 sm:p-5 space-y-3">
            <h4 className="text-xs font-mono uppercase text-slate-400">
              High Cyclomatic Complexity & Cross-File Duplication Hotspots
            </h4>
            {(analysis.metrics?.high_complexity_functions || []).length > 0 ? (
              <div className="space-y-2">
                {analysis.metrics.high_complexity_functions.map((fn, idx) => (
                  <div
                    key={idx}
                    className="p-2.5 rounded-lg bg-[#0f111a] border border-[#202538] flex items-center justify-between text-xs font-mono"
                  >
                    <span className="truncate text-slate-200">
                      {fn.file_path}:{fn.line} — {fn.name}()
                    </span>
                    <Badge variant={fn.complexity > 20 ? 'critical' : 'major'} size="xs">
                      CC={fn.complexity}
                    </Badge>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-xs text-emerald-400">All analyzed functions remain within healthy complexity thresholds.</p>
            )}

            {(analysis.metrics?.duplicate_blocks || []).length > 0 && (
              <div className="space-y-2 pt-2 border-t border-[#202538]">
                <span className="text-[11px] font-mono text-amber-400 block">Duplicate Code Pairs</span>
                {analysis.metrics.duplicate_blocks.slice(0, 6).map((blk, idx) => (
                  <div key={idx} className="p-2.5 rounded-lg bg-[#0f111a] border border-[#202538] text-[11px] font-mono text-slate-300">
                    {blk.file_a}:{blk.line_a} &harr; {blk.file_b}:{blk.line_b} ({blk.lines_count} lines)
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
