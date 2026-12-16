from pptx import Presentation
from pptx.util import Pt, Inches
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.dml.color import RGBColor

# Load the presentation
pptx_path = r'C:\Users\RU20694468\Desktop\Loan Appliction\poc-01-loan-app\Loan_Application_Presentation.pptx'
prs = Presentation(pptx_path)

# Define color palette
DARK_BLUE = RGBColor(0, 51, 102)  # #003366
ACCENT_BLUE = RGBColor(0, 102, 204)  # #0066CC
LIGHT_BLUE = RGBColor(230, 240, 250)  # #E6F0FA
WHITE = RGBColor(255, 255, 255)
DARK_TEXT = RGBColor(30, 30, 30)
ACCENT_GREEN = RGBColor(76, 175, 80)  # Green accent

# Slide 1: Enhanced Title Slide
slide1 = prs.slides[0]
# Clear existing shapes except background
for shape in list(slide1.shapes):
    if hasattr(shape, "text"):
        sp = shape.element
        sp.getparent().remove(sp)

# Set background to gradient-like effect with dark blue
background = slide1.background
fill = background.fill
fill.solid()
fill.fore_color.rgb = DARK_BLUE

# Add title
title_box = slide1.shapes.add_textbox(Inches(0.5), Inches(2.5), Inches(9), Inches(1.5))
title_frame = title_box.text_frame
title_frame.text = "Intelligent Loan Application Platform"
title_frame.word_wrap = True
title_frame.vertical_anchor = MSO_ANCHOR.MIDDLE

title_paragraph = title_frame.paragraphs[0]
title_paragraph.alignment = PP_ALIGN.CENTER
title_paragraph.font.size = Pt(60)
title_paragraph.font.bold = True
title_paragraph.font.color.rgb = WHITE

# Add subtitle
subtitle_box = slide1.shapes.add_textbox(Inches(0.5), Inches(4.2), Inches(9), Inches(1.5))
subtitle_frame = subtitle_box.text_frame
subtitle_frame.text = "Powered by AI-Driven Underwriting & Gemini Integration\nEnd-to-End Loan Management System"
subtitle_frame.word_wrap = True

for paragraph in subtitle_frame.paragraphs:
    paragraph.alignment = PP_ALIGN.CENTER
    paragraph.font.size = Pt(24)
    paragraph.font.color.rgb = RGBColor(200, 220, 240)
    paragraph.space_before = Pt(6)
    paragraph.space_after = Pt(6)

# Add decorative line
line = slide1.shapes.add_shape(1, Inches(2), Inches(4), Inches(6), Inches(0))
line.line.color.rgb = ACCENT_BLUE
line.line.width = Pt(3)

# Slide 2: Architecture (Two columns)
slide2 = prs.slides[1]
background2 = slide2.background
fill2 = background2.fill
fill2.solid()
fill2.fore_color.rgb = RGBColor(240, 245, 250)

# Remove old content
for shape in list(slide2.shapes):
    if hasattr(shape, "text") and shape.text:
        sp = shape.element
        sp.getparent().remove(sp)

# Add title
title2_box = slide2.shapes.add_textbox(Inches(0.5), Inches(0.4), Inches(9), Inches(0.8))
title2_frame = title2_box.text_frame
title2_frame.text = "Architecture & Technology Stack"
title2_paragraph = title2_frame.paragraphs[0]
title2_paragraph.font.size = Pt(44)
title2_paragraph.font.bold = True
title2_paragraph.font.color.rgb = DARK_BLUE

# Add decorative line under title
line2 = slide2.shapes.add_shape(1, Inches(0.5), Inches(1.3), Inches(2.5), Inches(0))
line2.line.color.rgb = ACCENT_GREEN
line2.line.width = Pt(4)

# Left column - Frontend
left_title = slide2.shapes.add_textbox(Inches(0.5), Inches(1.6), Inches(4.2), Inches(0.5))
left_title_frame = left_title.text_frame
left_title_frame.text = "🎨 Frontend"
left_title.text_frame.paragraphs[0].font.size = Pt(24)
left_title.text_frame.paragraphs[0].font.bold = True
left_title.text_frame.paragraphs[0].font.color.rgb = ACCENT_BLUE

left_content = slide2.shapes.add_textbox(Inches(0.5), Inches(2.2), Inches(4.2), Inches(3.5))
left_frame = left_content.text_frame
left_frame.word_wrap = True
left_frame.text = "• React + Vite 5.4.21\n• Real-time EMI Calculator\n• Multi-step Form\n• Responsive UI\n• Policy Search Integration"

for paragraph in left_frame.paragraphs:
    paragraph.font.size = Pt(14)
    paragraph.font.color.rgb = DARK_TEXT
    paragraph.space_before = Pt(4)
    paragraph.space_after = Pt(4)
    paragraph.level = 0

# Right column - Backend & AI
right_title = slide2.shapes.add_textbox(Inches(5.0), Inches(1.6), Inches(4.2), Inches(0.5))
right_title_frame = right_title.text_frame
right_title_frame.text = "⚙️ Backend & AI"
right_title.text_frame.paragraphs[0].font.size = Pt(24)
right_title.text_frame.paragraphs[0].font.bold = True
right_title.text_frame.paragraphs[0].font.color.rgb = ACCENT_BLUE

right_content = slide2.shapes.add_textbox(Inches(5.0), Inches(2.2), Inches(4.2), Inches(3.5))
right_frame = right_content.text_frame
right_frame.word_wrap = True
right_frame.text = "• FastAPI + SQLAlchemy\n• Google Gemini AI\n• Multi-Agent Engine\n• Advanced Risk Scoring\n• RAG Chatbot"

for paragraph in right_frame.paragraphs:
    paragraph.font.size = Pt(14)
    paragraph.font.color.rgb = DARK_TEXT
    paragraph.space_before = Pt(4)
    paragraph.space_after = Pt(4)

# Add vertical divider
divider = slide2.shapes.add_shape(1, Inches(4.7), Inches(1.5), Inches(0), Inches(4.5))
divider.line.color.rgb = ACCENT_BLUE
divider.line.width = Pt(2)

# Slide 3: Features
slide3 = prs.slides[2]
background3 = slide3.background
fill3 = background3.fill
fill3.solid()
fill3.fore_color.rgb = WHITE

# Add title
title3_box = slide3.shapes.add_textbox(Inches(0.5), Inches(0.4), Inches(9), Inches(0.8))
title3_frame = title3_box.text_frame
title3_frame.text = "Key Features & Capabilities"
title3_paragraph = title3_frame.paragraphs[0]
title3_paragraph.font.size = Pt(44)
title3_paragraph.font.bold = True
title3_paragraph.font.color.rgb = DARK_BLUE

# Decorative line
line3 = slide3.shapes.add_shape(1, Inches(0.5), Inches(1.3), Inches(2.5), Inches(0))
line3.line.color.rgb = ACCENT_GREEN
line3.line.width = Pt(4)

# Features grid (2x2)
features = [
    {
        "title": "🤖 AI-Powered Underwriting",
        "desc": "Multi-agent system for intelligent loan decision making"
    },
    {
        "title": "💰 Smart Repayment Capacity",
        "desc": "Advanced EMI calculations with risk awareness"
    },
    {
        "title": "⚠️ Risk-Aware Workflow",
        "desc": "Acknowledgement-based approach for high-risk applications"
    },
    {
        "title": "🔍 RAG Chatbot Integration",
        "desc": "Instant policy answers powered by Gemini"
    }
]

positions = [
    (0.5, 1.8),
    (5.0, 1.8),
    (0.5, 4.0),
    (5.0, 4.0)
]

for i, (feature, pos) in enumerate(zip(features, positions)):
    # Feature box background
    box = slide3.shapes.add_shape(1, Inches(pos[0]), Inches(pos[1]), Inches(4), Inches(1.8))
    box.fill.solid()
    box.fill.fore_color.rgb = LIGHT_BLUE
    box.line.color.rgb = ACCENT_BLUE
    box.line.width = Pt(2)
    
    # Feature title
    feat_title = slide3.shapes.add_textbox(Inches(pos[0] + 0.2), Inches(pos[1] + 0.15), Inches(3.6), Inches(0.5))
    feat_title_frame = feat_title.text_frame
    feat_title_frame.text = feature["title"]
    feat_title_frame.paragraphs[0].font.size = Pt(16)
    feat_title_frame.paragraphs[0].font.bold = True
    feat_title_frame.paragraphs[0].font.color.rgb = ACCENT_BLUE
    
    # Feature description
    feat_desc = slide3.shapes.add_textbox(Inches(pos[0] + 0.2), Inches(pos[1] + 0.7), Inches(3.6), Inches(1))
    feat_desc_frame = feat_desc.text_frame
    feat_desc_frame.word_wrap = True
    feat_desc_frame.text = feature["desc"]
    feat_desc_frame.paragraphs[0].font.size = Pt(12)
    feat_desc_frame.paragraphs[0].font.color.rgb = DARK_TEXT

# Slide 4: Results & Next Steps
slide4 = prs.slides[3]
background4 = slide4.background
fill4 = background4.fill
fill4.solid()
fill4.fore_color.rgb = RGBColor(240, 245, 250)

# Remove old content
for shape in list(slide4.shapes):
    if hasattr(shape, "text") and shape.text:
        sp = shape.element
        sp.getparent().remove(sp)

# Add title
title4_box = slide4.shapes.add_textbox(Inches(0.5), Inches(0.4), Inches(9), Inches(0.8))
title4_frame = title4_box.text_frame
title4_frame.text = "Results & Roadmap"
title4_paragraph = title4_frame.paragraphs[0]
title4_paragraph.font.size = Pt(44)
title4_paragraph.font.bold = True
title4_paragraph.font.color.rgb = DARK_BLUE

# Decorative line
line4 = slide4.shapes.add_shape(1, Inches(0.5), Inches(1.3), Inches(2.5), Inches(0))
line4.line.color.rgb = ACCENT_GREEN
line4.line.width = Pt(4)

# Left column - Current Results
results_title = slide4.shapes.add_textbox(Inches(0.5), Inches(1.7), Inches(4.2), Inches(0.5))
results_title_frame = results_title.text_frame
results_title_frame.text = "✅ Current Results"
results_title.text_frame.paragraphs[0].font.size = Pt(22)
results_title.text_frame.paragraphs[0].font.bold = True
results_title.text_frame.paragraphs[0].font.color.rgb = ACCENT_GREEN

results = [
    "✓ 5 Phases Complete",
    "✓ 100+ Test Cases",
    "✓ AI Integration Live",
    "✓ RAG System Active",
    "✓ Multi-Agent Engine",
    "✓ Risk Scoring Live",
    "✓ Production Ready"
]

results_content = slide4.shapes.add_textbox(Inches(0.5), Inches(2.3), Inches(4.2), Inches(3.2))
results_frame = results_content.text_frame
results_frame.word_wrap = True
results_frame.text = "\n".join(results)

for paragraph in results_frame.paragraphs:
    paragraph.font.size = Pt(13)
    paragraph.font.color.rgb = DARK_TEXT
    paragraph.space_before = Pt(3)
    paragraph.space_after = Pt(3)

# Right column - Next Steps
next_title = slide4.shapes.add_textbox(Inches(5.0), Inches(1.7), Inches(4.2), Inches(0.5))
next_title_frame = next_title.text_frame
next_title_frame.text = "🚀 Next Steps"
next_title.text_frame.paragraphs[0].font.size = Pt(22)
next_title.text_frame.paragraphs[0].font.bold = True
next_title.text_frame.paragraphs[0].font.color.rgb = ACCENT_BLUE

next_steps = [
    "→ Performance Optimization",
    "→ Enhanced Analytics",
    "→ Mobile App Release",
    "→ Compliance Audit",
    "→ Security Hardening",
    "→ Load Testing",
    "→ Market Launch"
]

next_content = slide4.shapes.add_textbox(Inches(5.0), Inches(2.3), Inches(4.2), Inches(3.2))
next_frame = next_content.text_frame
next_frame.word_wrap = True
next_frame.text = "\n".join(next_steps)

for paragraph in next_frame.paragraphs:
    paragraph.font.size = Pt(13)
    paragraph.font.color.rgb = DARK_TEXT
    paragraph.space_before = Pt(3)
    paragraph.space_after = Pt(3)

# Save the enhanced presentation
prs.save(pptx_path)
print("✓ Presentation enhanced with attractive styling!")
print("✓ Features: Better colors, improved layouts, enhanced typography")
