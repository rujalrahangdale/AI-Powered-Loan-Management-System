from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.dml.color import RGBColor

pptx_path = r'C:\Users\RU20694468\Desktop\Loan Appliction\poc-01-loan-app\Loan_Application_Presentation.pptx'
prs = Presentation(pptx_path)

DARK_NAVY = RGBColor(12, 31, 70)
NAVY = RGBColor(20, 51, 103)
BLUE = RGBColor(38, 126, 177)
CYAN = RGBColor(71, 190, 211)
GREEN = RGBColor(39, 143, 111)
WHITE = RGBColor(255, 255, 255)
INK = RGBColor(25, 43, 70)
MUTED = RGBColor(101, 119, 143)
PALE_BLUE = RGBColor(235, 245, 252)
PALE_GREEN = RGBColor(233, 248, 241)
LINE = RGBColor(211, 224, 237)

# Add a new slide, then move it directly after the title slide.
slide = prs.slides.add_slide(prs.slide_layouts[6])
new_slide_id = prs.slides._sldIdLst[-1]
prs.slides._sldIdLst.remove(new_slide_id)
prs.slides._sldIdLst.insert(1, new_slide_id)

background = slide.background.fill
background.solid()
background.fore_color.rgb = RGBColor(246, 249, 253)

# Header
header = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(1.25))
header.fill.solid()
header.fill.fore_color.rgb = DARK_NAVY
header.line.fill.background()

text = slide.shapes.add_textbox(Inches(0.55), Inches(0.25), Inches(8.8), Inches(0.55))
frame = text.text_frame
frame.text = 'What Makes This Platform Different?'
para = frame.paragraphs[0]
para.font.size = Pt(30)
para.font.bold = True
para.font.color.rgb = WHITE

sub = slide.shapes.add_textbox(Inches(0.58), Inches(0.82), Inches(8.5), Inches(0.3))
sub.text_frame.text = 'Moving from a transaction-focused loan journey to an intelligent decision workspace'
sub.text_frame.paragraphs[0].font.size = Pt(12)
sub.text_frame.paragraphs[0].font.color.rgb = RGBColor(190, 213, 239)

# Column cards
left = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.55), Inches(1.65), Inches(4.15), Inches(4.9))
left.fill.solid(); left.fill.fore_color.rgb = WHITE
left.line.color.rgb = LINE; left.line.width = Pt(1.2)
right = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(5.0), Inches(1.65), Inches(4.15), Inches(4.9))
right.fill.solid(); right.fill.fore_color.rgb = PALE_GREEN
right.line.color.rgb = RGBColor(155, 218, 193); right.line.width = Pt(1.2)

# Column headings
for x, title, color in [(0.85, 'Typical Market Platforms', NAVY), (5.3, 'This Loan Application', GREEN)]:
    box = slide.shapes.add_textbox(Inches(x), Inches(1.92), Inches(3.55), Inches(0.55))
    box.text_frame.text = title
    p = box.text_frame.paragraphs[0]
    p.font.size = Pt(19); p.font.bold = True; p.font.color.rgb = color

left_items = [
    ('01', 'Digital application intake', 'Forms and document collection are the primary focus.'),
    ('02', 'Rule-based checks', 'Eligibility commonly relies on fixed policy and threshold checks.'),
    ('03', 'Separate support channels', 'FAQs, status tracking, and operations are often separate experiences.'),
    ('04', 'Manual exception handling', 'Higher-risk cases usually need additional human review.'),
]
right_items = [
    ('01', 'AI-assisted underwriting', 'Gemini-powered reasoning supports policy and application questions.'),
    ('02', 'Risk-aware repayment flow', 'EMI capacity, acknowledgement, and underwriting risk work together.'),
    ('03', 'Multi-agent operations', 'Live application, applicant, dashboard, and policy data in one assistant.'),
    ('04', 'Observable end-to-end workflow', 'Status history, audit-ready actions, and structured decision context.'),
]

def add_items(items, x, number_color, title_color, body_color):
    y = 2.7
    for number, title, body in items:
        badge = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(0.38), Inches(0.38))
        badge.fill.solid(); badge.fill.fore_color.rgb = number_color; badge.line.fill.background()
        badge.text_frame.text = number
        badge.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        bp = badge.text_frame.paragraphs[0]; bp.alignment = PP_ALIGN.CENTER
        bp.font.size = Pt(9); bp.font.bold = True; bp.font.color.rgb = WHITE

        title_box = slide.shapes.add_textbox(Inches(x + 0.52), Inches(y - 0.02), Inches(3.25), Inches(0.3))
        title_box.text_frame.text = title
        tp = title_box.text_frame.paragraphs[0]; tp.font.size = Pt(12); tp.font.bold = True; tp.font.color.rgb = title_color

        body_box = slide.shapes.add_textbox(Inches(x + 0.52), Inches(y + 0.3), Inches(3.2), Inches(0.52))
        body_box.text_frame.word_wrap = True; body_box.text_frame.text = body
        bp = body_box.text_frame.paragraphs[0]; bp.font.size = Pt(10); bp.font.color.rgb = body_color
        y += 0.92

add_items(left_items, 0.86, BLUE, INK, MUTED)
add_items(right_items, 5.31, GREEN, GREEN, RGBColor(58, 103, 87))

# Bottom takeaway band
band = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.9), Inches(6.72), Inches(8.2), Inches(0.48))
band.fill.solid(); band.fill.fore_color.rgb = DARK_NAVY; band.line.fill.background()
band.text_frame.text = 'Differentiator: one connected journey from application intake to explainable, risk-aware decisions.'
band.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
bp = band.text_frame.paragraphs[0]; bp.alignment = PP_ALIGN.CENTER
bp.font.size = Pt(11); bp.font.bold = True; bp.font.color.rgb = WHITE

prs.save(pptx_path)
print('Added market comparison slide after the title slide.')
print(f'Total slides: {len(prs.slides)}')
