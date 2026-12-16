from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor

presentation_path = "Loan_Application_Presentation.pptx"
updated_presentation_path = "Loan_Application_Presentation_Updated.pptx"
presentation = Presentation(presentation_path)

# Keep existing shapes and formatting; only extend the existing text runs.
slide1 = presentation.slides[0]
slide1.shapes[1].text_frame.paragraphs[0].runs[0].text = (
    "Powered by AI-Driven Underwriting, Gemini & MCP Integration"
)

slide2 = presentation.slides[1]
slide2.shapes[27].text_frame.paragraphs[0].runs[0].text = (
    "Live application, applicant, dashboard, and policy data in one assistant "
    "through MCP tools."
)
slide2.shapes[31].text_frame.paragraphs[0].runs[0].text = (
    "Differentiator: one connected journey from application intake to explainable, "
    "risk-aware decisions with MCP-enabled operations."
)

slide3 = presentation.slides[2]
slide3.shapes[5].text_frame.text = (
    "• FastAPI + SQLAlchemy\n"
    "• Google Gemini AI\n"
    "• Multi-Agent Engine\n"
    "• Advanced Risk Scoring\n"
    "• RAG Chatbot\n"
    "• MCP Server & Tool Layer"
)

slide4 = presentation.slides[3]
slide4.shapes[4].text_frame.paragraphs[0].runs[0].text = (
    "AI reviews applicant and loan data to support faster lending decisions."
)
slide4.shapes[7].text_frame.paragraphs[0].runs[0].text = (
    "Checks EMI and income to see whether the applicant can repay the loan."
)
slide4.shapes[10].text_frame.paragraphs[0].runs[0].text = (
    "Identifies repayment and compliance risks before loan approval."
)
slide4.shapes[13].text_frame.paragraphs[0].runs[0].text = (
    "Uses Gemini to find accurate answers from the loan policy manual."
)

# Keep MCP separate from the RAG card in a dedicated callout below the cards.
for shape in list(slide4.shapes):
    if hasattr(shape, "text") and shape.text.strip().startswith("MCP Operations"):
        shape._element.getparent().remove(shape._element)

mcp_callout = slide4.shapes.add_shape(
    MSO_SHAPE.ROUNDED_RECTANGLE,
    Inches(0.8), Inches(6.55), Inches(8.4), Inches(0.62),
)
mcp_callout.fill.solid()
mcp_callout.fill.fore_color.rgb = RGBColor(235, 247, 239)
mcp_callout.line.color.rgb = RGBColor(67, 160, 71)
mcp_callout.line.width = Pt(1.25)
mcp_text = mcp_callout.text_frame
mcp_text.clear()
mcp_text.word_wrap = True
mcp_text.margin_left = Inches(0.18)
mcp_text.margin_right = Inches(0.18)
mcp_text.margin_top = Inches(0.08)
mcp_text.margin_bottom = Inches(0.05)
mcp_paragraph = mcp_text.paragraphs[0]
mcp_paragraph.text = (
    "MCP Operations: Secure tools for checking applications, viewing dashboards, "
    "updating statuses, and managing documents."
)
mcp_paragraph.font.size = Pt(11)
mcp_paragraph.font.color.rgb = RGBColor(31, 78, 36)

slide5 = presentation.slides[4]
slide5.shapes[3].text_frame.paragraphs[-1].runs[0].text += "\n✓ MCP Chat & Tool Operations Active"

presentation.save(presentation_path)
presentation.save(updated_presentation_path)
print("Updated presentations saved.")
