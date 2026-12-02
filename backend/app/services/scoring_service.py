"""Explainable deductive code quality scoring and recommendation engine."""
from typing import Dict, List, Optional, Tuple
from app.models.review import (
    ActionableRecommendation,
    CodeMetricsSummary,
    CodeReviewScores,
    ScorePillarBreakdown,
)

DISCLAIMER = (
    "Note: This quality score represents automated static, complexity, duplication, and AI heuristic analysis. "
    "It does not provide a guarantee that the code is completely bug-free or secure."
)


class ScoringService:
    """Computes an objective, explainable 0-100 quality score across 5 software pillars."""

    CATEGORY_WEIGHTS = {
        "correctness": 0.25,
        "security": 0.25,
        "performance": 0.20,
        "maintainability": 0.15,
        "readability": 0.15,
    }

    SEVERITY_PENALTIES = {
        "critical": 20,
        "major": 10,
        "minor": 4,
        "info": 1,
    }

    @classmethod
    def calculate_scores(
        cls,
        findings: List[dict],
        metrics: Optional[CodeMetricsSummary] = None,
    ) -> Tuple[CodeReviewScores, str]:
        """
        Backward-compatible signature returning (CodeReviewScores, explanation_str).
        Use calculate_detailed_scores() when breakdown and recommendations are needed.
        """
        scores, explanation, _, _ = cls.calculate_detailed_scores(findings, metrics=metrics)
        return scores, explanation

    @classmethod
    def calculate_detailed_scores(
        cls,
        findings: List[dict],
        metrics: Optional[CodeMetricsSummary] = None,
    ) -> Tuple[CodeReviewScores, str, List[ScorePillarBreakdown], List[ActionableRecommendation]]:
        """
        Calculates 5-pillar scores, overall weighted score, transparent pillar deduction breakdown,
        and prioritized actionable recommendations.
        """
        cat_scores: Dict[str, int] = {
            "correctness": 100,
            "security": 100,
            "performance": 100,
            "maintainability": 100,
            "readability": 100,
        }
        pillar_deductions: Dict[str, List[str]] = {p: [] for p in cat_scores}
        all_deductions_log: List[str] = []

        for finding in findings:
            cat = (finding.get("category") or "maintainability").lower()
            sev = (finding.get("severity") or "minor").lower()
            title = finding.get("title", "Issue")
            source = finding.get("source", "static_analyzer")

            penalty = cls.SEVERITY_PENALTIES.get(sev, 4)
            # Confirmed static analysis penalties carry 1.0x weight; AI inferred carry 0.85x
            weight_factor = 1.0 if source == "static_analyzer" else 0.85
            effective_penalty = max(1, int(penalty * weight_factor)) if penalty > 0 else 0

            # Map finding category to quality pillar
            if cat in ["syntax", "bug", "logical", "logic"]:
                target_pillar = "correctness"
            elif cat == "security":
                target_pillar = "security"
            elif cat == "performance":
                target_pillar = "performance"
            elif cat in ["style", "formatting", "readability"]:
                target_pillar = "readability"
            else:
                # maintainability, duplication, complexity
                target_pillar = "maintainability"

            cat_scores[target_pillar] = max(0, cat_scores[target_pillar] - effective_penalty)

            loc = f"{finding['file_name']}:{finding['line_start']}" if finding.get("file_name") and finding.get("line_start") else (
                f"line {finding['line_start']}" if finding.get("line_start") else ""
            )
            loc_suffix = f" [{loc}]" if loc else ""
            entry = f"-{effective_penalty} ({sev.upper()}): {title}{loc_suffix}"
            pillar_deductions[target_pillar].append(entry)

            if effective_penalty >= 4:
                all_deductions_log.append(f"-{effective_penalty} in {target_pillar.title()} ({title})")

        # Apply subtle structural penalty if metrics indicate high duplication or extreme complexity
        if metrics:
            if metrics.duplication_percentage >= 25.0 and not any(
                (f.get("category") or "").lower() == "duplication" for f in findings
            ):
                cat_scores["maintainability"] = max(0, cat_scores["maintainability"] - 8)
                pillar_deductions["maintainability"].append(
                    f"-8 (METRICS): High code duplication ({metrics.duplication_percentage}%)"
                )

        # Compute weighted overall score
        overall = sum(
            cat_scores[pillar] * weight
            for pillar, weight in cls.CATEGORY_WEIGHTS.items()
        )
        overall_clamped = max(0, min(100, int(round(overall))))

        scores = CodeReviewScores(
            overall=overall_clamped,
            correctness=cat_scores["correctness"],
            security=cat_scores["security"],
            performance=cat_scores["performance"],
            maintainability=cat_scores["maintainability"],
            readability=cat_scores["readability"],
        )

        breakdown = [
            ScorePillarBreakdown(
                pillar=pillar,
                weight=weight,
                score=cat_scores[pillar],
                deductions=pillar_deductions[pillar][:12],
            )
            for pillar, weight in cls.CATEGORY_WEIGHTS.items()
        ]

        if all_deductions_log:
            explanation_summary = (
                f"Overall Score: {overall_clamped}/100. Notable deductions: "
                + "; ".join(all_deductions_log[:4])
                + (f" and {len(all_deductions_log) - 4} other items." if len(all_deductions_log) > 4 else ".")
            )
        else:
            explanation_summary = (
                f"Overall Score: {overall_clamped}/100. Code passed static and AI checks with minimal deductions."
            )

        explanation = f"{explanation_summary} {DISCLAIMER}"
        recommendations = cls.build_prioritized_recommendations(findings, scores, metrics)
        return scores, explanation, breakdown, recommendations

    @classmethod
    def build_prioritized_recommendations(
        cls,
        findings: List[dict],
        scores: CodeReviewScores,
        metrics: Optional[CodeMetricsSummary] = None,
    ) -> List[ActionableRecommendation]:
        """Generate prioritized, actionable improvement steps grouped by impact & severity."""
        recommendations: List[ActionableRecommendation] = []
        seen_titles = set()

        def _add(priority: str, title: str, category: str, description: str, impact: str, steps: List[str]):
            key = title.lower()
            if key in seen_titles:
                return
            seen_titles.add(key)
            recommendations.append(
                ActionableRecommendation(
                    priority=priority,
                    title=title,
                    category=category,
                    description=description,
                    impact=impact,
                    action_steps=steps[:5],
                )
            )

        # Group findings by category & severity
        critical_sec = [f for f in findings if f.get("category") == "security" and f.get("severity") in ("critical", "major")]
        critical_bugs = [f for f in findings if f.get("category") in ("syntax", "bug") and f.get("severity") in ("critical", "major")]
        perf_issues = [f for f in findings if f.get("category") == "performance"]
        dup_issues = [f for f in findings if f.get("category") == "duplication"]
        complexity_issues = [f for f in findings if f.get("category") == "complexity"]
        style_issues = [f for f in findings if f.get("category") in ("style", "maintainability")]

        if critical_sec:
            steps = [f.get("suggested_fix") or f.get("title") for f in critical_sec[:4]]
            _add(
                "P0 - Critical",
                "Remediate High-Risk Security Vulnerabilities",
                "security",
                f"Detected {len(critical_sec)} critical/major security issue(s) exposing injection, XSS, or secret leakage risks.",
                f"Directly raises Security score (currently {scores.security}/100) and prevents exploitation.",
                steps,
            )

        if critical_bugs:
            steps = [f.get("suggested_fix") or f.get("title") for f in critical_bugs[:4]]
            _add(
                "P0 - Critical",
                "Fix Syntax & Runtime Logic Defects",
                "correctness",
                f"Found {len(critical_bugs)} critical/major correctness or compilation defect(s) that can crash or break builds.",
                f"Directly raises Correctness score (currently {scores.correctness}/100).",
                steps,
            )

        if perf_issues:
            steps = [f.get("suggested_fix") or f.get("title") for f in perf_issues[:4]]
            _add(
                "P1 - High",
                "Eliminate Algorithmic & I/O Performance Bottlenecks",
                "performance",
                f"Detected {len(perf_issues)} performance bottleneck(s) such as quadratic loops, blocking I/O, or unnecessary re-renders.",
                f"Improves runtime latency and Performance score (currently {scores.performance}/100).",
                steps,
            )

        if complexity_issues or (metrics and metrics.max_cyclomatic_complexity > 10):
            max_cc = metrics.max_cyclomatic_complexity if metrics else 12
            _add(
                "P1 - High",
                f"Reduce Cyclomatic Complexity (Peak CC={max_cc})",
                "maintainability",
                "Deeply nested branching increases defect density and makes unit testing harder.",
                "Lowers regression risk and raises Maintainability score.",
                [
                    "Extract nested conditional blocks into small, cohesive helper functions.",
                    "Apply early-return guard clauses to flatten control flow.",
                    "Replace long if/else-if chains with lookup tables or strategy objects.",
                ],
            )

        if dup_issues or (metrics and metrics.duplicate_blocks_count > 0):
            cnt = metrics.duplicate_blocks_count if metrics else len(dup_issues)
            _add(
                "P2 - Medium",
                f"Consolidate {cnt} Duplicate Code Block(s)",
                "duplication",
                "Repeated logic across functions or files increases maintenance overhead when business rules change.",
                "Improves DRY compliance and long-term Maintainability.",
                [
                    "Extract shared blocks into parameterized helper functions or utility modules.",
                    "Reuse shared React hooks/components or Express middleware where identical logic repeats.",
                ],
            )

        if style_issues and scores.readability < 95:
            steps = [f.get("suggested_fix") or f.get("title") for f in style_issues[:3]]
            _add(
                "P3 - Low",
                "Standardize Formatting, Naming & Readability Conventions",
                "readability",
                f"Identified {len(style_issues)} style or maintainability convention improvement(s).",
                f"Improves onboarding speed and Readability score (currently {scores.readability}/100).",
                steps,
            )

        if not recommendations:
            _add(
                "P3 - Low",
                "Maintain High Quality Standards with Automated CI Checks",
                "maintainability",
                "No major architectural or security defects were detected in this scan.",
                "Keeps all 5 quality pillars above 90/100.",
                [
                    "Add unit & integration tests covering boundary inputs and null/empty cases.",
                    "Enable pre-commit hooks for Ruff/ESLint/compiler checks.",
                ],
            )

        return recommendations
