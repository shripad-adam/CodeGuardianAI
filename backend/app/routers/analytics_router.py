"""Analytics and developer dashboard statistics endpoints."""
from collections import defaultdict
from fastapi import APIRouter, Depends, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.dependencies import get_current_user, get_db
from app.schemas.analytics_schemas import (
    DashboardMetricsResponse,
    LanguageStat,
    ScoreRangeStat,
)
from app.schemas.github_schemas import RepoAnalysisListItem
from app.schemas.review_schemas import ReviewListItemResponse

router = APIRouter(prefix="/analytics", tags=["Analytics"])


def _assign_score_bucket(score: int, score_dist: dict) -> None:
    if score >= 90:
        score_dist["90-100"] += 1
    elif score >= 75:
        score_dist["75-89"] += 1
    elif score >= 50:
        score_dist["50-74"] += 1
    else:
        score_dist["<50"] += 1


@router.get(
    "/dashboard",
    response_model=DashboardMetricsResponse,
    status_code=status.HTTP_200_OK,
    summary="Get aggregated developer dashboard metrics",
    description="Computes combined KPIs, score averages, language/stack breakdown, score distribution, and recent code snippet & GitHub repository audits."
)
async def get_dashboard_metrics(
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db)
):
    user_id = str(current_user["_id"])

    # Query both snippet reviews and GitHub repository analyses for this user
    reviews = await db.code_reviews.find({"user_id": user_id}).sort("created_at", -1).to_list(length=1000)
    repo_analyses = await db.repo_analyses.find({"user_id": user_id}).sort("created_at", -1).to_list(length=1000)

    total_code_reviews = len(reviews)
    total_repo_analyses = len(repo_analyses)
    total_audits = total_code_reviews + total_repo_analyses

    if total_audits == 0:
        return DashboardMetricsResponse(
            total_reviews=0,
            average_score=0.0,
            total_issues=0,
            critical_issues=0,
            language_breakdown=[],
            score_distribution=[
                ScoreRangeStat(range="90-100", count=0),
                ScoreRangeStat(range="75-89", count=0),
                ScoreRangeStat(range="50-74", count=0),
                ScoreRangeStat(range="<50", count=0),
            ],
            recent_reviews=[],
            total_code_reviews=0,
            total_repo_analyses=0,
            repo_average_score=0.0,
            repo_total_issues=0,
            repo_critical_issues=0,
            total_files_scanned=0,
            recent_repo_analyses=[],
        )

    total_score = 0
    total_issues = 0
    critical_issues = 0

    repo_total_score = 0
    repo_total_issues = 0
    repo_critical_issues = 0
    total_files_scanned = 0

    lang_data = defaultdict(lambda: {"count": 0, "total_score": 0})
    score_dist = {"90-100": 0, "75-89": 0, "50-74": 0, "<50": 0}

    for r in reviews:
        score = r.get("scores", {}).get("overall", 100)
        total_score += score
        total_issues += r.get("summary", {}).get("total_issues", 0)
        critical_issues += r.get("summary", {}).get("critical_count", 0)

        lang = (r.get("language") or "generic").lower()
        lang_data[lang]["count"] += 1
        lang_data[lang]["total_score"] += score

        _assign_score_bucket(score, score_dist)

    for a in repo_analyses:
        score = a.get("scores", {}).get("overall", 100)
        issues = a.get("summary", {}).get("total_issues", 0)
        crit = a.get("summary", {}).get("critical_count", 0)

        total_score += score
        total_issues += issues
        critical_issues += crit

        repo_total_score += score
        repo_total_issues += issues
        repo_critical_issues += crit
        total_files_scanned += a.get("files_scanned", 0)

        stack = (a.get("project_type") or "generic").lower()
        lang_data[stack]["count"] += 1
        lang_data[stack]["total_score"] += score

        _assign_score_bucket(score, score_dist)

    avg_score = round(total_score / total_audits, 1)
    repo_avg_score = round(repo_total_score / total_repo_analyses, 1) if total_repo_analyses > 0 else 0.0

    language_breakdown = [
        LanguageStat(
            language=l.title(),
            count=d["count"],
            avg_score=round(d["total_score"] / d["count"], 1)
        )
        for l, d in sorted(lang_data.items(), key=lambda item: item[1]["count"], reverse=True)
    ]

    score_distribution = [
        ScoreRangeStat(range=r, count=c)
        for r, c in score_dist.items()
    ]

    recent_reviews = [
        ReviewListItemResponse(
            id=str(r["_id"]),
            title=r.get("title", "Untitled Review"),
            language=r.get("language", "generic"),
            line_count=r.get("line_count", 0),
            status=r.get("status", "completed"),
            overall_score=r.get("scores", {}).get("overall", 100),
            total_issues=r.get("summary", {}).get("total_issues", 0),
            critical_count=r.get("summary", {}).get("critical_count", 0),
            created_at=r["created_at"],
        )
        for r in reviews[:5]
    ]

    recent_repo_analyses = [
        RepoAnalysisListItem(
            id=str(a["_id"]),
            repo_full_name=a.get("repo_full_name", "Repository"),
            branch=a.get("branch", "main"),
            commit_sha=a.get("commit_sha", ""),
            project_type=a.get("project_type", "generic"),
            detected_frameworks=a.get("detected_frameworks", []),
            files_scanned=a.get("files_scanned", 0),
            overall_score=a.get("scores", {}).get("overall", 100),
            total_issues=a.get("summary", {}).get("total_issues", 0),
            critical_count=a.get("summary", {}).get("critical_count", 0),
            created_at=a["created_at"],
        )
        for a in repo_analyses[:5]
    ]

    return DashboardMetricsResponse(
        total_reviews=total_audits,
        average_score=avg_score,
        total_issues=total_issues,
        critical_issues=critical_issues,
        language_breakdown=language_breakdown,
        score_distribution=score_distribution,
        recent_reviews=recent_reviews,
        total_code_reviews=total_code_reviews,
        total_repo_analyses=total_repo_analyses,
        repo_average_score=repo_avg_score,
        repo_total_issues=repo_total_issues,
        repo_critical_issues=repo_critical_issues,
        total_files_scanned=total_files_scanned,
        recent_repo_analyses=recent_repo_analyses,
    )
