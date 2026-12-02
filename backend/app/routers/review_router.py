"""Review management and submission endpoints."""
from typing import Optional
from fastapi import APIRouter, Depends, Query, Request, status
from fastapi.responses import StreamingResponse
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.dependencies import get_current_user, get_db
from app.core.rate_limiter import limiter
from app.schemas.review_schemas import (
    OptimizedCodeResponse,
    ReviewDetailResponse,
    ReviewListPaginationResponse,
    ReviewSubmissionRequest,
)
from app.services.review_service import ReviewService
from app.services.pdf_service import PdfService

router = APIRouter(prefix="/reviews", tags=["Code Reviews"])


@router.post(
    "",
    response_model=ReviewDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit code for automated AI & static review",
    description="Runs deterministic static analysis and Google Gemini semantic reasoning, computes quality scores, and persists findings."
)
@limiter.limit("30/minute")
async def submit_code_review(
    request: Request,
    payload: ReviewSubmissionRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db)
):
    user_id = str(current_user["_id"])
    return await ReviewService.process_and_create_review(db, user_id, payload)


@router.get(
    "",
    response_model=ReviewListPaginationResponse,
    status_code=status.HTTP_200_OK,
    summary="List past code reviews",
    description="Retrieves a paginated list of reviews submitted by the authenticated user."
)
async def list_reviews(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    language: Optional[str] = Query(default=None),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db)
):
    user_id = str(current_user["_id"])
    return await ReviewService.list_reviews(
        db, user_id, page=page, page_size=page_size, language=language
    )


@router.get(
    "/next-title",
    status_code=status.HTTP_200_OK,
    summary="Get next incremental default title",
    description="Returns the next available untitled title: Untitled, Untitled1, Untitled2..."
)
async def get_next_title(
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db)
):
    user_id = str(current_user["_id"])
    next_title = await ReviewService.get_next_untitled_title(db, user_id)
    return {"title": next_title}


@router.get(
    "/{review_id}",
    response_model=ReviewDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Get detailed code review findings",
    description="Fetches full review report including static compiler findings, AI reasoning, and optimized diff."
)
async def get_review_detail(
    review_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db)
):
    user_id = str(current_user["_id"])
    return await ReviewService.get_review_detail(db, review_id, user_id)


@router.get(
    "/{review_id}/optimized",
    response_model=OptimizedCodeResponse,
    status_code=status.HTTP_200_OK,
    summary="Get optimized refactored code",
    description="Retrieves original vs refactored code and algorithmic complexity comparison."
)
async def get_optimized_code(
    review_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db)
):
    user_id = str(current_user["_id"])
    detail = await ReviewService.get_review_detail(db, review_id, user_id)
    return detail.optimized_code


@router.get(
    "/{review_id}/pdf",
    status_code=status.HTTP_200_OK,
    summary="Download professional PDF audit report",
    description="Generates an executive-grade PDF code review report with scorecards, findings table, and complexity diffs."
)
async def download_review_pdf(
    review_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db)
):
    user_id = str(current_user["_id"])
    detail = await ReviewService.get_review_detail(db, review_id, user_id)

    review_dict = {
        "title": detail.title,
        "language": detail.language,
        "project_type": detail.project_type,
        "detected_frameworks": detail.detected_frameworks,
        "line_count": detail.line_count,
        "created_at": detail.created_at,
        "scores": detail.scores.model_dump(),
        "score_explanation": detail.score_explanation,
        "metrics": detail.metrics.model_dump() if detail.metrics else {},
        "recommendations": [r.model_dump() for r in detail.recommendations],
        "summary": detail.summary.model_dump(),
    }
    findings_list = [f.model_dump() for f in detail.findings]
    optimized_dict = detail.optimized_code.model_dump() if detail.optimized_code else None

    pdf_buffer = PdfService.generate_review_pdf(review_dict, findings_list, optimized_dict)
    filename = f"CodeGuardian_Audit_{review_id[:8]}.pdf"

    return StreamingResponse(
        pdf_buffer,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"'
        }
    )


@router.delete(
    "",
    status_code=status.HTTP_200_OK,
    summary="Delete all code reviews for current user",
    description="Permanently deletes all code reviews, associated findings, and optimized code diffs for the authenticated user."
)
async def delete_all_reviews(
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db)
):
    user_id = str(current_user["_id"])
    return await ReviewService.delete_all_reviews(db, user_id)


@router.delete(
    "/{review_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete code review",
    description="Permanently deletes review and cascades to associated findings and diffs."
)
async def delete_review(
    review_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db)
):
    user_id = str(current_user["_id"])
    return await ReviewService.delete_review(db, review_id, user_id)
