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
from app.schemas.review_schemas import ReviewListItemResponse

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get(
    "/dashboard",
    response_model=DashboardMetricsResponse,
    status_code=status.HTTP_200_OK,
    summary="Get aggregated developer dashboard metrics",
    description="Computes KPIs, score averages, language breakdown, and score distribution for the current user."
)
async def get_dashboard_metrics(
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db)
):
    user_id = str(current_user["_id"])

    # Query all reviews for this user
    cursor = db.code_reviews.find({"user_id": user_id}).sort("created_at", -1)
    reviews = await cursor.to_list(length=1000)

    total_reviews = len(reviews)
    if total_reviews == 0:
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
        )

    total_score = 0
    total_issues = 0
    critical_issues = 0

    lang_data = defaultdict(lambda: {"count": 0, "total_score": 0})
    score_dist = {"90-100": 0, "75-89": 0, "50-74": 0, "<50": 0}

    for r in reviews:
        score = r.get("scores", {}).get("overall", 100)
        total_score += score
        total_issues += r.get("summary", {}).get("total_issues", 0)
        critical_issues += r.get("summary", {}).get("critical_count", 0)

        lang = r.get("language", "generic").lower()
        lang_data[lang]["count"] += 1
        lang_data[lang]["total_score"] += score

        if score >= 90:
            score_dist["90-100"] += 1
        elif score >= 75:
            score_dist["75-89"] += 1
        elif score >= 50:
            score_dist["50-74"] += 1
        else:
            score_dist["<50"] += 1

    avg_score = round(total_score / total_reviews, 1)

    language_breakdown = [
        LanguageStat(
            language=l.title(),
            count=d["count"],
            avg_score=round(d["total_score"] / d["count"], 1)
        )
        for l, d in lang_data.items()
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

    return DashboardMetricsResponse(
        total_reviews=total_reviews,
        average_score=avg_score,
        total_issues=total_issues,
        critical_issues=critical_issues,
        language_breakdown=language_breakdown,
        score_distribution=score_distribution,
        recent_reviews=recent_reviews,
    )
