"""Review orchestrator service coordinating auto-detection, static analysis, metrics, Gemini AI, scoring, and DB persistence."""
from datetime import datetime, timezone
import hashlib
import re
import time
from typing import List, Optional
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.config import settings
from app.core.exceptions import EntityNotFoundException, PermissionDeniedException, ValidationException
from app.models.review import (
    ActionableRecommendation,
    CodeMetricsSummary,
    CodeReviewScores,
    CodeReviewSummary,
    ScorePillarBreakdown,
)
from app.schemas.finding_schemas import ReviewFindingResponse
from app.schemas.review_schemas import (
    OptimizedCodeResponse,
    ReviewDetailResponse,
    ReviewListItemResponse,
    ReviewListPaginationResponse,
    ReviewSubmissionRequest,
)
from app.services.ai_service import ai_service
from app.services.scoring_service import ScoringService
from app.services.static_analysis.analyzer_factory import AnalyzerFactory
from app.services.static_analysis.metrics_analyzer import MetricsAnalyzer
from app.services.static_analysis.project_detector import ProjectDetector


class ReviewService:
    """Coordinates full review workflow: detection, static AST/linters, metrics, AI reasoning, scoring, and storage."""

    @staticmethod
    def extract_snippet(code: str, line_start: Optional[int], line_end: Optional[int] = None) -> Optional[str]:
        """Extract exact 1-3 line snippet from source code around a finding's line number."""
        if not line_start or line_start < 1:
            return None
        lines = code.split("\n")
        if line_start > len(lines):
            return None
        end = min(len(lines), max(line_start, line_end or line_start))
        if end - line_start > 4:
            end = line_start + 4
        return "\n".join(lines[line_start - 1 : end]).strip() or None

    @classmethod
    async def process_and_create_review(
        cls,
        db: AsyncIOMotorDatabase,
        user_id: str,
        req: ReviewSubmissionRequest
    ) -> ReviewDetailResponse:
        start_time = time.time()
        now = datetime.now(timezone.utc)

        code_clean = req.code.strip()
        if not code_clean:
            raise ValidationException("Source code cannot be empty.")

        code_hash = hashlib.sha256(code_clean.encode("utf-8")).hexdigest()
        line_count = len(code_clean.split("\n"))

        # 1. Detect project type, canonical editor language, and frameworks
        detection = ProjectDetector.detect_snippet(
            code_clean,
            file_name=req.file_name,
            requested_language=req.language,
        )
        project_type = str(detection["project_type"])
        editor_language = str(detection["language"])
        detected_frameworks = list(detection["detected_frameworks"])
        effective_file_name = req.file_name or cls._default_file_name(project_type, req.title)

        # 2. Deterministic Static Code Analysis + Cyclomatic Complexity / Duplication Metrics
        analyzer = AnalyzerFactory.get_analyzer(project_type)
        static_result = await analyzer.analyze(code_clean)
        metrics_summary, metric_findings = MetricsAnalyzer.analyze_code_metrics(
            code_clean,
            language="python" if project_type == "python" else project_type,
            file_name=effective_file_name,
        )

        combined_static = list(static_result.findings) + list(metric_findings)

        # 3. Generative Semantic Analysis (Google Gemini AI)
        ai_result = await ai_service.analyze_and_optimize(
            code=code_clean,
            language=editor_language,
            static_findings=combined_static,
            project_type=project_type,
            detected_frameworks=detected_frameworks,
            metrics=metrics_summary,
            file_name=effective_file_name,
        )

        # 4. Normalize & Merge Findings
        all_raw_findings = []
        now = datetime.now(timezone.utc)

        # Static analyzer & metrics findings (Deterministic, confirmed: is_potential = False)
        for sf in combined_static:
            snippet = cls.extract_snippet(code_clean, sf.line, sf.line)
            all_raw_findings.append({
                "file_name": effective_file_name,
                "file_path": effective_file_name,
                "rule_id": sf.rule_id,
                "title": sf.title,
                "category": sf.category,
                "severity": sf.severity,
                "source": "static_analyzer",
                "analyzer_name": sf.source_tool,
                "is_potential": False,
                "line_start": sf.line,
                "line_end": sf.line,
                "code_snippet": snippet,
                "description": sf.message,
                "why_it_matters": f"Deterministic rule violation ({sf.rule_id}) identified by {sf.source_tool}.",
                "suggested_fix": sf.suggested_fix or "Review code according to standard conventions.",
                "original_snippet": snippet,
                "corrected_snippet": None,
            })

        # AI findings (Generative, heuristic: is_potential = True)
        for af in ai_result.findings:
            snippet = af.original_snippet or cls.extract_snippet(code_clean, af.line_start, af.line_end)
            all_raw_findings.append({
                "file_name": effective_file_name,
                "file_path": effective_file_name,
                "rule_id": "AI-SEMANTIC",
                "title": af.title,
                "category": af.category,
                "severity": af.severity,
                "source": "ai",
                "analyzer_name": settings.GEMINI_MODEL,
                "is_potential": True,
                "line_start": af.line_start,
                "line_end": af.line_end,
                "code_snippet": snippet,
                "description": af.description,
                "why_it_matters": af.why_it_matters,
                "suggested_fix": af.suggested_fix,
                "original_snippet": snippet,
                "corrected_snippet": af.corrected_snippet,
            })

        # 5. Compute Explainable Quality Scores & Prioritized Recommendations
        scores, score_explanation, score_breakdown, recommendations = ScoringService.calculate_detailed_scores(
            all_raw_findings,
            metrics=metrics_summary,
        )

        # 6. Calculate Metrics Summary
        critical_count = sum(1 for f in all_raw_findings if f["severity"] == "critical")
        warning_count = sum(1 for f in all_raw_findings if f["severity"] in ["major", "minor"])
        info_count = sum(1 for f in all_raw_findings if f["severity"] == "info")
        static_count = len(combined_static)
        ai_count = len(ai_result.findings)

        summary = CodeReviewSummary(
            total_issues=len(all_raw_findings),
            critical_count=critical_count,
            warning_count=warning_count,
            info_count=info_count,
            static_analysis_count=static_count,
            ai_analysis_count=ai_count,
        )

        duration_ms = int((time.time() - start_time) * 1000)

        # Resolve sequential Untitled titles if empty or default Untitled
        requested_title = (req.title or "").strip()
        if not requested_title or requested_title.lower() == "untitled" or re.match(r"^untitled\d*$", requested_title, re.IGNORECASE):
            existing = await db.code_reviews.find_one({
                "user_id": user_id,
                "title": {"$regex": f"^{re.escape(requested_title)}$", "$options": "i"}
            })
            if existing or not requested_title:
                review_title = await cls.get_next_untitled_title(db, user_id)
            else:
                review_title = requested_title
        else:
            review_title = requested_title

        # 7. Persist Parent CodeReview Document
        review_doc = {
            "user_id": user_id,
            "title": review_title,
            "language": project_type,  # Store project_type in language field for clean filtering/history compatibility
            "project_type": project_type,
            "detected_frameworks": detected_frameworks,
            "file_name": effective_file_name,
            "code_snippet": code_clean,
            "code_hash": code_hash,
            "line_count": line_count,
            "status": "completed",
            "scores": scores.model_dump(),
            "score_explanation": score_explanation,
            "score_breakdown": [b.model_dump() for b in score_breakdown],
            "metrics": metrics_summary.model_dump(),
            "recommendations": [r.model_dump() for r in recommendations],
            "summary": summary.model_dump(),
            "duration_ms": duration_ms,
            "error_message": None,
            "created_at": now,
            "updated_at": now,
        }
        res_review = await db.code_reviews.insert_one(review_doc)
        review_id_str = str(res_review.inserted_id)

        # 8. Persist Granular Findings
        finding_responses: List[ReviewFindingResponse] = []
        if all_raw_findings:
            finding_docs = [
                {"review_id": review_id_str, "user_id": user_id, "created_at": now, **f}
                for f in all_raw_findings
            ]
            res_findings = await db.review_findings.insert_many(finding_docs)
            for inserted_id, doc in zip(res_findings.inserted_ids, finding_docs):
                finding_responses.append(
                    ReviewFindingResponse(
                        id=str(inserted_id),
                        review_id=review_id_str,
                        file_name=doc.get("file_name"),
                        file_path=doc.get("file_path"),
                        rule_id=doc.get("rule_id"),
                        title=doc["title"],
                        category=doc["category"],
                        severity=doc["severity"],
                        source=doc["source"],
                        analyzer_name=doc["analyzer_name"],
                        is_potential=doc["is_potential"],
                        line_start=doc["line_start"],
                        line_end=doc["line_end"],
                        code_snippet=doc.get("code_snippet"),
                        description=doc["description"],
                        why_it_matters=doc["why_it_matters"],
                        suggested_fix=doc["suggested_fix"],
                        original_snippet=doc.get("original_snippet"),
                        corrected_snippet=doc.get("corrected_snippet"),
                        created_at=doc["created_at"],
                    )
                )

        # 9. Persist Optimized Code Record
        optimized_doc = {
            "review_id": review_id_str,
            "user_id": user_id,
            "language": editor_language,
            "original_code": code_clean,
            "optimized_code": ai_result.optimized_code,
            "improvements": ai_result.improvements,
            "time_complexity_before": ai_result.time_complexity_before,
            "time_complexity_after": ai_result.time_complexity_after,
            "space_complexity": ai_result.space_complexity,
            "created_at": now,
        }
        res_opt = await db.optimized_code.insert_one(optimized_doc)
        optimized_resp = OptimizedCodeResponse(
            id=str(res_opt.inserted_id),
            review_id=review_id_str,
            language=optimized_doc["language"],
            original_code=optimized_doc["original_code"],
            optimized_code=optimized_doc["optimized_code"],
            improvements=optimized_doc["improvements"],
            time_complexity_before=optimized_doc["time_complexity_before"],
            time_complexity_after=optimized_doc["time_complexity_after"],
            space_complexity=optimized_doc["space_complexity"],
            created_at=now,
        )

        return ReviewDetailResponse(
            id=review_id_str,
            user_id=user_id,
            title=review_doc["title"],
            language=review_doc["language"],
            project_type=project_type,
            detected_frameworks=detected_frameworks,
            file_name=effective_file_name,
            code_snippet=review_doc["code_snippet"],
            line_count=review_doc["line_count"],
            status=review_doc["status"],
            scores=scores,
            score_explanation=review_doc["score_explanation"],
            score_breakdown=score_breakdown,
            metrics=metrics_summary,
            recommendations=recommendations,
            summary=summary,
            duration_ms=duration_ms,
            findings=finding_responses,
            optimized_code=optimized_resp,
            created_at=now,
        )

    @staticmethod
    def _default_file_name(project_type: str, title: Optional[str]) -> str:
        ext_map = {
            "python": ".py",
            "java": ".java",
            "javascript": ".js",
            "react": ".jsx",
            "nodejs": ".js",
            "mern": ".js",
            "c": ".c",
            "cpp": ".cpp",
        }
        base = re.sub(r"[^a-zA-Z0-9_-]+", "_", (title or "Main").strip()) or "Main"
        ext = ext_map.get(project_type, ".txt")
        if base.lower().endswith(ext):
            return base
        return f"{base}{ext}"

    @classmethod
    async def get_review_detail(
        cls,
        db: AsyncIOMotorDatabase,
        review_id: str,
        user_id: str
    ) -> ReviewDetailResponse:
        """Fetch a specific review by ID, ensuring user ownership."""
        try:
            obj_id = ObjectId(review_id)
        except Exception:
            raise ValidationException("Invalid review ID format.")

        review_doc = await db.code_reviews.find_one({"_id": obj_id})
        if not review_doc:
            raise EntityNotFoundException("Review", review_id)

        if review_doc["user_id"] != user_id:
            raise PermissionDeniedException("You do not have permission to view this review.")

        findings_cursor = db.review_findings.find({"review_id": review_id})
        findings_docs = await findings_cursor.to_list(length=500)
        findings = [
            ReviewFindingResponse(
                id=str(f["_id"]),
                review_id=f["review_id"],
                file_name=f.get("file_name"),
                file_path=f.get("file_path"),
                rule_id=f.get("rule_id"),
                title=f["title"],
                category=f["category"],
                severity=f["severity"],
                source=f["source"],
                analyzer_name=f["analyzer_name"],
                is_potential=f.get("is_potential", True),
                line_start=f.get("line_start"),
                line_end=f.get("line_end"),
                code_snippet=f.get("code_snippet") or f.get("original_snippet"),
                description=f["description"],
                why_it_matters=f["why_it_matters"],
                suggested_fix=f["suggested_fix"],
                original_snippet=f.get("original_snippet"),
                corrected_snippet=f.get("corrected_snippet"),
                created_at=f["created_at"],
            )
            for f in findings_docs
        ]

        opt_doc = await db.optimized_code.find_one({"review_id": review_id})
        opt_resp = None
        if opt_doc:
            opt_resp = OptimizedCodeResponse(
                id=str(opt_doc["_id"]),
                review_id=opt_doc["review_id"],
                language=opt_doc["language"],
                original_code=opt_doc["original_code"],
                optimized_code=opt_doc["optimized_code"],
                improvements=opt_doc.get("improvements", []),
                time_complexity_before=opt_doc.get("time_complexity_before"),
                time_complexity_after=opt_doc.get("time_complexity_after"),
                space_complexity=opt_doc.get("space_complexity"),
                created_at=opt_doc["created_at"],
            )

        return ReviewDetailResponse(
            id=str(review_doc["_id"]),
            user_id=review_doc["user_id"],
            title=review_doc["title"],
            language=review_doc["language"],
            project_type=review_doc.get("project_type", review_doc["language"]),
            detected_frameworks=review_doc.get("detected_frameworks", []),
            file_name=review_doc.get("file_name"),
            code_snippet=review_doc["code_snippet"],
            line_count=review_doc["line_count"],
            status=review_doc["status"],
            scores=CodeReviewScores(**review_doc["scores"]),
            score_explanation=review_doc["score_explanation"],
            score_breakdown=[ScorePillarBreakdown(**b) for b in review_doc.get("score_breakdown", [])],
            metrics=CodeMetricsSummary(**review_doc.get("metrics", {})),
            recommendations=[ActionableRecommendation(**r) for r in review_doc.get("recommendations", [])],
            summary=CodeReviewSummary(**review_doc["summary"]),
            duration_ms=review_doc.get("duration_ms", 0),
            findings=findings,
            optimized_code=opt_resp,
            created_at=review_doc["created_at"],
        )

    @classmethod
    async def list_reviews(
        cls,
        db: AsyncIOMotorDatabase,
        user_id: str,
        page: int = 1,
        page_size: int = 10,
        language: Optional[str] = None
    ) -> ReviewListPaginationResponse:
        """Fetch paginated reviews belonging to the authenticated user."""
        filter_query: dict = {"user_id": user_id}
        if language:
            filter_query["language"] = language.lower()

        total = await db.code_reviews.count_documents(filter_query)
        total_pages = max(1, (total + page_size - 1) // page_size)
        skip = (page - 1) * page_size

        cursor = db.code_reviews.find(filter_query).sort("created_at", -1).skip(skip).limit(page_size)
        docs = await cursor.to_list(length=page_size)

        items = [
            ReviewListItemResponse(
                id=str(d["_id"]),
                title=d["title"],
                language=d["language"],
                project_type=d.get("project_type", d["language"]),
                line_count=d["line_count"],
                status=d["status"],
                overall_score=d["scores"].get("overall", 100),
                total_issues=d["summary"].get("total_issues", 0),
                critical_count=d["summary"].get("critical_count", 0),
                created_at=d["created_at"],
            )
            for d in docs
        ]

        return ReviewListPaginationResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    @classmethod
    async def delete_review(
        cls,
        db: AsyncIOMotorDatabase,
        review_id: str,
        user_id: str
    ) -> dict:
        """Delete review and cascade delete associated findings and optimized code."""
        try:
            obj_id = ObjectId(review_id)
        except Exception:
            raise ValidationException("Invalid review ID format.")

        review_doc = await db.code_reviews.find_one({"_id": obj_id})
        if not review_doc:
            raise EntityNotFoundException("Review", review_id)

        if review_doc["user_id"] != user_id:
            raise PermissionDeniedException("You do not have permission to delete this review.")

        await db.code_reviews.delete_one({"_id": obj_id})
        await db.review_findings.delete_many({"review_id": review_id})
        await db.optimized_code.delete_one({"review_id": review_id})

        return {"message": f"Review '{review_id}' successfully deleted."}

    @classmethod
    async def delete_all_reviews(
        cls,
        db: AsyncIOMotorDatabase,
        user_id: str
    ) -> dict:
        """Permanently deletes all code reviews, findings, and optimized code for a user."""
        cursor = db.code_reviews.find({"user_id": user_id}, {"_id": 1})
        docs = await cursor.to_list(length=10000)

        if not docs:
            return {"message": "No reviews found to delete.", "deleted_count": 0}

        obj_ids = [d["_id"] for d in docs]
        str_ids = [str(d["_id"]) for d in docs]

        del_reviews = await db.code_reviews.delete_many({"_id": {"$in": obj_ids}})
        del_findings = await db.review_findings.delete_many({"review_id": {"$in": str_ids}})
        del_diffs = await db.optimized_code.delete_many({"review_id": {"$in": str_ids}})

        return {
            "message": f"Successfully deleted {del_reviews.deleted_count} review(s).",
            "deleted_count": del_reviews.deleted_count,
            "deleted_findings_count": del_findings.deleted_count,
            "deleted_optimized_count": del_diffs.deleted_count,
        }

    @classmethod
    async def get_next_untitled_title(
        cls,
        db: AsyncIOMotorDatabase,
        user_id: str
    ) -> str:
        """Calculates next incremental title: Untitled, Untitled1, Untitled2..."""
        cursor = db.code_reviews.find(
            {"user_id": user_id, "title": {"$regex": r"^Untitled\d*$", "$options": "i"}},
            {"title": 1}
        )
        docs = await cursor.to_list(length=1000)
        existing_titles = {d.get("title", "").strip().lower() for d in docs}

        if "untitled" not in existing_titles:
            return "Untitled"

        idx = 1
        while f"untitled{idx}" in existing_titles:
            idx += 1
        return f"Untitled{idx}"
