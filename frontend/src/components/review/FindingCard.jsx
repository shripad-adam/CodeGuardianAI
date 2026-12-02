import React, { useState } from 'react';
import {
  ChevronDown,
  ChevronUp,
  AlertOctagon,
  AlertTriangle,
  Info,
  CheckCircle2,
  Cpu,
  Bot,
  FileCode,
} from 'lucide-react';
import { Badge } from '../common/Badge';

export const FindingCard = ({ finding, defaultOpen = true }) => {
  const [isOpen, setIsOpen] = useState(defaultOpen);

  const sev = finding.severity?.toLowerCase() || 'minor';
  const category = finding.category || 'maintainability';
  const isStatic = finding.source === 'static_analyzer';

  const severityIcons = {
    critical: AlertOctagon,
    major: AlertTriangle,
    minor: AlertTriangle,
    info: Info,
  };
  const SevIcon = severityIcons[sev] || Info;

  const cardBorderColors = {
    critical: 'border-l-rose-500',
    major: 'border-l-amber-500',
    minor: 'border-l-yellow-500',
    info: 'border-l-cyan-500',
  };
  const borderClass = cardBorderColors[sev] || 'border-l-cyan-500';

  const fileDisplay = finding.file_path || finding.file_name;
  const faultySnippet = finding.code_snippet || finding.original_snippet;

  return (
    <div className={`bg-[#141724] border border-[#23283b] border-l-4 ${borderClass} rounded-xl overflow-hidden transition-all duration-200 w-full min-w-0`}>
      {/* Header Bar */}
      <div
        onClick={() => setIsOpen(!isOpen)}
        className="p-3.5 sm:p-4 flex items-start justify-between gap-3 sm:gap-4 cursor-pointer hover:bg-[#1a1f32] transition-colors select-none"
      >
        <div className="flex items-start gap-2.5 sm:gap-3 min-w-0 flex-1">
          <div className="mt-0.5 flex-shrink-0">
            <SevIcon className={`w-4 h-4 sm:w-5 sm:h-5 ${
              sev === 'critical' ? 'text-rose-400' :
              sev === 'major' ? 'text-amber-400' :
              sev === 'minor' ? 'text-yellow-400' : 'text-cyan-400'
            }`} />
          </div>

          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-1.5 sm:gap-2 mb-1.5">
              <Badge variant={sev} size="xs">
                {sev}
              </Badge>
              <Badge variant="neutral" size="xs">
                {category}
              </Badge>

              {/* Source attribution tag */}
              <span className={`inline-flex items-center gap-1 text-[10px] sm:text-[11px] font-mono px-2 py-0.5 rounded truncate max-w-full ${
                isStatic
                  ? 'bg-blue-500/10 text-blue-400 border border-blue-500/20'
                  : 'bg-purple-500/10 text-purple-400 border border-purple-500/20'
              }`}>
                {isStatic ? <Cpu className="w-3 h-3 flex-shrink-0" /> : <Bot className="w-3 h-3 flex-shrink-0" />}
                <span className="truncate">{isStatic ? `Static: ${finding.analyzer_name}` : `AI: ${finding.analyzer_name}`}</span>
              </span>

              {fileDisplay && (
                <span className="inline-flex items-center gap-1 text-[11px] font-mono text-cyan-300 bg-cyan-500/10 border border-cyan-500/20 px-2 py-0.5 rounded max-w-full truncate">
                  <FileCode className="w-3 h-3 flex-shrink-0" />
                  <span className="truncate">{fileDisplay}</span>
                </span>
              )}

              {finding.line_start && (
                <span className="text-[11px] sm:text-xs font-mono text-slate-400 whitespace-nowrap">
                  Line {finding.line_start}{finding.line_end && finding.line_end !== finding.line_start ? `-${finding.line_end}` : ''}
                </span>
              )}
            </div>

            <h4 className="text-xs sm:text-sm font-semibold text-white tracking-tight break-words">
              {finding.title}
            </h4>
          </div>
        </div>

        <button
          type="button"
          className="text-slate-500 hover:text-slate-300 transition-colors p-1 flex-shrink-0"
          aria-label={isOpen ? 'Collapse finding details' : 'Expand finding details'}
        >
          {isOpen ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
        </button>
      </div>

      {/* Expandable Body */}
      {isOpen && (
        <div className="px-4 sm:px-5 pb-4 sm:pb-5 pt-2 space-y-3.5 border-t border-[#1e2336] text-xs text-slate-300">
          {/* Faulty Code Snippet */}
          {faultySnippet && (
            <div>
              <span className="font-semibold text-rose-400/90 block mb-1.5 font-mono text-[11px]">
                Flagged Code Snippet:
              </span>
              <pre className="p-3 bg-[#0d0f17] border border-rose-500/20 rounded-lg text-rose-200 font-mono text-xs overflow-x-auto leading-relaxed">
                <code>{faultySnippet}</code>
              </pre>
            </div>
          )}

          {/* Description */}
          <div>
            <span className="font-semibold text-slate-400 block mb-1">Issue Explanation</span>
            <p className="leading-relaxed text-slate-300 break-words">{finding.description}</p>
          </div>

          {/* Why It Matters / Impact */}
          {finding.why_it_matters && (
            <div className="p-3 rounded-lg bg-[#0f111a] border border-[#1e2336]">
              <span className="font-semibold text-amber-400/90 block mb-1">Impact</span>
              <p className="leading-relaxed text-slate-300 break-words">{finding.why_it_matters}</p>
            </div>
          )}

          {/* Suggested Fix */}
          {finding.suggested_fix && (
            <div className="p-3 rounded-lg bg-emerald-500/5 border border-emerald-500/20">
              <span className="font-semibold text-emerald-400 flex items-center gap-1.5 mb-1">
                <CheckCircle2 className="w-3.5 h-3.5 flex-shrink-0" />
                <span>Recommended Solution</span>
              </span>
              <p className="leading-relaxed text-slate-300 break-words">{finding.suggested_fix}</p>
            </div>
          )}

          {/* Corrected Code Snippet */}
          {finding.corrected_snippet && (
            <div>
              <span className="font-semibold text-slate-400 block mb-1.5 font-mono text-[11px]">
                Suggested Code Patch:
              </span>
              <pre className="p-3 bg-[#0d0f17] border border-[#23283b] rounded-lg text-emerald-300 font-mono text-xs overflow-x-auto leading-relaxed">
                <code>{finding.corrected_snippet}</code>
              </pre>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
