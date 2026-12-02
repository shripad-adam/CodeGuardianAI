"""Multi-file GitHub repository security, quality, complexity, duplication, and AI scanning service."""
import asyncio
from datetime import datetime, timezone
import logging
import time
from typing import Any, Dict, List, Optional, Tuple
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.config import settings
from app.core.exceptions import (
    EntityNotFoundException,
    PermissionDeniedException,
    ValidationException,
)
from app.models.review import (
    ActionableRecommendation,
    CodeMetricsSummary,
    CodeReviewScores,
    CodeReviewSummary,
    ScorePillarBreakdown,
)
from app.schemas.github_schemas import (
    RepoAnalysisDetailResponse,
    RepoAnalysisListItem,
    RepoAnalysisListResponse,
    RepoCommitComparisonResponse,
    RepoFileResultResponse,
    RepoFindingItem,
)
from app.services.ai_service import ai_service
from app.services.github_service import GitHubService
from app.services.review_service import ReviewService
from app.services.scoring_service import ScoringService
from app.services.static_analysis.analyzer_factory import AnalyzerFactory
from app.services.static_analysis.metrics_analyzer import MetricsAnalyzer
from app.services.static_analysis.project_detector import ProjectDetector

logger = logging.getLogger("codeguardian.reposcan")


class RepoScanService:
    """Orchestrates safe read-only repository analysis across all 8 project types and commit comparisons."""

    @classmethod
    async def analyze_repository(
        cls,
        db: AsyncIOMotorDatabase,
        user_id: str,
        owner: str,
        repo: str,
        branch: Optional[str] = None,
    ) -> RepoAnalysisDetailResponse:
        start_time = time.time()
        token = await GitHubService.get_user_access_token(db, user_id)

        details, candidate_blobs = await GitHubService.get_repo_details_and_tree(
            token, owner, repo, branch=branch
        )
        if not candidate_blobs:
            raise ValidationException(
                f"No analyzable source files found in '{details.repo_full_name}' on branch '{details.branch}'."
            )

        # Enforce file count and total payload limits to protect server resources
        selected_blobs: List[Dict[str, Any]] = []
        total_bytes = 0
        for blob in candidate_blobs:
            if len(selected_blobs) >= settings.MAX_REPO_FILES:
                break
            if total_bytes + blob["size"] > settings.MAX_REPO_TOTAL_BYTES:
                continue
            selected_blobs.append(blob)
            total_bytes += blob["size"]

        files_skipped = max(0, len(candidate_blobs) - len(selected_blobs))

        # Fetch file contents concurrently with bounded semaphore
        sem = asyncio.Semaphore(8)

        async def _fetch_blob(b: Dict[str, Any]) -> Optional[Tuple[Dict[str, Any], str]]:
            async with sem:
                txt = await GitHubService.fetch_file_text(
                    token, details.owner, details.repo_name, b["path"], details.branch
                )
                if txt is None or not txt.strip():
                    return None
                return (b, txt)

        fetched_raw = await asyncio.gather(*[_fetch_blob(b) for b in selected_blobs])
        fetched_files = [item for item in fetched_raw if item is not None]

        if not fetched_files:
            raise ValidationException("No readable text source files could be fetched from the repository.")

        # Analyze each file deterministically in bounded parallel batches (static tools + complexity + intra-file duplicates)
        repo_project_type = details.detected_project_type
        cross_dup_inputs: List[Tuple[str, str]] = [
            (blob["path"], code_text) for blob, code_text in fetched_files
        ]
        total_lines = sum(len(code_text.split("\n")) for _, code_text in fetched_files)
        all_findings_dicts: List[Dict[str, Any]] = []

        analyze_sem = asyncio.Semaphore(6)

        async def _analyze_single_file(blob: Dict[str, Any], code_text: str) -> Dict[str, Any]:
            path = blob["path"]
            name = blob["name"]
            line_count = len(code_text.split("\n"))

            file_det = ProjectDetector.detect_snippet(code_text, file_name=name, requested_language="auto")
            file_proj = str(file_det["project_type"])
            editor_lang = str(file_det["language"])

            # Apply MERN composite analyzer to JS/JSX/TS/TSX files inside MERN repos
            effective_analyzer_type = (
                "mern"
                if repo_project_type == "mern" and file_proj in ("javascript", "react", "nodejs", "mern")
                else file_proj
            )

            async with analyze_sem:
                analyzer = AnalyzerFactory.get_analyzer(effective_analyzer_type)
                static_res = await analyzer.analyze(code_text)

            file_metrics, metric_findings = MetricsAnalyzer.analyze_code_metrics(
                code_text,
                language="python" if editor_lang == "python" else editor_lang,
                file_name=name,
            )

            combined_static = list(static_res.findings) + list(metric_findings)
            file_findings: List[Dict[str, Any]] = []
            for sf in combined_static:
                snippet = ReviewService.extract_snippet(code_text, sf.line, sf.line)
                file_findings.append({
                    "file_path": path,
                    "file_name": name,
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
                    "why_it_matters": f"Deterministic violation ({sf.rule_id}) identified by {sf.source_tool}.",
                    "suggested_fix": sf.suggested_fix or "Refactor according to static analyzer guidance.",
                    "corrected_snippet": None,
                })

            return {
                "file_path": path,
                "file_name": name,
                "language": editor_lang,
                "project_type": effective_analyzer_type,
                "line_count": line_count,
                "size_bytes": blob["size"],
                "code_text": code_text,
                "static_raw": combined_static,
                "metrics": file_metrics,
                "findings": file_findings,
            }

        file_records: List[Dict[str, Any]] = list(
            await asyncio.gather(*[_analyze_single_file(b, txt) for b, txt in fetched_files])
        )

        # Cross-file duplicate code analysis across the repository
        cross_dup = MetricsAnalyzer.detect_cross_file_duplicates(cross_dup_inputs)
        if cross_dup["duplicate_blocks"]:
            # Attach cross-file duplicate finding to the secondary file
            seen_cross_keys = set()
            for blk in cross_dup["duplicate_blocks"][:8]:
                if blk["file_a"] == blk["file_b"]:
                    continue
                key = (blk["file_b"], blk["line_b"])
                if key in seen_cross_keys:
                    continue
                seen_cross_keys.add(key)
                target_rec = next((r for r in file_records if r["file_path"] == blk["file_b"]), None)
                if target_rec:
                    target_rec["findings"].append({
                        "file_path": blk["file_b"],
                        "file_name": target_rec["file_name"],
                        "rule_id": "METRICS-CROSS-DUP-001",
                        "title": f"Cross-File Duplicate Logic (matches {blk['file_a']})",
                        "category": "duplication",
                        "severity": "major",
                        "source": "static_analyzer",
                        "analyzer_name": "metrics-engine",
                        "is_potential": False,
                        "line_start": blk["line_b"],
                        "line_end": blk["line_b"] + blk["lines_count"] - 1,
                        "code_snippet": blk["snippet"],
                        "description": (
                            f"Lines {blk['line_b']}–{blk['line_b'] + blk['lines_count'] - 1} duplicate "
                            f"logic in '{blk['file_a']}' starting at line {blk['line_a']}."
                        ),
                        "why_it_matters": "Cross-file duplication causes inconsistent bug fixes and maintenance drift.",
                        "suggested_fix": "Extract duplicated code into a shared utility module or helper.",
                        "corrected_snippet": None,
                    })

        # Run Gemini AI deep reasoning on top 2 highest-risk files (bounded for latency & API safety)
        ranked_for_ai = sorted(
            file_records,
            key=lambda r: (
                sum(3 if f["severity"] == "critical" else 1 for f in r["findings"]),
                r["metrics"].max_cyclomatic_complexity,
            ),
            reverse=True,
        )
        for rec in ranked_for_ai[:2]:
            if not rec["findings"] and rec["metrics"].max_cyclomatic_complexity <= 5:
                continue
            ai_res = await ai_service.analyze_and_optimize(
                code=rec["code_text"][:18000],
                language=rec["language"],
                static_findings=rec["static_raw"],
                project_type=rec["project_type"],
                detected_frameworks=details.detected_frameworks,
                metrics=rec["metrics"],
                file_name=rec["file_path"],
            )
            rec["ai_summary"] = ai_res.executive_summary
            for af in ai_res.findings[:6]:
                snippet = af.original_snippet or ReviewService.extract_snippet(
                    rec["code_text"], af.line_start, af.line_end
                )
                rec["findings"].append({
                    "file_path": rec["file_path"],
                    "file_name": rec["file_name"],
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
                    "corrected_snippet": af.corrected_snippet,
                })

        # Compute per-file scores & aggregate repository metrics
        file_docs_to_insert: List[Dict[str, Any]] = []
        file_responses: List[RepoFileResultResponse] = []
        all_cc_avgs: List[float] = []
        all_high_cc: List[Dict[str, Any]] = []
        max_cc_overall = 1
        total_fn_count = 0

        for rec in file_records:
            f_findings = rec["findings"]
            all_findings_dicts.extend(f_findings)

            f_scores, _, _, _ = ScoringService.calculate_detailed_scores(
                f_findings, metrics=rec["metrics"]
            )
            f_summary = CodeReviewSummary(
                total_issues=len(f_findings),
                critical_count=sum(1 for f in f_findings if f["severity"] == "critical"),
                warning_count=sum(1 for f in f_findings if f["severity"] in ("major", "minor")),
                info_count=sum(1 for f in f_findings if f["severity"] == "info"),
                static_analysis_count=sum(1 for f in f_findings if f["source"] == "static_analyzer"),
                ai_analysis_count=sum(1 for f in f_findings if f["source"] == "ai"),
            )

            all_cc_avgs.append(rec["metrics"].cyclomatic_complexity_avg)
            max_cc_overall = max(max_cc_overall, rec["metrics"].max_cyclomatic_complexity)
            total_fn_count += rec["metrics"].function_count
            for hcf in rec["metrics"].high_complexity_functions:
                all_high_cc.append({"file_path": rec["file_path"], **hcf})

            rec["computed_scores"] = f_scores
            rec["computed_summary"] = f_summary

        # Repository-level metrics
        repo_metrics = CodeMetricsSummary(
            cyclomatic_complexity_avg=round(sum(all_cc_avgs) / max(1, len(all_cc_avgs)), 2),
            max_cyclomatic_complexity=max_cc_overall,
            function_count=total_fn_count,
            high_complexity_functions=sorted(all_high_cc, key=lambda x: x["complexity"], reverse=True)[:15],
            duplication_percentage=cross_dup["duplication_percentage"],
            duplicate_blocks_count=cross_dup["duplicate_blocks_count"],
            duplicate_blocks=cross_dup["duplicate_blocks"],
        )

        # Repository-level scores: blend average per-file scores with severe finding pressure
        # so multi-file repos aren't unfairly zeroed out by minor issues across 50 files,
        # while critical/major issues across files visibly lower scores.
        repo_scores, score_explanation, score_breakdown, recommendations = cls._compute_repo_scores(
            file_records, all_findings_dicts, repo_metrics
        )

        repo_summary = CodeReviewSummary(
            total_issues=len(all_findings_dicts),
            critical_count=sum(1 for f in all_findings_dicts if f["severity"] == "critical"),
            warning_count=sum(1 for f in all_findings_dicts if f["severity"] in ("major", "minor")),
            info_count=sum(1 for f in all_findings_dicts if f["severity"] == "info"),
            static_analysis_count=sum(1 for f in all_findings_dicts if f["source"] == "static_analyzer"),
            ai_analysis_count=sum(1 for f in all_findings_dicts if f["source"] == "ai"),
        )

        # Executive AI summary
        prioritized_findings = sorted(
            all_findings_dicts,
            key=lambda f: {"critical": 0, "major": 1, "minor": 2, "info": 3}.get(f["severity"], 4),
        )
        executive_summary = await ai_service.summarize_repository(
            repo_full_name=details.repo_full_name,
            project_type=repo_project_type,
            frameworks=details.detected_frameworks,
            files_scanned=len(file_records),
            top_findings=prioritized_findings[:20],
            metrics=repo_metrics,
        )

        now = datetime.now(timezone.utc)
        duration_ms = int((time.time() - start_time) * 1000)

        analysis_doc = {
            "user_id": user_id,
            "repo_full_name": details.repo_full_name,
            "owner": details.owner,
            "repo_name": details.repo_name,
            "branch": details.branch,
            "commit_sha": details.commit_sha,
            "commit_message": details.commit_message,
            "is_private": details.private,
            "html_url": details.html_url,
            "project_type": repo_project_type,
            "detected_frameworks": details.detected_frameworks,
            "languages_breakdown": details.languages,
            "structure_tree": [s.model_dump() for s in details.structure[:250]],
            "files_scanned": len(file_records),
            "files_skipped": files_skipped,
            "total_lines": total_lines,
            "scores": repo_scores.model_dump(),
            "score_explanation": score_explanation,
            "score_breakdown": [b.model_dump() for b in score_breakdown],
            "metrics": repo_metrics.model_dump(),
            "summary": repo_summary.model_dump(),
            "recommendations": [r.model_dump() for r in recommendations],
            "executive_summary": executive_summary,
            "duration_ms": duration_ms,
            "status": "completed",
            "created_at": now,
        }

        res_analysis = await db.repo_analyses.insert_one(analysis_doc)
        analysis_id_str = str(res_analysis.inserted_id)

        for rec in file_records:
            fdoc = {
                "analysis_id": analysis_id_str,
                "user_id": user_id,
                "file_path": rec["file_path"],
                "file_name": rec["file_name"],
                "language": rec["language"],
                "project_type": rec["project_type"],
                "line_count": rec["line_count"],
                "size_bytes": rec["size_bytes"],
                "scores": rec["computed_scores"].model_dump(),
                "metrics": rec["metrics"].model_dump(),
                "summary": rec["computed_summary"].model_dump(),
                "findings": rec["findings"],
                "ai_summary": rec.get("ai_summary"),
                "created_at": now,
            }
            file_docs_to_insert.append(fdoc)

        if file_docs_to_insert:
            res_files = await db.repo_file_results.insert_many(file_docs_to_insert)
            for ins_id, fdoc in zip(res_files.inserted_ids, file_docs_to_insert):
                file_responses.append(
                    RepoFileResultResponse(
                        id=str(ins_id),
                        file_path=fdoc["file_path"],
                        file_name=fdoc["file_name"],
                        language=fdoc["language"],
                        project_type=fdoc["project_type"],
                        line_count=fdoc["line_count"],
                        size_bytes=fdoc["size_bytes"],
                        scores=CodeReviewScores(**fdoc["scores"]),
                        metrics=CodeMetricsSummary(**fdoc["metrics"]),
                        summary=CodeReviewSummary(**fdoc["summary"]),
                        findings=[RepoFindingItem(**fi) for fi in fdoc["findings"]],
                        ai_summary=fdoc.get("ai_summary"),
                    )
                )

        return RepoAnalysisDetailResponse(
            id=analysis_id_str,
            user_id=user_id,
            repo_full_name=details.repo_full_name,
            owner=details.owner,
            repo_name=details.repo_name,
            branch=details.branch,
            commit_sha=details.commit_sha,
            commit_message=details.commit_message,
            is_private=details.private,
            html_url=details.html_url,
            project_type=repo_project_type,
            detected_frameworks=details.detected_frameworks,
            languages_breakdown=details.languages,
            structure_tree=analysis_doc["structure_tree"],
            files_scanned=len(file_records),
            files_skipped=files_skipped,
            total_lines=total_lines,
            scores=repo_scores,
            score_explanation=score_explanation,
            score_breakdown=score_breakdown,
            metrics=repo_metrics,
            summary=repo_summary,
            recommendations=recommendations,
            executive_summary=executive_summary,
            duration_ms=duration_ms,
            status="completed",
            files=file_responses,
            all_findings=[RepoFindingItem(**fi) for fi in prioritized_findings[:300]],
            created_at=now,
        )

    @classmethod
    def _compute_repo_scores(
        cls,
        file_records: List[Dict[str, Any]],
        all_findings: List[Dict[str, Any]],
        repo_metrics: CodeMetricsSummary,
    ) -> Tuple[CodeReviewScores, str, List[ScorePillarBreakdown], List[ActionableRecommendation]]:
        """Aggregate per-file pillar scores weighted by file size + repository-level risk penalties."""
        pillars = ("correctness", "security", "performance", "maintainability", "readability")
        total_weight = sum(max(10, r["line_count"]) for r in file_records) or 1

        avg_pillars: Dict[str, int] = {}
        for p in pillars:
            weighted_sum = sum(
                getattr(r["computed_scores"], p) * max(10, r["line_count"])
                for r in file_records
            )
            avg_pillars[p] = int(round(weighted_sum / total_weight))

        # Apply duplication penalty if cross-file duplication is high
        if repo_metrics.duplication_percentage >= 15.0:
            dup_pen = min(20, int(repo_metrics.duplication_percentage * 0.4))
            avg_pillars["maintainability"] = max(0, avg_pillars["maintainability"] - dup_pen)

        overall = int(
            round(sum(avg_pillars[p] * w for p, w in ScoringService.CATEGORY_WEIGHTS.items()))
        )
        repo_scores = CodeReviewScores(
            overall=max(0, min(100, overall)),
            correctness=avg_pillars["correctness"],
            security=avg_pillars["security"],
            performance=avg_pillars["performance"],
            maintainability=avg_pillars["maintainability"],
            readability=avg_pillars["readability"],
        )

        # Build transparent breakdown referencing top findings per pillar
        _, base_expl, raw_breakdown, recommendations = ScoringService.calculate_detailed_scores(
            all_findings[:100], metrics=repo_metrics
        )
        breakdown = [
            ScorePillarBreakdown(
                pillar=b.pillar,
                weight=b.weight,
                score=avg_pillars[b.pillar],
                deductions=b.deductions[:8],
            )
            for b in raw_breakdown
        ]

        explanation = (
            f"Repository Score: {repo_scores.overall}/100 across {len(file_records)} file(s). "
            + base_expl.split(". ", 1)[-1]
        )
        return repo_scores, explanation, breakdown, recommendations

    @classmethod
    async def list_analyses(
        cls,
        db: AsyncIOMotorDatabase,
        user_id: str,
        repo_full_name: Optional[str] = None,
        page: int = 1,
        page_size: int = 10,
    ) -> RepoAnalysisListResponse:
        query: Dict[str, Any] = {"user_id": user_id}
        if repo_full_name:
            query["repo_full_name"] = repo_full_name

        total = await db.repo_analyses.count_documents(query)
        total_pages = max(1, (total + page_size - 1) // page_size)
        skip = (page - 1) * page_size

        cursor = db.repo_analyses.find(query).sort("created_at", -1).skip(skip).limit(page_size)
        docs = await cursor.to_list(length=page_size)

        items = [
            RepoAnalysisListItem(
                id=str(d["_id"]),
                repo_full_name=d["repo_full_name"],
                branch=d["branch"],
                commit_sha=d["commit_sha"],
                project_type=d["project_type"],
                detected_frameworks=d.get("detected_frameworks", []),
                files_scanned=d.get("files_scanned", 0),
                overall_score=d.get("scores", {}).get("overall", 100),
                total_issues=d.get("summary", {}).get("total_issues", 0),
                critical_count=d.get("summary", {}).get("critical_count", 0),
                created_at=d["created_at"],
            )
            for d in docs
        ]
        return RepoAnalysisListResponse(
            items=items, total=total, page=page, page_size=page_size, total_pages=total_pages
        )

    @classmethod
    async def get_analysis_detail(
        cls, db: AsyncIOMotorDatabase, analysis_id: str, user_id: str
    ) -> RepoAnalysisDetailResponse:
        try:
            obj_id = ObjectId(analysis_id)
        except Exception:
            raise ValidationException("Invalid repository analysis ID format.")

        doc = await db.repo_analyses.find_one({"_id": obj_id})
        if not doc:
            raise EntityNotFoundException("Repository Analysis", analysis_id)
        if doc["user_id"] != user_id:
            raise PermissionDeniedException("You do not have permission to view this repository analysis.")

        file_cursor = db.repo_file_results.find({"analysis_id": analysis_id})
        file_docs = await file_cursor.to_list(length=300)

        files: List[RepoFileResultResponse] = []
        all_findings: List[RepoFindingItem] = []

        for fd in file_docs:
            f_items = [RepoFindingItem(**fi) for fi in fd.get("findings", [])]
            all_findings.extend(f_items)
            files.append(
                RepoFileResultResponse(
                    id=str(fd["_id"]),
                    file_path=fd["file_path"],
                    file_name=fd["file_name"],
                    language=fd["language"],
                    project_type=fd["project_type"],
                    line_count=fd["line_count"],
                    size_bytes=fd["size_bytes"],
                    scores=CodeReviewScores(**fd["scores"]),
                    metrics=CodeMetricsSummary(**fd.get("metrics", {})),
                    summary=CodeReviewSummary(**fd["summary"]),
                    findings=f_items,
                    ai_summary=fd.get("ai_summary"),
                )
            )

        all_findings.sort(
            key=lambda f: {"critical": 0, "major": 1, "minor": 2, "info": 3}.get(f.severity, 4)
        )

        return RepoAnalysisDetailResponse(
            id=str(doc["_id"]),
            user_id=doc["user_id"],
            repo_full_name=doc["repo_full_name"],
            owner=doc["owner"],
            repo_name=doc["repo_name"],
            branch=doc["branch"],
            commit_sha=doc["commit_sha"],
            commit_message=doc.get("commit_message"),
            is_private=doc.get("is_private", False),
            html_url=doc.get("html_url"),
            project_type=doc["project_type"],
            detected_frameworks=doc.get("detected_frameworks", []),
            languages_breakdown=doc.get("languages_breakdown", {}),
            structure_tree=doc.get("structure_tree", []),
            files_scanned=doc.get("files_scanned", len(files)),
            files_skipped=doc.get("files_skipped", 0),
            total_lines=doc.get("total_lines", 0),
            scores=CodeReviewScores(**doc["scores"]),
            score_explanation=doc.get("score_explanation", ""),
            score_breakdown=[ScorePillarBreakdown(**b) for b in doc.get("score_breakdown", [])],
            metrics=CodeMetricsSummary(**doc.get("metrics", {})),
            summary=CodeReviewSummary(**doc["summary"]),
            recommendations=[ActionableRecommendation(**r) for r in doc.get("recommendations", [])],
            executive_summary=doc.get("executive_summary", ""),
            duration_ms=doc.get("duration_ms", 0),
            status=doc.get("status", "completed"),
            files=files,
            all_findings=all_findings[:300],
            created_at=doc["created_at"],
        )

    @classmethod
    async def delete_analysis(
        cls, db: AsyncIOMotorDatabase, analysis_id: str, user_id: str
    ) -> dict:
        try:
            obj_id = ObjectId(analysis_id)
        except Exception:
            raise ValidationException("Invalid repository analysis ID format.")

        doc = await db.repo_analyses.find_one({"_id": obj_id})
        if not doc:
            raise EntityNotFoundException("Repository Analysis", analysis_id)
        if doc["user_id"] != user_id:
            raise PermissionDeniedException("You do not have permission to delete this analysis.")

        await db.repo_analyses.delete_one({"_id": obj_id})
        await db.repo_file_results.delete_many({"analysis_id": analysis_id})
        return {"message": f"Repository analysis '{analysis_id}' deleted."}

    @classmethod
    async def compare_commits(
        cls, db: AsyncIOMotorDatabase, user_id: str, base_id: str, target_id: str
    ) -> RepoCommitComparisonResponse:
        """Compare two repository scan snapshots (typically two different commits or branches)."""
        base = await cls.get_analysis_detail(db, base_id, user_id)
        target = await cls.get_analysis_detail(db, target_id, user_id)

        if base.repo_full_name != target.repo_full_name:
            raise ValidationException("Both analyses must belong to the same GitHub repository to compare commits.")

        score_deltas = {
            "overall": target.scores.overall - base.scores.overall,
            "correctness": target.scores.correctness - base.scores.correctness,
            "security": target.scores.security - base.scores.security,
            "performance": target.scores.performance - base.scores.performance,
            "maintainability": target.scores.maintainability - base.scores.maintainability,
            "readability": target.scores.readability - base.scores.readability,
        }

        def _sig(f: RepoFindingItem) -> tuple:
            return (f.file_path, f.rule_id or f.title, f.title)

        base_map = {_sig(f): f for f in base.all_findings}
        target_map = {_sig(f): f for f in target.all_findings}

        newly_introduced = [f for k, f in target_map.items() if k not in base_map]
        resolved = [f for k, f in base_map.items() if k not in target_map]

        base_files = {f.file_path: f for f in base.files}
        target_files = {f.file_path: f for f in target.files}
        all_paths = sorted(set(base_files.keys()) | set(target_files.keys()))

        changed_files_summary: List[Dict[str, Any]] = []
        for path in all_paths:
            bf = base_files.get(path)
            tf = target_files.get(path)
            if bf and not tf:
                changed_files_summary.append({
                    "file_path": path,
                    "status": "removed",
                    "base_score": bf.scores.overall,
                    "target_score": None,
                    "score_delta": None,
                })
            elif tf and not bf:
                changed_files_summary.append({
                    "file_path": path,
                    "status": "added",
                    "base_score": None,
                    "target_score": tf.scores.overall,
                    "score_delta": None,
                })
            elif bf and tf:
                delta = tf.scores.overall - bf.scores.overall
                if delta != 0 or bf.summary.total_issues != tf.summary.total_issues:
                    changed_files_summary.append({
                        "file_path": path,
                        "status": "modified",
                        "base_score": bf.scores.overall,
                        "target_score": tf.scores.overall,
                        "score_delta": delta,
                        "base_issues": bf.summary.total_issues,
                        "target_issues": tf.summary.total_issues,
                    })

        base_item = RepoAnalysisListItem(
            id=base.id,
            repo_full_name=base.repo_full_name,
            branch=base.branch,
            commit_sha=base.commit_sha,
            project_type=base.project_type,
            detected_frameworks=base.detected_frameworks,
            files_scanned=base.files_scanned,
            overall_score=base.scores.overall,
            total_issues=base.summary.total_issues,
            critical_count=base.summary.critical_count,
            created_at=base.created_at,
        )
        target_item = RepoAnalysisListItem(
            id=target.id,
            repo_full_name=target.repo_full_name,
            branch=target.branch,
            commit_sha=target.commit_sha,
            project_type=target.project_type,
            detected_frameworks=target.detected_frameworks,
            files_scanned=target.files_scanned,
            overall_score=target.scores.overall,
            total_issues=target.summary.total_issues,
            critical_count=target.summary.critical_count,
            created_at=target.created_at,
        )

        return RepoCommitComparisonResponse(
            repo_full_name=target.repo_full_name,
            base_analysis=base_item,
            target_analysis=target_item,
            score_deltas=score_deltas,
            issue_delta=target.summary.total_issues - base.summary.total_issues,
            critical_delta=target.summary.critical_count - base.summary.critical_count,
            newly_introduced_issues=newly_introduced[:100],
            resolved_issues=resolved[:100],
            changed_files_summary=changed_files_summary[:100],
        )
