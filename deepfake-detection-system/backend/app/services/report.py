"""
PDF Forensic Report Generator (ReportLab) for DeepShield.

Generates a structured, downloadable PDF report containing:
- Title & simulation/heuristic disclosure banner
- Job metadata, overall verdict, risk score (0-100), risk level, and confidence
- Fusion component breakdown table (weights & scores)
- Per-model detection findings (Visual/Image, Temporal/Video, Audio)
- Temporal anomaly timeline table (when present)
- Digital forensics indicators & XAI explanation
- Embedded visual evidence images (Grad-CAM overlays, peak anomaly frame, spectrogram)
Cached on disk under `{STORAGE}/{jobId}/report_{jobId}.pdf`.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, List

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image as RLImage,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.services.storage import get_job_dir

logger = logging.getLogger(__name__)


def generate_pdf_report(job_id: str, result_data: Dict[str, Any], force_rebuild: bool = False) -> Path:
    """
    Generate (or return cached) PDF report for a completed analysis job.
    """
    job_dir = get_job_dir(job_id)
    job_dir.mkdir(parents=True, exist_ok=True)
    report_path = job_dir / f"report_{job_id}.pdf"

    if report_path.exists() and report_path.stat().st_size > 100 and not force_rebuild:
        return report_path

    doc = SimpleDocTemplate(
        str(report_path),
        pagesize=A4,
        leftMargin=0.6 * inch,
        rightMargin=0.6 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
        title=f"DeepShield Forensic Report - {job_id}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "DS_Title",
        parent=styles["Heading1"],
        fontSize=18,
        leading=22,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=6,
    )
    subtitle_style = ParagraphStyle(
        "DS_Subtitle",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor("#475569"),
        spaceAfter=12,
    )
    h2_style = ParagraphStyle(
        "DS_H2",
        parent=styles["Heading2"],
        fontSize=13,
        leading=16,
        textColor=colors.HexColor("#1E293B"),
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "DS_Body",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor("#1E293B"),
        spaceAfter=6,
    )
    notice_style = ParagraphStyle(
        "DS_Notice",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor("#92400E"),
        backColor=colors.HexColor("#FEF3C7"),
        borderPadding=6,
        spaceAfter=12,
    )

    story: List[Any] = []

    # Header
    story.append(Paragraph("DeepShield Multimodal Deepfake & Media Forensics Report", title_style))
    story.append(
        Paragraph(
            f"Job ID: <b>{result_data.get('jobId', job_id)}</b> &nbsp;|&nbsp; "
            f"Media Type: <b>{str(result_data.get('mediaType', '')).upper()}</b> &nbsp;|&nbsp; "
            f"File: <b>{result_data.get('filename', 'N/A')}</b>",
            subtitle_style,
        )
    )

    if result_data.get("simulated", True):
        story.append(
            Paragraph(
                "<b>SIMULATION & HEURISTIC DISCLOSURE:</b> This analysis was generated with "
                "simulated detector outputs (MockDetector) and heuristic forensic checks for "
                "development and integration verification. Do not treat as certified legal evidence.",
                notice_style,
            )
        )

    # Executive Summary Table
    verdict = result_data.get("verdict", "N/A")
    risk_score = result_data.get("riskScore", 0)
    risk_level = result_data.get("riskLevel", "N/A")
    confidence = float(result_data.get("confidence", 0.0)) * 100.0

    summary_rows = [
        ["Overall Verdict", "Risk Score (0-100)", "Risk Level", "Confidence"],
        [str(verdict), f"{risk_score} / 100", str(risk_level), f"{confidence:.1f}%"],
    ]
    summary_table = Table(summary_rows, colWidths=[1.7 * inch, 1.7 * inch, 1.7 * inch, 1.7 * inch])
    verdict_bg = colors.HexColor("#FEE2E2") if verdict == "Deepfake" else colors.HexColor("#DCFCE7")
    summary_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("BACKGROUND", (0, 1), (-1, 1), verdict_bg),
                ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
            ]
        )
    )
    story.append(summary_table)
    story.append(Spacer(1, 8))
    story.append(Paragraph(f"<b>Summary:</b> {result_data.get('summary', '')}", body_style))

    # Fusion Breakdown
    fusion = result_data.get("fusion", {})
    comp_scores = fusion.get("componentScores", {})
    weights_used = fusion.get("weightsUsed", {})
    if comp_scores:
        story.append(Paragraph("1. Multimodal Fusion Breakdown", h2_style))
        fusion_rows = [["Component / Modality", "Normalized Weight", "Component Score (0-1)", "Weighted Contribution"]]
        for comp_name, c_score in comp_scores.items():
            w = float(weights_used.get(comp_name, 0.0))
            s = float(c_score)
            fusion_rows.append(
                [
                    comp_name.capitalize(),
                    f"{w:.2f}",
                    f"{s:.3f}",
                    f"{(w * s):.3f}",
                ]
            )
        ftable = Table(fusion_rows, colWidths=[2.0 * inch, 1.6 * inch, 1.6 * inch, 1.6 * inch])
        ftable.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E293B")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(ftable)

    # Per-Model Results
    story.append(Paragraph("2. AI Detection Model Results", h2_style))
    model_outputs = result_data.get("modelOutputs", {})
    for mod_key, mod_val in model_outputs.items():
        if not isinstance(mod_val, dict):
            continue
        m_name = mod_val.get("modelName", mod_key)
        m_prob = float(mod_val.get("overallFakeProb", 0.0))
        m_verdict = mod_val.get("verdict", "N/A")
        m_time = mod_val.get("inferenceTimeMs", 0)
        story.append(
            Paragraph(
                f"• <b>{mod_key.upper()} ({m_name})</b>: Fake Probability = <b>{m_prob:.2f}</b>, "
                f"Verdict = <b>{m_verdict}</b>, Inference = {m_time} ms",
                body_style,
            )
        )

    # Anomaly Timeline
    anomalies = result_data.get("anomalyTimestamps", [])
    if anomalies:
        story.append(Paragraph("3. Temporal Anomaly Timeline", h2_style))
        anom_rows = [["Start (sec)", "End (sec)", "Peak Fake Prob", "Dominant Artifact"]]
        for a in anomalies:
            anom_rows.append(
                [
                    f"{float(a.get('startSec', 0.0)):.2f}s",
                    f"{float(a.get('endSec', 0.0)):.2f}s",
                    f"{float(a.get('peakFakeProb', 0.0)):.2f}",
                    str(a.get("dominantArtifact", "N/A")),
                ]
            )
        atable = Table(anom_rows, colWidths=[1.4 * inch, 1.4 * inch, 1.6 * inch, 2.4 * inch])
        atable.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#334155")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(atable)

    # Forensics & XAI
    story.append(Paragraph("4. Explainable AI (XAI) & Digital Forensics", h2_style))
    xai = result_data.get("xai", {})
    story.append(
        Paragraph(
            f"<b>XAI Explanation ({xai.get('source', 'local')}):</b> {xai.get('explanation', 'N/A')}",
            body_style,
        )
    )

    forensics = result_data.get("forensics", {})
    indicators = forensics.get("indicators", [])
    if indicators:
        ind_rows = [["Forensic Indicator", "Score (0-1)", "Notes"]]
        for ind in indicators:
            ind_rows.append(
                [
                    str(ind.get("type", "")),
                    f"{float(ind.get('score', 0.0)):.2f}",
                    str(ind.get("detail", ""))[:85],
                ]
            )
        itable = Table(ind_rows, colWidths=[2.0 * inch, 1.0 * inch, 3.8 * inch])
        itable.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#334155")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(itable)

    # Embedded Evidence Images
    evidence_dir = job_dir / "evidence"
    evidence_list = result_data.get("evidence", [])
    if evidence_list and evidence_dir.exists():
        story.append(Paragraph("5. Visual & Acoustic Evidence Artifacts", h2_style))
        for ev in evidence_list:
            fname = ev.get("filename")
            if not fname:
                continue
            img_path = (evidence_dir / fname).resolve()
            if img_path.exists() and img_path.is_file():
                try:
                    story.append(
                        Paragraph(f"<b>{ev.get('name', fname)}</b> ({fname})", body_style)
                    )
                    rl_img = RLImage(str(img_path), width=3.8 * inch, height=2.1 * inch, kind="proportional")
                    story.append(rl_img)
                    story.append(Spacer(1, 8))
                except Exception as exc:
                    logger.warning("Could not embed evidence image %s in PDF: %s", img_path, exc)

    doc.build(story)
    return report_path
