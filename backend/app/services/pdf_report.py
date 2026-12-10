from io import BytesIO
from typing import List
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.models.models import Investigation

FULL_PROJECT_TITLE = (
    "GeoTraceAI: An Intelligent AI System Using OSINT Tools for Image Geolocation and Deepfake Detection"
)


def _p(text: str, style: ParagraphStyle) -> Paragraph:
    safe = (
        (text or "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )
    return Paragraph(safe, style)


def _verdict_palette(verdict: str):
    if verdict == "Likely Authentic":
        return colors.HexColor("#ECFDF5"), colors.HexColor("#047857")
    if verdict == "Likely AI-Generated":
        return colors.HexColor("#FFF1F2"), colors.HexColor("#BE123C")
    if verdict == "Potentially Manipulated":
        return colors.HexColor("#FFFBEB"), colors.HexColor("#B45309")
    if verdict == "Contextually Misleading":
        return colors.HexColor("#FFF7ED"), colors.HexColor("#C2410C")
    return colors.HexColor("#F1F5F9"), colors.HexColor("#334155")


def generate_investigation_pdf(investigation: Investigation) -> bytes:
    """Render an executive, plain-English GeoTraceAI PDF verification dossier using ReportLab."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=0.6 * inch,
        leftMargin=0.6 * inch,
        topMargin=0.55 * inch,
        bottomMargin=0.55 * inch,
        title=f"GeoTraceAI Report - {investigation.id}",
    )

    styles = getSampleStyleSheet()
    banner_title = ParagraphStyle(
        "GTBannerTitle",
        parent=styles["Heading1"],
        fontSize=15,
        leading=19,
        textColor=colors.white,
        fontName="Helvetica-Bold",
        spaceAfter=3,
    )
    banner_sub = ParagraphStyle(
        "GTBannerSub",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=11.5,
        textColor=colors.HexColor("#DDD6FE"),
    )
    meta_line = ParagraphStyle(
        "GTMetaLine",
        parent=styles["Normal"],
        fontSize=8.5,
        textColor=colors.HexColor("#5B21B6"),
        spaceAfter=10,
    )
    h2_style = ParagraphStyle(
        "GTH2",
        parent=styles["Heading2"],
        fontSize=11.5,
        leading=15,
        fontName="Helvetica-Bold",
        textColor=colors.HexColor("#4C1D95"),
        spaceBefore=11,
        spaceAfter=5,
    )
    body_style = ParagraphStyle(
        "GTBody",
        parent=styles["Normal"],
        fontSize=9.3,
        leading=13.5,
        textColor=colors.HexColor("#1E293B"),
        spaceAfter=4,
    )
    bold_q_style = ParagraphStyle(
        "GTQ",
        parent=styles["Normal"],
        fontSize=9.3,
        leading=13,
        fontName="Helvetica-Bold",
        textColor=colors.HexColor("#0F766E"),
        spaceAfter=1,
    )
    warn_style = ParagraphStyle(
        "GTWarn",
        parent=styles["Normal"],
        fontSize=9,
        leading=12.5,
        textColor=colors.HexColor("#92400E"),
        backColor=colors.HexColor("#FEF3C7"),
        borderPadding=6,
        spaceAfter=10,
    )
    footer_style = ParagraphStyle(
        "GTFooter",
        parent=styles["Normal"],
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#64748B"),
    )

    story: List = []

    # Branded Header Banner
    banner_table = Table(
        [
            [
                [
                    _p("GeoTraceAI — Verification & Authenticity Report", banner_title),
                    _p(FULL_PROJECT_TITLE, banner_sub),
                ]
            ]
        ],
        colWidths=[7.3 * inch],
    )
    banner_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#5B21B6")),
                ("PADDING", (0, 0), (-1, -1), 12),
                ("ROUNDEDCORNERS", [6, 6, 6, 6]),
            ]
        )
    )
    story.append(banner_table)
    story.append(Spacer(1, 8))
    story.append(
        _p(
            f"Case ID: {investigation.id}  |  Media Type: {investigation.content_type.upper()}  |  "
            f"Analyzed: {investigation.created_at.strftime('%Y-%m-%d %H:%M UTC')}",
            meta_line,
        )
    )

    if investigation.is_demo_data:
        story.append(
            _p(
                "NOTICE — DEMO ADAPTER USED: One or more external paid search keys were unavailable, so a demonstration "
                "adapter was used for that step. Local file, pixel, container, and metadata checks remain real.",
                warn_style,
            )
        )

    report = investigation.final_report
    if report:
        v_bg, v_fg = _verdict_palette(report.verdict_category)
        score_str = (
            f"{report.evidence_confidence_score}/100 ({report.confidence_level})"
            if report.evidence_confidence_score is not None
            else f"{report.confidence_level} (Not quantified)"
        )
        summary_rows = [
            ["Case Title", investigation.title[:95]],
            ["Final Conclusion", report.verdict_category],
            ["Confidence Level", score_str],
            ["Analysis Engine", report.synthesis_provider],
        ]
        if investigation.submitted_context:
            summary_rows.append(["Claim / Caption Checked", investigation.submitted_context[:180]])

        table = Table(summary_rows, colWidths=[1.85 * inch, 5.45 * inch])
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F3EEFF")),
                    ("BACKGROUND", (1, 1), (1, 1), v_bg),
                    ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#4C1D95")),
                    ("TEXTCOLOR", (1, 1), (1, 1), v_fg),
                    ("TEXTCOLOR", (1, 0), (1, 0), colors.HexColor("#1E1B4B")),
                    ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                    ("FONTNAME", (1, 1), (1, 1), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9.2),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#DDD6FE")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("PADDING", (0, 0), (-1, -1), 6.5),
                ]
            )
        )
        story.append(table)
        story.append(Spacer(1, 10))

        # Plain-English Executive Summary (6 Key Questions)
        plain = report.plain_english_summary or {}
        if plain:
            story.append(_p("Easy-to-Understand Summary (Plain English Guide)", h2_style))
            qa_pairs = [
                ("1. Is this genuine or AI-generated?", plain.get("authenticity_answer")),
                ("2. Can the location be identified?", plain.get("location_answer")),
                ("3. Why did the system reach this conclusion?", plain.get("reasoning_explanation") or report.overall_assessment),
                ("4. How confident is the system?", plain.get("confidence_explanation")),
                ("5. What should you understand from this report?", plain.get("user_takeaway")),
            ]
            for q_title, ans in qa_pairs:
                if ans:
                    story.append(_p(q_title, bold_q_style))
                    story.append(_p(str(ans), body_style))

            ev_list = plain.get("evidence_found_summary") or []
            if ev_list:
                story.append(_p("6. Key Evidence Found:", bold_q_style))
                for ev in ev_list:
                    story.append(_p(f"• {ev}", body_style))
        else:
            story.append(_p("Overall Assessment", h2_style))
            story.append(_p(report.overall_assessment, body_style))

        for label, items in [
            ("Supporting Evidence", report.supporting_evidence),
            ("Conflicting / Warning Evidence", report.conflicting_evidence),
            ("Missing Information", report.missing_evidence),
            ("Recommended Next Steps", report.recommended_next_steps),
            ("Important Limitations", report.limitations),
        ]:
            if items:
                story.append(_p(label, h2_style))
                for item in items:
                    story.append(_p(f"• {item}", body_style))

    # Context Consistency / Out-of-Context Check
    if investigation.context_consistency:
        cc = investigation.context_consistency
        story.append(_p("Caption & Context Consistency Check", h2_style))
        story.append(
            _p(
                f"Status: {cc.overall_status.replace('_', ' ').title()} | "
                f"Date Match: {cc.temporal_match.title()} | Location Match: {cc.geographic_match.title()}",
                body_style,
            )
        )
        if cc.plain_english_explanation:
            story.append(_p(cc.plain_english_explanation, body_style))
        for r in cc.mismatch_reasons:
            story.append(_p(f"• Warning: {r}", body_style))
        for s in cc.supporting_checks:
            story.append(_p(f"• Verified: {s}", body_style))

    # Image Metadata & Forensics
    if investigation.image_metadata:
        m = investigation.image_metadata
        story.append(_p("Image File Details & Forensic Inspection", h2_style))
        story.append(
            _p(
                f"Camera Metadata Present: {'Yes' if m.exif_present else 'No (Stripped/Absent)'} | "
                f"Camera: {(m.camera_make or 'Unknown')} {(m.camera_model or '')} | "
                f"Software: {m.software_used or 'None detected'} | "
                f"Compression Residual (ELA): {m.ela_score if m.ela_score is not None else 'N/A'}/100",
                body_style,
            )
        )
        if m.forensic_notes:
            story.append(_p(m.forensic_notes, body_style))

    # Video / Audio Media Forensics
    if investigation.media_forensics:
        mf = investigation.media_forensics
        story.append(_p(f"{mf.media_kind.title()} Container & Signal Forensics", h2_style))
        story.append(
            _p(
                f"Format: {mf.container_format} | Codec: {mf.codec or 'Unknown'} | "
                f"Duration: {mf.duration_seconds or 'N/A'}s | Software: {mf.encoder_software or 'None detected'} | "
                f"Recorded: {mf.creation_time or 'Not recorded'}",
                body_style,
            )
        )
        if mf.forensic_summary:
            story.append(_p(mf.forensic_summary, body_style))
        if mf.transcript:
            story.append(_p(f"Audio Transcript: {mf.transcript[:1000]}", body_style))
        for anom in mf.anomalies:
            story.append(_p(f"• Finding: {anom}", body_style))

    if investigation.reverse_search_results:
        story.append(_p("Reverse Image & Online Source Checks", h2_style))
        for r in investigation.reverse_search_results:
            story.append(
                _p(
                    f"• [{r.provider}] {r.page_title or r.match_type} "
                    f"({r.source_url or 'No URL'}) — {r.context_notes or ''}",
                    body_style,
                )
            )

    if investigation.geolocation_result:
        g = investigation.geolocation_result
        story.append(_p("Geolocation Findings", h2_style))
        place = ", ".join(p for p in [g.possible_city, g.possible_region, g.possible_country] if p) or "Undetermined"
        story.append(
            _p(
                f"Estimated Location: {place} | Confidence: {g.confidence_level} | {g.reasoning or ''}",
                body_style,
            )
        )

    if investigation.ai_detection_results:
        story.append(_p("AI-Generated & Deepfake Detection Details", h2_style))
        for ai in investigation.ai_detection_results:
            prob_txt = f"{round(ai.probability_score * 100, 1)}%" if ai.probability_score is not None else "N/A"
            story.append(
                _p(
                    f"• {ai.provider} ({ai.model_name}): Result={ai.detection_label.replace('_', ' ').title()}, "
                    f"Likelihood={prob_txt}, Confidence={ai.confidence_level}. {ai.explanation or ''}",
                    body_style,
                )
            )

    if investigation.extracted_claims:
        story.append(_p("Extracted Factual Claims", h2_style))
        for c in investigation.extracted_claims:
            story.append(
                _p(
                    f"• [{c.verification_status.upper()}] ({c.claim_type}) {c.claim_text}",
                    body_style,
                )
            )

    if investigation.evidence_sources:
        story.append(_p("Reference Sources", h2_style))
        for s in investigation.evidence_sources:
            story.append(
                _p(f"• [{s.stance.upper()}] {s.title} — {s.url}", body_style)
            )

    story.append(Spacer(1, 14))
    story.append(
        _p(
            f"Generated by {FULL_PROJECT_TITLE}. "
            "Results assist human judgment and should be reviewed alongside trusted primary sources.",
            footer_style,
        )
    )

    doc.build(story)
    return buffer.getvalue()
