import html
import os
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from database import load_all_detections


def _paragraph_text(value):
    if value is None:
        return "—"
    return html.escape(str(value))


def generate_pdf_report(output_filename="outputs/inspection_report.pdf"):
    """Generates an executive PDF inspection report from the SQLite database."""
    output_directory = os.path.dirname(output_filename)
    if output_directory:
        os.makedirs(output_directory, exist_ok=True)

    df = load_all_detections()
    document = SimpleDocTemplate(
        output_filename,
        pagesize=letter,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36,
        title="MARG KAVACH Inspection Report",
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "MARGKavachTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=20,
        leading=24,
        textColor=colors.HexColor("#1B365D"),
        spaceAfter=6,
    )
    subtitle_style = ParagraphStyle(
        "MARGKavachSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10,
        leading=13,
        textColor=colors.HexColor("#555555"),
        spaceAfter=15,
    )
    section_style = ParagraphStyle(
        "MARGKavachSection",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=14,
        leading=18,
        textColor=colors.HexColor("#1B365D"),
        spaceBefore=12,
        spaceAfter=8,
    )
    body_style = ParagraphStyle(
        "MARGKavachBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#333333"),
    )
    table_header_style = ParagraphStyle(
        "MARGKavachTableHeader",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=9,
        leading=11,
        textColor=colors.white,
    )

    story = [
        Paragraph(
            "MARG KAVACH: Road Condition &amp; Hazard Inspection Report",
            title_style,
        ),
        Paragraph(
            "Generated on: "
            f"{datetime.now().strftime('%B %d, %Y - %H:%M:%S')} "
            "| Standard: IRC:82-2023 Specifications",
            subtitle_style,
        ),
    ]

    if df.empty:
        story.append(
            Paragraph(
                "No defect records found in the database. "
                "Run an inspection to populate records.",
                body_style,
            )
        )
    else:
        priorities = df["priority"].fillna("").astype(str)
        priority_counts = {
            code: int(priorities.str.contains(code, regex=False).sum())
            for code in ("P0", "P1", "P2", "P3")
        }
        summary_labels = [
            "Total Defects Logged",
            "P0 (Urgent)",
            "P1 (High)",
            "P2 (Medium)",
            "P3 (Low/Monitor)",
        ]
        summary_values = [
            str(len(df)),
            str(priority_counts["P0"]),
            str(priority_counts["P1"]),
            str(priority_counts["P2"]),
            str(priority_counts["P3"]),
        ]
        summary_table = Table(
            [
                [
                    Paragraph(label, table_header_style)
                    for label in summary_labels
                ],
                [
                    Paragraph(value, body_style)
                    for value in summary_values
                ],
            ],
            colWidths=[108, 108, 108, 108, 108],
        )
        summary_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1B365D")),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CCCCCC")),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.extend(
            [
                Paragraph("Executive Metrics Summary", section_style),
                summary_table,
                Spacer(1, 15),
                Paragraph("Detailed Defect Log", section_style),
            ]
        )

        headers = [
            "ID",
            "Timestamp",
            "Road Name",
            "Road Category",
            "Priority",
            "Status",
        ]
        table_rows = [
            [Paragraph(header, table_header_style) for header in headers]
        ]
        for _, row in df.head(30).iterrows():
            table_rows.append(
                [
                    Paragraph(_paragraph_text(row["id"]), body_style),
                    Paragraph(
                        _paragraph_text(row["timestamp"])[:16],
                        body_style,
                    ),
                    Paragraph(_paragraph_text(row["road_name"]), body_style),
                    Paragraph(
                        _paragraph_text(row["road_category"]),
                        body_style,
                    ),
                    Paragraph(_paragraph_text(row["priority"]), body_style),
                    Paragraph(_paragraph_text(row["status"]), body_style),
                ]
            )

        detail_table = Table(
            table_rows,
            colWidths=[35, 100, 110, 105, 100, 90],
            repeatRows=1,
        )
        detail_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1B365D")),
                    (
                        "ROWBACKGROUNDS",
                        (0, 1),
                        (-1, -1),
                        [colors.white, colors.HexColor("#F4F7FA")],
                    ),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#DDDDDD")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(detail_table)

    document.build(story)
    return output_filename


if __name__ == "__main__":
    print(f"Generated report: {generate_pdf_report()}")