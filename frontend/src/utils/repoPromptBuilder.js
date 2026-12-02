/**
 * Builds a structured, actionable AI refactoring & security-remediation prompt
 * tailored to a scanned GitHub repository's findings, scores, and metrics.
 */
export function buildRepoImprovementPrompt(analysis) {
  if (!analysis) return '';

  const scores = analysis.scores || {};
  const metrics = analysis.metrics || {};
  const summary = analysis.summary || {};
  const frameworks = (analysis.detected_frameworks || []).join(', ') || analysis.project_type;
  const findings = analysis.all_findings || [];
  const recommendations = analysis.recommendations || [];

  const prioritizedFindings = [...findings]
    .sort((a, b) => {
      const rank = { critical: 0, major: 1, minor: 2, info: 3 };
      return (rank[a.severity?.toLowerCase()] ?? 4) - (rank[b.severity?.toLowerCase()] ?? 4);
    })
    .slice(0, 18);

  const findingsLines = prioritizedFindings.length
    ? prioritizedFindings
        .map((f, idx) => {
          const loc = `${f.file_path || f.file_name || 'repo'}${f.line_start ? `:${f.line_start}` : ''}`;
          return `${idx + 1}. [${(f.severity || 'minor').toUpperCase()}] (${f.category || 'issue'}) ${loc} — ${f.title}\n   - Problem: ${f.description}\n   - Fix Guidance: ${f.suggested_fix}`;
        })
        .join('\n')
    : 'No critical or major static issues detected; focus on test coverage, strict validation, and maintainability.';

  const recLines = recommendations.length
    ? recommendations
        .slice(0, 6)
        .map((r) => `- [${r.priority}] ${r.title}: ${r.description}`)
        .join('\n')
    : '- Enforce consistent linting, input validation, and modular separation of concerns.';

  return `Act as a Principal Software Architect and Security Engineer. Refactor and harden the repository "${analysis.repo_full_name}" (branch: ${analysis.branch}, commit: ${(analysis.commit_sha || '').slice(0, 7)}).

### Repository Context
- Project Type: ${(analysis.project_type || 'generic').toUpperCase()}
- Detected Stack / Frameworks: ${frameworks}
- Scanned Scope: ${analysis.files_scanned} file(s), ${analysis.total_lines} lines
- Current Quality Scores (0-100): Overall ${scores.overall ?? 100} | Correctness ${scores.correctness ?? 100} | Security ${scores.security ?? 100} | Performance ${scores.performance ?? 100} | Maintainability ${scores.maintainability ?? 100} | Readability ${scores.readability ?? 100}
- Complexity & Duplication: Avg CC ${metrics.cyclomatic_complexity_avg ?? 1} | Peak CC ${metrics.max_cyclomatic_complexity ?? 1} | Code Duplication ${metrics.duplication_percentage ?? 0}% (${metrics.duplicate_blocks_count ?? 0} block(s))
- Issue Summary: ${summary.total_issues ?? 0} total (${summary.critical_count ?? 0} critical, ${summary.warning_count ?? 0} warnings/minor)

### Priority Architectural Recommendations
${recLines}

### Concrete Issues to Fix First (with File & Line Locations)
${findingsLines}

### Refactoring Instructions
1. Fix all CRITICAL and MAJOR security, syntax, and runtime defects first without breaking existing public APIs or routes.
2. Refactor high cyclomatic complexity functions into smaller single-purpose helpers and eliminate duplicate code blocks into shared utilities.
3. Preserve project conventions (${frameworks}) and provide clean, production-ready diffs per modified file along with verification tests.`;
}
