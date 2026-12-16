from pptx import Presentation
from pptx.util import Pt, Inches
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.dml.color import RGBColor

# Load the presentation
pptx_path = r'C:\Users\RU20694468\Desktop\Loan Appliction\poc-01-loan-app\Loan_Application_Presentation.pptx'
prs = Presentation(pptx_path)

# Define color palette
DARK_BLUE = RGBColor(0, 51, 102)
ACCENT_BLUE = RGBColor(0, 102, 204)
LIGHT_BLUE = RGBColor(230, 240, 250)
WHITE = RGBColor(255, 255, 255)
DARK_TEXT = RGBColor(40, 40, 40)
ACCENT_GREEN = RGBColor(76, 175, 80)
LIGHT_GRAY = RGBColor(248, 248, 248)

# ==================== SLIDE 1: Title Slide ====================
slide1 = prs.slides[0]
# Clear all shapes
for shape in list(slide1.shapes):
    sp = shape.element
    sp.getparent().remove(sp)

# Set background
background = slide1.background
fill = background.fill
fill.solid()
fill.fore_color.rgb = DARK_BLUE

# Add title
title_box = slide1.shapes.add_textbox(Inches(0.5), Inches(2.8), Inches(9), Inches(1.2))
title_frame = title_box.text_frame
title_frame.text = "Intelligent Loan Application Platform"
title_frame.word_wrap = True

title_para = title_frame.paragraphs[0]
title_para.alignment = PP_ALIGN.CENTER
title_para.font.size = Pt(58)
title_para.font.bold = True
title_para.font.color.rgb = WHITE

# Add subtitle
subtitle_box = slide1.shapes.add_textbox(Inches(0.5), Inches(4.2), Inches(9), Inches(1.2))
subtitle_frame = subtitle_box.text_frame
subtitle_frame.word_wrap = True

subtitle_frame.text = "Powered by AI-Driven Underwriting & Gemini Integration"
for para in subtitle_frame.paragraphs:
    para.alignment = PP_ALIGN.CENTER
    para.font.size = Pt(24)
    para.font.color.rgb = RGBColor(200, 220, 245)
    para.space_after = Pt(8)

subtitle2_box = slide1.shapes.add_textbox(Inches(0.5), Inches(5.2), Inches(9), Inches(0.8))
subtitle2_frame = subtitle2_box.text_frame
subtitle2_frame.text = "End-to-End Loan Management System"
subtitle2_para = subtitle2_frame.paragraphs[0]
subtitle2_para.alignment = PP_ALIGN.CENTER
subtitle2_para.font.size = Pt(20)
subtitle2_para.font.color.rgb = RGBColor(200, 220, 245)

# ==================== SLIDE 2: Architecture ====================
slide2 = prs.slides[1]
# Clear all shapes
for shape in list(slide2.shapes):
    sp = shape.element
    sp.getparent().remove(sp)

# Set background
bg2 = slide2.background
fill2 = bg2.fill
fill2.solid()
fill2.fore_color.rgb = WHITE

# Add title
title2_box = slide2.shapes.add_textbox(Inches(0.5), Inches(0.3), Inches(9), Inches(0.7))
title2_frame = title2_box.text_frame
title2_frame.text = "Architecture & Technology Stack"
title2_para = title2_frame.paragraphs[0]
title2_para.font.size = Pt(40)
title2_para.font.bold = True
title2_para.font.color.rgb = DARK_BLUE

# Decorative line
line2 = slide2.shapes.add_shape(1, Inches(0.5), Inches(1.1), Inches(2.2), Inches(0))
line2.line.color.rgb = ACCENT_GREEN
line2.line.width = Pt(4)

# LEFT COLUMN
left_title = slide2.shapes.add_textbox(Inches(0.5), Inches(1.4), Inches(4.2), Inches(0.4))
left_title_frame = left_title.text_frame
left_title_frame.text = "🎨 Frontend"
left_title_frame.paragraphs[0].font.size = Pt(22)
left_title_frame.paragraphs[0].font.bold = True
left_title_frame.paragraphs[0].font.color.rgb = ACCENT_BLUE

left_content = slide2.shapes.add_textbox(Inches(0.5), Inches(1.9), Inches(4.2), Inches(3.6))
left_frame = left_content.text_frame
left_frame.word_wrap = True
left_frame.text = "• React + Vite 5.4\n• Real-time EMI Calculator\n• Multi-step Form\n• Responsive Design\n• Policy Search"

for para in left_frame.paragraphs:
    para.font.size = Pt(13)
    para.font.color.rgb = DARK_TEXT
    para.space_after = Pt(5)

# RIGHT COLUMN
right_title = slide2.shapes.add_textbox(Inches(5.3), Inches(1.4), Inches(4.2), Inches(0.4))
right_title_frame = right_title.text_frame
right_title_frame.text = "⚙️ Backend & AI"
right_title_frame.paragraphs[0].font.size = Pt(22)
right_title_frame.paragraphs[0].font.bold = True
right_title_frame.paragraphs[0].font.color.rgb = ACCENT_BLUE

right_content = slide2.shapes.add_textbox(Inches(5.3), Inches(1.9), Inches(4.2), Inches(3.6))
right_frame = right_content.text_frame
right_frame.word_wrap = True
right_frame.text = "• FastAPI + SQLAlchemy\n• Google Gemini AI\n• Multi-Agent Engine\n• Advanced Risk Scoring\n• RAG Chatbot"

for para in right_frame.paragraphs:
    para.font.size = Pt(13)
    para.font.color.rgb = DARK_TEXT
    para.space_after = Pt(5)

# ==================== SLIDE 3: Features ====================
slide3 = prs.slides[2]
# Clear all shapes
for shape in list(slide3.shapes):
    sp = shape.element
    sp.getparent().remove(sp)

# Set background
bg3 = slide3.background
fill3 = bg3.fill
fill3.solid()
fill3.fore_color.rgb = LIGHT_GRAY

# Add title
title3_box = slide3.shapes.add_textbox(Inches(0.5), Inches(0.3), Inches(9), Inches(0.7))
title3_frame = title3_box.text_frame
title3_frame.text = "Key Features & Capabilities"
title3_para = title3_frame.paragraphs[0]
title3_para.font.size = Pt(40)
title3_para.font.bold = True
title3_para.font.color.rgb = DARK_BLUE

# Decorative line
line3 = slide3.shapes.add_shape(1, Inches(0.5), Inches(1.1), Inches(2.2), Inches(0))
line3.line.color.rgb = ACCENT_GREEN
line3.line.width = Pt(4)

# Features (2x2 grid with proper spacing)
features = [
    {"icon": "🤖", "title": "AI-Powered Underwriting", "desc": "Multi-agent system for intelligent loan decisions"},
    {"icon": "💰", "title": "Smart Repayment Capacity", "desc": "Advanced EMI with risk awareness"},
    {"icon": "⚠️", "title": "Risk-Aware Workflow", "desc": "Acknowledgement-based approach for high-risk"},
    {"icon": "🔍", "title": "RAG Chatbot Integration", "desc": "Instant policy answers via Gemini"}
]

positions = [
    (0.5, 1.5, 4.2),
    (5.3, 1.5, 4.2),
    (0.5, 4.0, 4.2),
    (5.3, 4.0, 4.2)
]

for feature, (x, y, w) in zip(features, positions):
    # Feature box
    box = slide3.shapes.add_shape(1, Inches(x), Inches(y), Inches(w), Inches(2))
    box.fill.solid()
    box.fill.fore_color.rgb = WHITE
    box.line.color.rgb = ACCENT_BLUE
    box.line.width = Pt(2)
    
    # Icon + Title
    header = slide3.shapes.add_textbox(Inches(x + 0.2), Inches(y + 0.15), Inches(w - 0.4), Inches(0.6))
    header_frame = header.text_frame
    header_frame.word_wrap = True
    header_frame.text = f"{feature['icon']} {feature['title']}"
    header_para = header_frame.paragraphs[0]
    header_para.font.size = Pt(14)
    header_para.font.bold = True
    header_para.font.color.rgb = ACCENT_BLUE
    
    # Description
    desc = slide3.shapes.add_textbox(Inches(x + 0.2), Inches(y + 0.85), Inches(w - 0.4), Inches(1.0))
    desc_frame = desc.text_frame
    desc_frame.word_wrap = True
    desc_frame.text = feature['desc']
    for para in desc_frame.paragraphs:
        para.font.size = Pt(11)
        para.font.color.rgb = DARK_TEXT

# ==================== SLIDE 4: Results & Next Steps ====================
slide4 = prs.slides[3]
# Clear all shapes
for shape in list(slide4.shapes):
    sp = shape.element
    sp.getparent().remove(sp)

# Set background
bg4 = slide4.background
fill4 = bg4.fill
fill4.solid()
fill4.fore_color.rgb = WHITE

# Add title
title4_box = slide4.shapes.add_textbox(Inches(0.5), Inches(0.3), Inches(9), Inches(0.7))
title4_frame = title4_box.text_frame
title4_frame.text = "Results & Roadmap"
title4_para = title4_frame.paragraphs[0]
title4_para.font.size = Pt(40)
title4_para.font.bold = True
title4_para.font.color.rgb = DARK_BLUE

# Decorative line
line4 = slide4.shapes.add_shape(1, Inches(0.5), Inches(1.1), Inches(2.2), Inches(0))
line4.line.color.rgb = ACCENT_GREEN
line4.line.width = Pt(4)

# LEFT: Current Results
results_title = slide4.shapes.add_textbox(Inches(0.5), Inches(1.4), Inches(4.2), Inches(0.4))
results_title_frame = results_title.text_frame
results_title_frame.text = "✅ Current Results"
results_title_frame.paragraphs[0].font.size = Pt(20)
results_title_frame.paragraphs[0].font.bold = True
results_title_frame.paragraphs[0].font.color.rgb = ACCENT_GREEN

results_list = [
    "✓ 5 Phases Complete",
    "✓ 100+ Test Cases",
    "✓ AI Integration Live",
    "✓ RAG System Active",
    "✓ Risk Scoring Live",
    "✓ Production Ready"
]

results_box = slide4.shapes.add_textbox(Inches(0.5), Inches(1.95), Inches(4.2), Inches(3.5))
results_frame = results_box.text_frame
results_frame.word_wrap = True
results_frame.text = "\n".join(results_list)

for para in results_frame.paragraphs:
    para.font.size = Pt(12)
    para.font.color.rgb = DARK_TEXT
    para.space_after = Pt(6)

# RIGHT: Next Steps
next_title = slide4.shapes.add_textbox(Inches(5.3), Inches(1.4), Inches(4.2), Inches(0.4))
next_title_frame = next_title.text_frame
next_title_frame.text = "🚀 Next Steps"
next_title_frame.paragraphs[0].font.size = Pt(20)
next_title_frame.paragraphs[0].font.bold = True
next_title_frame.paragraphs[0].font.color.rgb = ACCENT_BLUE

next_steps_list = [
    "→ Performance Optimization",
    "→ Enhanced Analytics",
    "→ Mobile App Release",
    "→ Compliance Audit",
    "→ Security Hardening",
    "→ Load Testing"
]

next_box = slide4.shapes.add_textbox(Inches(5.3), Inches(1.95), Inches(4.2), Inches(3.5))
next_frame = next_box.text_frame
next_frame.word_wrap = True
next_frame.text = "\n".join(next_steps_list)

for para in next_frame.paragraphs:
    para.font.size = Pt(12)
    para.font.color.rgb = DARK_TEXT
    para.space_after = Pt(6)

# Save
prs.save(pptx_path)
print("✓ Presentation redesigned with clean, professional layouts!")
print("✓ All overlapping issues fixed")
print("✓ Proper spacing and alignment applied")
