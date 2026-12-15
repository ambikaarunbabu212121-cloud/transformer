from io import BytesIO
from datetime import datetime
from pathlib import Path
import os

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from xml.sax.saxutils import escape

def _add_page_number(paragraph):
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar"); begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText"); instr.set(qn("xml:space"), "preserve"); instr.text = " PAGE "
    separate = OxmlElement("w:fldChar"); separate.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t"); text.text = "1"
    end = OxmlElement("w:fldChar"); end.set(qn("w:fldCharType"), "end")
    run._r.extend([begin, instr, separate, text, end])

def create_docx(content, title="Voice-to-Text Transcript", username="", created_at=None):
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Inches(.7); section.bottom_margin = Inches(.7)
    doc.styles["Normal"].font.name = "Aptos"
    doc.styles["Normal"].font.size = Pt(10)
    heading = doc.add_heading(title, 0)
    heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
    heading.runs[0].font.color.rgb = RGBColor(0, 125, 190)
    p = doc.add_paragraph(f"Prepared for: {username or 'User'} | Date: {created_at or datetime.now():%Y-%m-%d %H:%M}")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for line in (content or "").splitlines():
        doc.add_paragraph(line)
    _add_page_number(section.footer.paragraphs[0])
    buff = BytesIO(); doc.save(buff); return buff.getvalue()

def _timestamp(value):
    value = max(0, float(value or 0))
    h = int(value // 3600); m = int((value % 3600) // 60); s = value % 60
    return f"{h:02d}:{m:02d}:{s:05.2f}" if h else f"{m:02d}:{s:05.2f}"

def create_report_txt(report):
    lines = [
        "VOICE-TO-TEXT AGENT — TRANSCRIPTION REPORT",
        f"File name: {report.get('filename','')}",
        f"Report ID: {report.get('report_id','')}",
        f"Date: {report.get('created_at','')}",
        f"Duration: {_timestamp(report.get('duration',0))}",
        f"Detected language: {report.get('language','Unknown')}",
        f"Language confidence: {report.get('language_confidence') if report.get('language_confidence') is not None else 'Not supplied by engine'}",
        f"Engine: {report.get('engine','')}",
        f"Quality notes: {report.get('quality_notes','')}",
        "", "TIMESTAMPED TRANSCRIPT", ""
    ]
    segments = report.get("segments") or []
    if segments:
        for seg in segments:
            mark = " [REVIEW]" if seg.get("review_required") else ""
            estimated = " [estimated timing]" if seg.get("timestamp_estimated") else ""
            lines.append(f"[{_timestamp(seg.get('start'))} - {_timestamp(seg.get('end'))}]{mark}{estimated} {seg.get('text','')}")
            if seg.get("review_reason"): lines.append(f"  Review reason: {seg['review_reason']}")
    else:
        lines.append(report.get("text",""))
        lines.append("Note: Timestamped segments were not returned by the transcription engine.")
    lines += ["", "Speaker labels: Not provided by the selected transcription engine."]
    return "\n".join(lines)

def _register_unicode_font():
    candidates = [
        os.getenv("PDF_UNICODE_FONT", ""),
        r"C:\Windows\Fonts\Nirmala.ttf",
        r"C:\Windows\Fonts\NirmalaUI.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            try:
                if "VoiceAgentUnicode" not in pdfmetrics.getRegisteredFontNames():
                    pdfmetrics.registerFont(TTFont("VoiceAgentUnicode", candidate))
                return "VoiceAgentUnicode"
            except Exception:
                continue
    return "Helvetica"

def create_report_pdf(report):
    buff = BytesIO()
    font_name = _register_unicode_font()
    doc = SimpleDocTemplate(buff, pagesize=A4, rightMargin=18*mm, leftMargin=18*mm,
                            topMargin=16*mm, bottomMargin=16*mm, title="Transcription Report")
    styles = getSampleStyleSheet()
    styles["Title"].fontName = font_name
    styles["Heading2"].fontName = font_name
    styles["BodyText"].fontName = font_name
    styles.add(ParagraphStyle(name="SmallMeta", parent=styles["BodyText"], fontName=font_name, fontSize=8, leading=11, textColor=colors.HexColor("#425466")))
    styles.add(ParagraphStyle(name="Transcript", parent=styles["BodyText"], fontName=font_name, fontSize=9, leading=13, spaceAfter=5))
    story = [Paragraph("VOICE-TO-TEXT AGENT", styles["Title"]),
             Paragraph("Transcription Report", styles["Heading2"]), Spacer(1, 8)]
    meta = [
        ["File name", report.get("filename","")],
        ["Report ID", report.get("report_id","")],
        ["Date", report.get("created_at","")],
        ["Duration", _timestamp(report.get("duration",0))],
        ["Detected language", report.get("language","Unknown")],
        ["Language confidence", str(report.get("language_confidence") if report.get("language_confidence") is not None else "Not supplied by engine")],
        ["Processing engine", report.get("engine","")],
        ["Quality notes", report.get("quality_notes","")],
    ]
    table = Table([[Paragraph(f"<b>{escape(str(a))}</b>", styles["SmallMeta"]),
                    Paragraph(escape(str(b)), styles["SmallMeta"])] for a,b in meta], colWidths=[42*mm, 125*mm])
    table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),colors.HexColor("#EEF5FA")),
                               ("GRID",(0,0),(-1,-1),.35,colors.HexColor("#CBD8E2")),
                               ("VALIGN",(0,0),(-1,-1),"TOP"),("PADDING",(0,0),(-1,-1),6)]))
    story += [table, Spacer(1, 12), Paragraph("Timestamped transcript", styles["Heading2"])]
    segments = report.get("segments") or []
    if segments:
        for seg in segments:
            flag = " <b>[REVIEW]</b>" if seg.get("review_required") else ""
            timing_note = " <i>[estimated timing]</i>" if seg.get("timestamp_estimated") else ""
            line = f"[{_timestamp(seg.get('start'))}–{_timestamp(seg.get('end'))}]{flag}{timing_note} {escape(str(seg.get('text','')))}"
            block = [Paragraph(line, styles["Transcript"])]
            if seg.get("review_reason"):
                block.append(Paragraph("Review reason: " + escape(str(seg["review_reason"])), styles["SmallMeta"]))
            story.append(KeepTogether(block))
    else:
        story.append(Paragraph(escape(report.get("text","")), styles["Transcript"]))
        story.append(Paragraph("Timestamped segments were not returned by the engine.", styles["SmallMeta"]))
    story += [Spacer(1, 10), Paragraph("Speaker labels: Not provided by the selected transcription engine.", styles["SmallMeta"]),
              Paragraph("Review flags are indicators for manual checking, not calibrated accuracy probabilities.", styles["SmallMeta"])]
    doc.build(story)
    return buff.getvalue()
