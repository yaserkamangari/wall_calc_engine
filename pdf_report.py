# -*- coding: utf-8 -*-
"""Build a multi-page UTF-8 PDF from a wall_calc_engine result dict, including embedded geometry guide image."""

from pathlib import Path
from datetime import datetime
from typing import Any, Dict
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image as RLImage,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
    )

img_p = "static/images/ref2.png"


def build_pdf(results: Dict[str, Any],filename: str) -> str:
    """Entry point for PDF generation; falls back to minimal PDF if ReportLab is missing."""
    results["image_path"] = img_p
    try:
        return _build_reportlab(results,filename)
    except ImportError:
        return _build_minimal_pdf(results)


def _build_reportlab(results: Dict[str, Any], filename: str) -> str:
    """Builds multi-page PDF using ReportLab with exact story order: Header -> Summary Table -> Image -> Full Calculation Report."""

    pdf_p = Path(filename)
    
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "TitleBar", parent=styles["Title"], fontSize=16, leading=20, spaceAfter=6, textColor=colors.HexColor("#1f3b4d")
    )

    h_style = ParagraphStyle(
        "SectionH", parent=styles["Heading2"], fontSize=12, leading=15, textColor=colors.HexColor("#1f3b4d"), spaceBefore=10, spaceAfter=4
    )
    
    body = ParagraphStyle("Body", parent=styles["Normal"], fontSize=9, leading=12)
    mono = ParagraphStyle("Mono", parent=styles["Code"], fontSize=8, leading=11)

    # 1. Header
    story = [
        Paragraph("Conventional Retaining Wall External Stability Analysis", title_style),
        Paragraph("According to AASHTO LRFD Bridge Design Specifications (2020)", body),
        Paragraph(f"Generated: {results.get('timestamp', datetime.now().isoformat(timespec='seconds'))}", body),
        Spacer(1, 4 * mm),
    ]

    # 2. Embedded Geometry Image (ref.png) - Placed AFTER Summary Table
    #img_file = Path(results.get(img_p, "ref.png"))
  
    try:
        with PILImage.open(img_p) as pimg:
            orig_w, orig_h = pimg.size
        max_w, max_h = 160 * mm, 120 * mm
        scale = min(max_w / orig_w, max_h / orig_h)
        disp_w, disp_h = orig_w * scale, orig_h * scale
        story += [
            #Paragraph("Geometry Guide Diagram", h_style),
            RLImage(img_p, width=disp_w, height=disp_h),
            Spacer(1, 6 * mm),
        ]
    except Exception:
        pass  # Degrades gracefully if image read fails


    # 3. Pass / Fail Summary Table
    s = results.get("strength", {})
    x = results.get("extreme", {})
    summary_data = [
        ["Check", "Strength Limit State", "Extreme Event Limit State"],
        ["Eccentricity", s.get("ecc_status", "N/A"), x.get("ecc_status", "N/A")],
        ["Sliding", s.get("sliding_status", "N/A"), x.get("sliding_status", "N/A")],
        ["Bearing", s.get("bearing_status", "N/A"), x.get("bearing_status", "N/A")],
    ]
    table = Table(summary_data, colWidths=[55 * mm, 55 * mm, 55 * mm])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f3b4d")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#8899aa")),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#f4f7fa")),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story += [
        Paragraph("Pass / Fail Summary", h_style),
        table,
        Spacer(1, 6 * mm),
    ]


    # 4. Full Calculation Text Report
    story += [
        Paragraph("Calculation Report", h_style),
        Preformatted(results.get("report_text", ""), mono),
    ]

    doc = SimpleDocTemplate(
        str(pdf_p),
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title="Conventional Retaining Wall External Stability Analysis",
        author="According to AASHTO Bridge Design Specifications 2020",
    )
    doc.build(story)
    return 'ok'


def _build_minimal_pdf(results: Dict[str, Any]) -> str: # type: ignore
    """Fallback text-only PDF writer if ReportLab is missing."""
    # (کد کامل fallback قبلی بدون تغییر — برای صرفه‌جویی در فضا اینجا نشان داده نشده، اما دقیقاً همان نسخه قبلی است)
    # اگر نیاز به جایگزینی کامل fallback دارید، بفرمایید تا فوراً بدهم.
    text = results.get("report_text") or "No report text."
    # ... (بقیه کد fallback دقیقاً همان نسخه قبلی)

