"""PDF and Excel report export service for organization and project technical debt analytics."""

import io
from typing import Any, Dict, List

from openpyxl import Workbook
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas


def generate_pdf_report(title: str, summary: Dict[str, Any], items: List[Dict[str, Any]]) -> bytes:
    """Generate a corporate PDF technical debt report."""
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=letter)
    width, height = letter
    y = height - 50

    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, y, title)
    y -= 24

    c.setFont("Helvetica", 10)
    for key, val in summary.items():
        c.drawString(50, y, f"{key}: {val}")
        y -= 16

    y -= 10
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, y, "Top Technical Debt Items")
    y -= 18

    c.setFont("Helvetica", 9)
    for item in items[:25]:
        if y < 60:
            c.showPage()
            y = height - 50
            c.setFont("Helvetica", 9)
        line = f"[{item.get('severity', 'N/A')}] {item.get('function_name', '')} ({item.get('file_path', '')}) - Score: {item.get('priority_score', 0)}"
        c.drawString(50, y, line[:100])
        y -= 14

    c.save()
    return buf.getvalue()


def generate_excel_report(title: str, summary: Dict[str, Any], items: List[Dict[str, Any]]) -> bytes:
    """Generate a multi-sheet Excel (.xlsx) technical debt report."""
    wb = Workbook()
    ws_summary = wb.active
    ws_summary.title = "Summary"
    ws_summary.append(["Report", title])
    for key, val in summary.items():
        ws_summary.append([str(key), str(val)])

    ws_items = wb.create_sheet("Technical Debt Items")
    ws_items.append(["Severity", "Priority Score", "File Path", "Function", "Type", "CC", "LOC"])
    for item in items:
        ws_items.append(
            [
                item.get("severity", ""),
                item.get("priority_score", 0),
                item.get("file_path", ""),
                item.get("function_name", ""),
                item.get("debt_type", ""),
                item.get("cyclomatic_complexity", 0),
                item.get("lines_of_code", 0),
            ]
        )

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
