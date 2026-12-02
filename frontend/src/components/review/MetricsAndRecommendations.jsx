import React, { useState } from 'react';
import {
  Activity,
  Copy,
  Lightbulb,
  ChevronDown,
  ChevronUp,
  CheckCircle2,
  Layers,
} from 'lucide-react';

export const MetricsAndRecommendations = ({
  metrics,
  scoreBreakdown = [],
  recommendations = [],
}) => {
  const [showBreakdown, setShowBreakdown] = useState(false);

  const priorityBadge = (priority = '') => {
    const p = priority.toLowerCase();
    if (p.includes('p0') || p.includes('critical')) {
      return 'bg-rose-500/15 text-rose-400 border-rose-500/30';
    }
    if (p.includes('p1') || p.includes('high')) {
      return 'bg-amber-500/15 text-amber-400 border-amber-500/30';
    }
    if (p.includes('p2') || p.includes('medium')) {
      return 'bg-cyan-500/15 text-cyan-400 border-cyan-500/30';
    }
    return 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30';
  };

  return (
    <div className="space-y-5 w-full min-w-0">
      {/* Cyclomatic Complexity & Duplicate Code Metrics Bar */}
      {metrics && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
          <div className="bg-[#141724] border border-[#23283b] rounded-xl p-4 flex items-center gap-3">
            <div className="p-2 rounded-lg bg-cyan-500/10 border border-cyan-500/20 text-cyan-400 flex-shrink-0">
              <Activity className="w-4 h-4" />
            </div>
            <div className="min-w-0">
              <span className="text-[11px] text-slate-400 block">Avg Complexity</span>
              <span className="text-lg font-bold font-mono text-white">
                {metrics.cyclomatic_complexity_avg ?? 1}
              </span>
            </div>
          </div>

          <div className="bg-[#141724] border border-[#23283b] rounded-xl p-4 flex items-center gap-3">
            <div className={`p-2 rounded-lg border flex-shrink-0 ${
              (metrics.max_cyclomatic_complexity || 1) > 10
                ? 'bg-amber-500/10 border-amber-500/20 text-amber-400'
                : 'bg-emerald-500/10 border-emerald-500/20 text-emerald-400'
            }`}>
              <Layers className="w-4 h-4" />
            </div>
            <div className="min-w-0">
              <span className="text-[11px] text-slate-400 block">Peak Cyclomatic CC</span>
              <span className="text-lg font-bold font-mono text-white">
                {metrics.max_cyclomatic_complexity ?? 1}
              </span>
            </div>
          </div>

          <div className="bg-[#141724] border border-[#23283b] rounded-xl p-4 flex items-center gap-3">
            <div className={`p-2 rounded-lg border flex-shrink-0 ${
              (metrics.duplication_percentage || 0) > 10
                ? 'bg-rose-500/10 border-rose-500/20 text-rose-400'
                : 'bg-blue-500/10 border-blue-500/20 text-blue-400'
            }`}>
              <Copy className="w-4 h-4" />
            </div>
            <div className="min-w-0">
              <span className="text-[11px] text-slate-400 block">Code Duplication</span>
              <span className="text-lg font-bold font-mono text-white">
                {metrics.duplication_percentage ?? 0}%
              </span>
            </div>
          </div>

          <div className="bg-[#141724] border border-[#23283b] rounded-xl p-4 flex items-center gap-3">
            <div className="p-2 rounded-lg bg-purple-500/10 border border-purple-500/20 text-purple-400 flex-shrink-0">
              <Copy className="w-4 h-4" />
            </div>
            <div className="min-w-0">
              <span className="text-[11px] text-slate-400 block">Duplicate Blocks</span>
              <span className="text-lg font-bold font-mono text-white">
                {metrics.duplicate_blocks_count ?? 0}
              </span>
            </div>
          </div>
        </div>
      )}

      {/* Explainable Score Deduction Trace */}
      {scoreBreakdown && scoreBreakdown.length > 0 && (
        <div className="bg-[#141724] border border-[#23283b] rounded-xl overflow-hidden">
          <button
            type="button"
            onClick={() => setShowBreakdown(!showBreakdown)}
            className="w-full px-4 sm:px-5 py-3 flex items-center justify-between text-left hover:bg-[#1a1f32] transition-colors"
          >
            <div className="flex items-center gap-2 text-xs font-mono uppercase tracking-wider text-slate-300">
              <span>Explainable Quality Score Breakdown</span>
            </div>
            {showBreakdown ? (
              <ChevronUp className="w-4 h-4 text-slate-400" />
            ) : (
              <ChevronDown className="w-4 h-4 text-slate-400" />
            )}
          </button>

          {showBreakdown && (
            <div className="p-4 sm:p-5 border-t border-[#202538] grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3.5 text-xs">
              {scoreBreakdown.map((item) => (
                <div
                  key={item.pillar}
                  className="p-3.5 rounded-lg bg-[#0f111a] border border-[#1e2336] space-y-2"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-white capitalize">
                      {item.pillar} ({Math.round((item.weight || 0) * 100)}%)
                    </span>
                    <span className="font-mono font-bold text-cyan-400">{item.score}/100</span>
                  </div>
                  {item.deductions && item.deductions.length > 0 ? (
                    <ul className="space-y-1 text-[11px] text-slate-400">
                      {item.deductions.slice(0, 4).map((d, idx) => (
                        <li key={idx} className="break-words leading-snug">
                          &bull; {d}
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="text-[11px] text-emerald-400/90">No deductions recorded.</p>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Prioritized Actionable Recommendations */}
      {recommendations && recommendations.length > 0 && (
        <div className="bg-[#141724] border border-[#23283b] rounded-xl p-4 sm:p-5 space-y-3.5">
          <div className="flex items-center gap-2">
            <Lightbulb className="w-4 h-4 text-amber-400 flex-shrink-0" />
            <h3 className="text-sm font-semibold text-white">
              Prioritized Actionable Recommendations
            </h3>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5">
            {recommendations.map((rec, idx) => (
              <div
                key={idx}
                className="p-3.5 rounded-xl bg-[#0f111a] border border-[#202538] space-y-2"
              >
                <div className="flex items-start justify-between gap-2 flex-wrap">
                  <span className={`px-2 py-0.5 rounded-full text-[10px] font-mono uppercase border ${priorityBadge(rec.priority)}`}>
                    {rec.priority}
                  </span>
                  <span className="text-[10px] font-mono uppercase text-slate-400 px-2 py-0.5 rounded bg-[#181c2c] border border-[#23283b]">
                    {rec.category}
                  </span>
                </div>

                <h4 className="text-xs sm:text-sm font-semibold text-white break-words">
                  {rec.title}
                </h4>
                <p className="text-xs text-slate-400 leading-relaxed break-words">
                  {rec.description}
                </p>
                <p className="text-[11px] text-cyan-400/90 font-medium break-words">
                  Impact: {rec.impact}
                </p>

                {rec.action_steps && rec.action_steps.length > 0 && (
                  <ul className="space-y-1 pt-1 border-t border-[#1e2336]">
                    {rec.action_steps.slice(0, 3).map((step, sIdx) => (
                      <li key={sIdx} className="flex items-start gap-1.5 text-[11px] text-slate-300">
                        <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 flex-shrink-0 mt-0.5" />
                        <span className="break-words">{step}</span>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
