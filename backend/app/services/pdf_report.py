from io import BytesIO
from typing import List
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.models.models import Investigation


def _p(text: str, style: ParagraphStyle) -> Paragraph:
    safe = (
        (text or "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )
    return Paragraph(safe, style)


def generate_investigation_pdf(investigation: Investigation) -> bytes:
    """Render a clean, structured Digital Detective PDF report using ReportLab."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=0.65 * inch,
        leftMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
        title=f"Digital Detective Report - {investigation.id}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "DDTitle",
        parent=styles["Heading1"],
        fontSize=18,
        textColor=colors.HexColor("#0A192F"),
        spaceAfter=6,
    )
    subtitle_style = ParagraphStyle(
        "DDSubtitle",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.HexColor("#475569"),
        spaceAfter=12,
    )
    h2_style = ParagraphStyle(
        "DDH2",
        parent=styles["Heading2"],
        fontSize=12,
        textColor=colors.HexColor("#0F172A"),
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "DDBody",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor("#1E293B"),
        spaceAfter=4,
    )
    warn_style = ParagraphStyle(
        "DDWarn",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor("#92400E"),
        backColor=colors.HexColor("#FEF3C7"),
        borderPadding=6,
        spaceAfter=10,
    )

    story: List = []
    story.append(_p("DIGITAL DETECTIVE — OSINT VERIFICATION REPORT", title_style))
    story.append(
        _p(
            f"Investigation ID: {investigation.id} | Type: {investigation.content_type.upper()} | "
            f"Timestamp: {investigation.created_at.strftime('%Y-%m-%d %H:%M UTC')}",
            subtitle_style,
        )
    )

    if investigation.is_demo_data:
        story.append(
            _p(
                "NOTICE — DEMO DATA: One or more external AI/OSINT integrations were unconfigured and ran using "
                "simulated demonstration adapters. Do not treat simulated findings as real investigative evidence.",
                warn_style,
            )
        )

    report = investigation.final_report
    if report:
        summary_rows = [
            ["Investigation Title", investigation.title[:90]],
            ["Final Verdict", report.verdict_category],
            ["Confidence Level", report.confidence_level],
            [
                "Evidence Score",
                f"{report.evidence_confidence_score}/100"
                if report.evidence_confidence_score is not None
                else "Not quantified (insufficient/demo evidence)",
            ],
            ["Synthesis Engine", report.synthesis_provider],
        ]
        table = Table(summary_rows, colWidths=[1.8 * inch, 5.2 * inch])
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F1F5F9")),
                    ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#0F172A")),
                    ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(table)
        story.append(Spacer(1, 10))

        story.append(_p("Overall Assessment", h2_style))
        story.append(_p(report.overall_assessment, body_style))

        for label, items in [
            ("Supporting Evidence", report.supporting_evidence),
            ("Conflicting Evidence", report.conflicting_evidence),
            ("Missing Evidence", report.missing_evidence),
            ("Recommended Next Steps", report.recommended_next_steps),
            ("Verification Limitations", report.limitations),
        ]:
            if items:
                story.append(_p(label, h2_style))
                for item in items:
                    story.append(_p(f"• {item}", body_style))

    # Image modules
    if investigation.image_metadata:
        m = investigation.image_metadata
        story.append(_p("Image Metadata & Forensics", h2_style))
        story.append(
            _p(
                f"EXIF Present: {'Yes' if m.exif_present else 'No'} | "
                f"Camera: {(m.camera_make or 'Unknown')} {(m.camera_model or '')} | "
                f"Software: {m.software_used or 'None detected'} | "
                f"ELA Score: {m.ela_score if m.ela_score is not None else 'N/A'}",
                body_style,
            )
        )
        if m.forensic_notes:
            story.append(_p(m.forensic_notes, body_style))

    if investigation.reverse_search_results:
        story.append(_p("Reverse Image Search Findings", h2_style))
        for r in investigation.reverse_search_results:
            story.append(
                _p(
                    f"• [{r.provider}] Match: {r.match_type} | {r.page_title or 'N/A'} "
                    f"({r.source_url or 'No URL'}) — {r.context_notes or ''}",
                    body_style,
                )
            )

    if investigation.geolocation_result:
        g = investigation.geolocation_result
        story.append(_p("Geolocation Estimation", h2_style))
        story.append(
            _p(
                f"Region Estimate: {g.possible_city or ''} {g.possible_region or ''} {g.possible_country or 'Undetermined'} "
                f"| Confidence: {g.confidence_level} | Reasoning: {g.reasoning or 'N/A'}",
                body_style,
            )
        )

    if investigation.ai_detection_results:
        story.append(_p("AI-Generated Content Detection", h2_style))
        for ai in investigation.ai_detection_results:
            prob_txt = f"{round(ai.probability_score * 100, 1)}%" if ai.probability_score is not None else "N/A"
            story.append(
                _p(
                    f"• {ai.provider} ({ai.model_name}): Label={ai.detection_label}, Score={prob_txt}, "
                    f"Confidence={ai.confidence_level}. {ai.explanation or ''}",
                    body_style,
                )
            )

    if investigation.extracted_claims:
        story.append(_p("Extracted Claims", h2_style))
        for c in investigation.extracted_claims:
            story.append(
                _p(
                    f"• [{c.verification_status.upper()}] ({c.claim_type}) {c.claim_text}",
                    body_style,
                )
            )

    if investigation.evidence_sources:
        story.append(_p("Evidence Sources", h2_style))
        for s in investigation.evidence_sources:
            story.append(
                _p(f"• [{s.stance.upper()}] {s.title} — {s.url}", body_style)
            )

    story.append(Spacer(1, 14))
    story.append(
        _p(
            "Generated by Digital Detective: An AI-Orchestrated Framework for Multimodal OSINT-Based Media Authenticity Verification.",
            subtitle_style,
        )
    )

    doc.build(story)
    return buffer.getvalue()
