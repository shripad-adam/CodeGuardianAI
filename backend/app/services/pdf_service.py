"""ReportLab PDF report generation service for CodeGuardian AI reviews."""
from datetime import datetime
import io
from typing import List, Optional
from xml.sax.saxutils import escape as xml_escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    HRFlowable,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


class NumberedCanvas:
    """Custom canvas that performs two passes to compute total page numbers."""
    def __init__(self, *args, **kwargs):
        pass


class PdfService:
    """Builds an executive-grade code audit PDF report."""

    @classmethod
    def generate_review_pdf(
        cls,
        review: dict,
        findings: List[dict],
        optimized: Optional[dict] = None
    ) -> io.BytesIO:
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=36,
            leftMargin=36,
            topMargin=36,
            bottomMargin=36,
        )

        styles = getSampleStyleSheet()
        
        # Custom Typography Styles
        title_style = ParagraphStyle(
            "DocTitle",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=22,
            leading=26,
            textColor=colors.HexColor("#0F172A"),
        )
        subtitle_style = ParagraphStyle(
            "DocSubtitle",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=10,
            leading=14,
            textColor=colors.HexColor("#64748B"),
        )
        section_heading = ParagraphStyle(
            "SectionHeading",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=13,
            leading=17,
            textColor=colors.HexColor("#0F172A"),
            spaceBefore=14,
            spaceAfter=6,
        )
        body_style = ParagraphStyle(
            "BodyDark",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=13,
            textColor=colors.HexColor("#334155"),
        )
        code_style = ParagraphStyle(
            "CodeBlock",
            parent=styles["Normal"],
            fontName="Courier",
            fontSize=8,
            leading=11,
            textColor=colors.HexColor("#0F172A"),
            backColor=colors.HexColor("#F8FAFC"),
        )
        disclaimer_style = ParagraphStyle(
            "Disclaimer",
            parent=styles["Normal"],
            fontName="Helvetica-Oblique",
            fontSize=8,
            leading=11,
            textColor=colors.HexColor("#94A3B8"),
        )

        story = []

        # 1. Header Banner
        review_title = xml_escape(review.get("title", "Code Review Audit"))
        project_type = xml_escape((review.get("project_type") or review.get("language", "generic")).upper())
        frameworks = review.get("detected_frameworks") or []
        fw_label = xml_escape(", ".join(frameworks)) if frameworks else project_type
        created_at_val = review.get("created_at")
        if isinstance(created_at_val, datetime):
            date_str = created_at_val.strftime("%Y-%m-%d %H:%M UTC")
        else:
            date_str = str(created_at_val)[:19]

        header_data = [
            [
                Paragraph("<b>CodeGuardian AI</b> — Automated Code Review &amp; Security Audit", subtitle_style),
                Paragraph(f"<b>Generated:</b> {date_str}", ParagraphStyle("RightDate", parent=subtitle_style, alignment=2)),
            ],
            [
                Paragraph(f"{review_title}", title_style),
                Paragraph(
                    f"<b>Project Type:</b> {project_type} | <b>Lines:</b> {review.get('line_count', 0)}<br/>"
                    f"<b>Stack:</b> {fw_label}",
                    ParagraphStyle("RightLang", parent=subtitle_style, alignment=2)
                ),
            ]
        ]
        header_table = Table(header_data, colWidths=[4.2 * inch, 3.3 * inch])
        header_table.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
        ]))
        story.append(header_table)
        story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#0284C7"), spaceAfter=14, spaceBefore=6))

        # 2. Executive Scorecard Banner
        scores = review.get("scores", {})
        overall_score = scores.get("overall", 100)
        
        score_color = colors.HexColor("#10B981") if overall_score >= 80 else (
            colors.HexColor("#F59E0B") if overall_score >= 50 else colors.HexColor("#EF4444")
        )

        scorecard_data = [
            [
                Paragraph(f"<font size=32 color='{score_color.hexval()}'><b>{overall_score}</b></font><font size=14 color='#64748B'>/100</font><br/><b>Overall Quality Score</b>", body_style),
                Paragraph(
                    f"<b>Correctness:</b> {scores.get('correctness', 100)}/100<br/>"
                    f"<b>Security:</b> {scores.get('security', 100)}/100<br/>"
                    f"<b>Performance:</b> {scores.get('performance', 100)}/100",
                    body_style
                ),
                Paragraph(
                    f"<b>Maintainability:</b> {scores.get('maintainability', 100)}/100<br/>"
                    f"<b>Readability:</b> {scores.get('readability', 100)}/100<br/>"
                    f"<b>Total Issues:</b> {len(findings)}",
                    body_style
                ),
            ]
        ]
        score_table = Table(scorecard_data, colWidths=[2.5 * inch, 2.5 * inch, 2.5 * inch])
        score_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
            ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#E2E8F0")),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
            ("TOPPADDING", (0, 0), (-1, -1), 10),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
            ("LEFTPADDING", (0, 0), (-1, -1), 12),
            ("RIGHTPADDING", (0, 0), (-1, -1), 12),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]))
        story.append(score_table)
        story.append(Spacer(1, 10))

        # Score Explanation & Disclaimer
        score_expl = xml_escape(review.get("score_explanation", "Code review completed successfully."))
        story.append(Paragraph(f"<b>Assessment:</b> {score_expl}", body_style))
        code_metrics = review.get("metrics") or {}
        if code_metrics:
            story.append(Spacer(1, 4))
            story.append(
                Paragraph(
                    f"<b>Complexity &amp; Duplication:</b> Avg Cyclomatic CC: {code_metrics.get('cyclomatic_complexity_avg', 1)} | "
                    f"Peak CC: {code_metrics.get('max_cyclomatic_complexity', 1)} | "
                    f"Duplication: {code_metrics.get('duplication_percentage', 0)}% "
                    f"({code_metrics.get('duplicate_blocks_count', 0)} block(s))",
                    body_style,
                )
            )
        story.append(Spacer(1, 12))

        # 3. Summary Metrics Bar
        summary = review.get("summary", {})
        metrics_data = [
            [
                Paragraph(f"<b>Critical:</b> {summary.get('critical_count', 0)}", body_style),
                Paragraph(f"<b>Warnings:</b> {summary.get('warning_count', 0)}", body_style),
                Paragraph(f"<b>Info:</b> {summary.get('info_count', 0)}", body_style),
                Paragraph(f"<b>Static Findings:</b> {summary.get('static_analysis_count', 0)}", body_style),
                Paragraph(f"<b>AI Inferences:</b> {summary.get('ai_analysis_count', 0)}", body_style),
            ]
        ]
        metrics_table = Table(metrics_data, colWidths=[1.5 * inch] * 5)
        metrics_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F1F5F9")),
            ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ]))
        story.append(metrics_table)
        story.append(Spacer(1, 14))

        # 4. Detailed Findings Section
        story.append(Paragraph("Detailed Review Findings", section_heading))

        if not findings:
            story.append(Paragraph("No syntax errors, security vulnerabilities, or code smells detected.", body_style))
        else:
            for idx, finding in enumerate(findings, 1):
                sev = finding.get("severity", "minor").lower()
                sev_color = {
                    "critical": "#DC2626",
                    "major": "#EA580C",
                    "minor": "#D97706",
                    "info": "#2563EB",
                }.get(sev, "#64748B")

                line_num = finding.get("line_start") or "N/A"
                file_ref = finding.get("file_name") or finding.get("file_path")
                loc_str = f"{xml_escape(file_ref)}:{line_num}" if file_ref else f"Line {line_num}"
                category = xml_escape(finding.get("category", "General").title())
                source_label = "Deterministic Static Tool" if finding.get("source") == "static_analyzer" else "AI Heuristic Model"
                tool_name = xml_escape(finding.get("analyzer_name", "analyzer"))
                safe_title = xml_escape(finding.get("title", "Issue"))

                item_header = [
                    [
                        Paragraph(f"<b>#{idx} {safe_title}</b>", ParagraphStyle("ItemH", parent=body_style, fontName="Helvetica-Bold", fontSize=10, textColor=colors.HexColor("#0F172A"))),
                        Paragraph(f"<font color='{sev_color}'><b>[{sev.upper()}]</b></font> | {loc_str} | {category}", ParagraphStyle("ItemMeta", parent=subtitle_style, alignment=2)),
                    ]
                ]
                item_table = Table(item_header, colWidths=[4.8 * inch, 2.7 * inch])
                item_table.setStyle(TableStyle([
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                ]))

                desc_text = (
                    f"<b>Source:</b> {source_label} ({tool_name})<br/>"
                    f"<b>Description:</b> {xml_escape(finding.get('description', ''))}<br/>"
                    f"<b>Why It Matters:</b> {xml_escape(finding.get('why_it_matters', ''))}<br/>"
                    f"<b>Suggested Fix:</b> {xml_escape(finding.get('suggested_fix', ''))}"
                )

                card_elements = [
                    item_table,
                    Spacer(1, 3),
                    Paragraph(desc_text, body_style),
                ]

                snippet = finding.get("code_snippet")
                if snippet:
                    card_elements.append(Spacer(1, 3))
                    card_elements.append(Paragraph(f"<b>Code:</b> <code>{xml_escape(snippet)}</code>", code_style))

                # Optional corrected snippet
                corrected = finding.get("corrected_snippet")
                if corrected:
                    card_elements.append(Spacer(1, 3))
                    card_elements.append(Paragraph(f"<b>Patch:</b> <code>{xml_escape(corrected)}</code>", code_style))

                card_elements.append(Spacer(1, 8))
                story.append(KeepTogether(card_elements))

        # 5. Optimization Summary (if present)
        if optimized:
            story.append(Spacer(1, 10))
            story.append(Paragraph("Automated Code Optimization & Complexity Analysis", section_heading))
            
            complexity_text = (
                f"<b>Time Complexity:</b> {xml_escape(str(optimized.get('time_complexity_before', 'N/A')))} "
                f"&rarr; <b>{xml_escape(str(optimized.get('time_complexity_after', 'N/A')))}</b> | "
                f"<b>Space Complexity:</b> {xml_escape(str(optimized.get('space_complexity', 'O(1)')))}"
            )
            story.append(Paragraph(complexity_text, body_style))
            story.append(Spacer(1, 6))

            improvements = optimized.get("improvements", [])
            if improvements:
                imp_bullets = "<br/>".join([f"&bull; {xml_escape(str(item))}" for item in improvements])
                story.append(Paragraph(f"<b>Key Architectural Enhancements:</b><br/>{imp_bullets}", body_style))
                story.append(Spacer(1, 8))

        # Recommendations summary if present
        recommendations = review.get("recommendations") or []
        if recommendations:
            story.append(Spacer(1, 6))
            story.append(Paragraph("Prioritized Actionable Recommendations", section_heading))
            for rec in recommendations[:6]:
                story.append(
                    Paragraph(
                        f"<b>[{xml_escape(str(rec.get('priority', 'P2')))}] {xml_escape(str(rec.get('title', '')))}:</b> "
                        f"{xml_escape(str(rec.get('description', '')))}",
                        body_style,
                    )
                )
                story.append(Spacer(1, 3))

        # 6. Academic & Viva Disclaimer
        story.append(Spacer(1, 16))
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#CBD5E1"), spaceAfter=6, spaceBefore=4))
        story.append(Paragraph(
            "Report generated by CodeGuardian AI. Deterministic static checks identify syntax errors and linter compliance; "
            "AI semantic analysis provides algorithmic suggestions. This report does not guarantee complete absence of all software defects.",
            disclaimer_style
        ))

        doc.build(story)
        buffer.seek(0)
        return buffer
