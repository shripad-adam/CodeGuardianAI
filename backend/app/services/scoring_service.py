"""Explainable deductive code quality scoring engine."""
from typing import Dict, List, Tuple
from app.models.review import CodeReviewScores
from app.models.finding import ReviewFindingInDB

DISCLAIMER = (
    "Note: This quality score represents automated heuristic and static rule analysis. "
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
        findings: List[dict]
    ) -> Tuple[CodeReviewScores, str]:
        """
        Calculates category scores and overall weighted score.
        Returns CodeReviewScores and a natural language explanation string.
        """
        # Base score 100 for each pillar
        cat_scores = {
            "correctness": 100,
            "security": 100,
            "performance": 100,
            "maintainability": 100,
            "readability": 100,
        }

        deductions_log: List[str] = []

        for finding in findings:
            cat = finding.get("category", "maintainability").lower()
            sev = finding.get("severity", "minor").lower()
            title = finding.get("title", "Issue")
            source = finding.get("source", "static_analyzer")

            penalty = cls.SEVERITY_PENALTIES.get(sev, 4)
            # Confirmed static analysis penalties carry 1.0x weight; AI inferred carry 0.85x
            weight_factor = 1.0 if source == "static_analyzer" else 0.85
            effective_penalty = int(penalty * weight_factor)

            # Map finding category to quality pillar
            if cat in ["syntax", "bug"]:
                target_pillar = "correctness"
            elif cat == "security":
                target_pillar = "security"
            elif cat == "performance":
                target_pillar = "performance"
            elif cat in ["style", "formatting"]:
                target_pillar = "readability"
            else:
                target_pillar = "maintainability"

            cat_scores[target_pillar] = max(0, cat_scores[target_pillar] - effective_penalty)
            
            if effective_penalty >= 5:
                deductions_log.append(f"-{effective_penalty} in {target_pillar.title()} ({title})")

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

        # Generate transparent explanation
        if deductions_log:
            explanation_summary = (
                f"Overall Score: {overall_clamped}/100. Notable deductions: "
                + "; ".join(deductions_log[:4])
                + (f" and {len(deductions_log) - 4} other items." if len(deductions_log) > 4 else ".")
            )
        else:
            explanation_summary = (
                f"Overall Score: {overall_clamped}/100. Code passed static and AI checks with minimal deductions."
            )

        explanation = f"{explanation_summary} {DISCLAIMER}"
        return scores, explanation
