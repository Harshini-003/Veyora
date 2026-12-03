"""Report rendering without interpreting user-provided values as markup."""
import io
from xml.sax.saxutils import escape


def pdf(records, dataset, version, kind):
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, Spacer, TableStyle
    from datetime import UTC, datetime

    stream = io.BytesIO()
    document = SimpleDocTemplate(stream, title=f"VEYORA {kind} report")
    styles = getSampleStyleSheet()
    story = [
        Paragraph(f"VEYORA · {escape(kind.title())}", styles["Title"]),
        Paragraph(f"Dataset {escape(dataset)} · version {escape(version)}", styles["BodyText"]),
        Paragraph(f"Generated {datetime.now(UTC).isoformat(timespec='seconds')}", styles["BodyText"]),
        Spacer(1, 16),
    ]
    notes = {
        "demand": "Observed daily positive units, excluding returns.",
        "inventory": "Rules-based estimates from trailing recorded sales, stock snapshots and constant lead times.",
        "cleaned": "Normalized rows after the approved cleaning rules.",
    }
    story.extend([Paragraph(notes[kind], styles["BodyText"]), Spacer(1, 12)])
    if records:
        keys = list(records[0])
        columns = [Paragraph(escape(key.replace("_", " ")), styles["BodyText"]) for key in keys]
        cells = [[Paragraph(escape(str(row[key])[:240]), styles["BodyText"]) for key in keys]
                 for row in records[:500]]
        table = LongTable([columns, *cells], colWidths=[document.width / len(keys)] * len(keys), repeatRows=1)
        table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e6c58c")),
                                   ("LINEBELOW", (0, 0), (-1, -1), .3, colors.HexColor("#d8d3c5")),
                                   ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        story.append(table)
        if len(records) > 500:
            story.append(Paragraph("The PDF includes the first 500 rows. Use CSV or Excel for the full export.", styles["BodyText"]))
    else:
        story.append(Paragraph("No applicable rows.", styles["BodyText"]))
    document.build(story)
    return stream.getvalue()
