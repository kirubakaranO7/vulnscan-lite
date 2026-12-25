from datetime import datetime
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer


def make_pdf(scan):
    """Create a PDF summary of one finished scan and return it as bytes."""
    report = scan["report"]
    styles = getSampleStyleSheet()
    story = [
        Paragraph("VulnScan Lite - Security Report", styles["Title"]),
        Paragraph(f"Website: {escape(scan['website'])}", styles["Normal"]),
        Paragraph(f"Downloaded: {datetime.now():%d %B %Y, %H:%M}", styles["Normal"]),
        Spacer(1, 12),
    ]
    if "error" in report:
        story.append(Paragraph(escape(report["error"]), styles["Normal"]))
    else:
        story.append(Paragraph(f"Grade: {report['grade']} ({report['score']}/100)", styles["Heading1"]))
        for passed, title in [(True, "Passed Checks"), (False, "Failed Checks")]:
            rows = [c for c in report["checks"] if c["passed"] == passed]
            story.append(Paragraph(f"{title} ({len(rows)})", styles["Heading2"]))
            for check in rows:
                story.append(Paragraph(escape(check["name"]), styles["Heading4"]))
                if check["fix"]:
                    story.append(Paragraph("How to fix: " + escape(check["fix"]), styles["Normal"]))
    story += [Spacer(1, 18), Paragraph("Passive analysis only. Only scan websites you own.", styles["Italic"])]

    output = BytesIO()
    SimpleDocTemplate(output, title="VulnScan Lite Report").build(story)
    return output.getvalue()
