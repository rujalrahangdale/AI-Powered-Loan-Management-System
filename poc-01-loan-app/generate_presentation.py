from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor

def create_presentation():
    """Create a professional 4-slide PowerPoint presentation for the Loan Application project."""
    
    prs = Presentation()
    prs.slide_width = Inches(10)
    prs.slide_height = Inches(7.5)
    
    # Define colors
    PRIMARY_COLOR = RGBColor(0, 51, 102)  # Dark blue
    ACCENT_COLOR = RGBColor(0, 153, 204)  # Light blue
    DARK_GRAY = RGBColor(64, 64, 64)
    LIGHT_BG = RGBColor(240, 248, 255)   # Alice blue
    
    # Slide 1: Title Slide
    slide1 = prs.slides.add_slide(prs.slide_layouts[6])  # Blank layout
    background = slide1.background
    fill = background.fill
    fill.solid()
    fill.fore_color.rgb = PRIMARY_COLOR
    
    # Add title
    title_box = slide1.shapes.add_textbox(Inches(0.5), Inches(2.5), Inches(9), Inches(1.5))
    title_frame = title_box.text_frame
    title_frame.text = "Intelligent Loan Application Platform"
    title_para = title_frame.paragraphs[0]
    title_para.font.size = Pt(54)
    title_para.font.bold = True
    title_para.font.color.rgb = RGBColor(255, 255, 255)
    title_para.alignment = PP_ALIGN.CENTER
    
    # Add subtitle
    subtitle_box = slide1.shapes.add_textbox(Inches(0.5), Inches(4.2), Inches(9), Inches(2))
    subtitle_frame = subtitle_box.text_frame
    subtitle_frame.word_wrap = True
    subtitle_frame.text = "Powered by AI-Driven Underwriting & Gemini Integration\nEnd-to-End Loan Management System"
    for para in subtitle_frame.paragraphs:
        para.font.size = Pt(24)
        para.font.color.rgb = RGBColor(255, 255, 255)
        para.alignment = PP_ALIGN.CENTER
    
    # Slide 2: Architecture & Tech Stack
    slide2 = prs.slides.add_slide(prs.slide_layouts[6])
    background = slide2.background
    fill = background.fill
    fill.solid()
    fill.fore_color.rgb = RGBColor(255, 255, 255)
    
    # Header
    header_box = slide2.shapes.add_textbox(Inches(0.5), Inches(0.3), Inches(9), Inches(0.8))
    header_frame = header_box.text_frame
    header_frame.text = "Architecture & Tech Stack"
    header_para = header_frame.paragraphs[0]
    header_para.font.size = Pt(44)
    header_para.font.bold = True
    header_para.font.color.rgb = PRIMARY_COLOR
    
    # Add content with sections
    left_x = Inches(0.5)
    right_x = Inches(5.2)
    start_y = Inches(1.5)
    
    # Frontend section
    fe_box = slide2.shapes.add_textbox(left_x, start_y, Inches(4.3), Inches(5.5))
    fe_frame = fe_box.text_frame
    fe_frame.word_wrap = True
    
    p = fe_frame.paragraphs[0]
    p.text = "Frontend"
    p.font.size = Pt(20)
    p.font.bold = True
    p.font.color.rgb = ACCENT_COLOR
    
    fe_text = [
        "• React + Vite (v5.4.21)",
        "• Real-time EMI Calculator",
        "• Multi-step Form with Validation",
        "• Responsive UI Design",
        "• Loan Policy Search Integration"
    ]
    
    for item in fe_text:
        p = fe_frame.add_paragraph()
        p.text = item
        p.font.size = Pt(14)
        p.font.color.rgb = DARK_GRAY
        p.space_before = Pt(4)
        p.level = 0
    
    # Backend section
    be_box = slide2.shapes.add_textbox(right_x, start_y, Inches(4.3), Inches(5.5))
    be_frame = be_box.text_frame
    be_frame.word_wrap = True
    
    p = be_frame.paragraphs[0]
    p.text = "Backend & AI Services"
    p.font.size = Pt(20)
    p.font.bold = True
    p.font.color.rgb = ACCENT_COLOR
    
    be_text = [
        "• FastAPI + Python 3.12",
        "• SQLAlchemy ORM (SQLite)",
        "• Google Gemini AI Integration",
        "• Multi-Agent Underwriting Engine",
        "• Advanced Risk Scoring System"
    ]
    
    for item in be_text:
        p = be_frame.add_paragraph()
        p.text = item
        p.font.size = Pt(14)
        p.font.color.rgb = DARK_GRAY
        p.space_before = Pt(4)
        p.level = 0
    
    # Slide 3: Key Features & Innovation
    slide3 = prs.slides.add_slide(prs.slide_layouts[6])
    background = slide3.background
    fill = background.fill
    fill.solid()
    fill.fore_color.rgb = RGBColor(255, 255, 255)
    
    # Header
    header_box = slide3.shapes.add_textbox(Inches(0.5), Inches(0.3), Inches(9), Inches(0.8))
    header_frame = header_box.text_frame
    header_frame.text = "Key Features & Innovation"
    header_para = header_frame.paragraphs[0]
    header_para.font.size = Pt(44)
    header_para.font.bold = True
    header_para.font.color.rgb = PRIMARY_COLOR
    
    # Feature boxes
    features = [
        {
            "title": "AI-Powered Underwriting",
            "desc": "Multi-agent compliance, risk assessment & decision making using Gemini AI"
        },
        {
            "title": "Smart Repayment Capacity",
            "desc": "Dynamic EMI calculation with minimum tenure validation (6+ months)"
        },
        {
            "title": "Risk-Aware Workflow",
            "desc": "User acknowledgement for high EMI applications with 25-point risk penalty"
        },
        {
            "title": "RAG Chatbot Integration",
            "desc": "Loan policy Q&A with Gemini-powered retrieval-augmented generation"
        }
    ]
    
    y_pos = Inches(1.5)
    for feature in features:
        # Feature box background
        shape = slide3.shapes.add_shape(1, Inches(0.7), y_pos, Inches(8.6), Inches(1.2))
        shape.fill.solid()
        shape.fill.fore_color.rgb = LIGHT_BG
        shape.line.color.rgb = ACCENT_COLOR
        shape.line.width = Pt(2)
        
        # Title
        title_box = slide3.shapes.add_textbox(Inches(1), y_pos + Inches(0.1), Inches(8), Inches(0.35))
        title_frame = title_box.text_frame
        title_frame.text = feature["title"]
        title_para = title_frame.paragraphs[0]
        title_para.font.size = Pt(16)
        title_para.font.bold = True
        title_para.font.color.rgb = ACCENT_COLOR
        
        # Description
        desc_box = slide3.shapes.add_textbox(Inches(1), y_pos + Inches(0.45), Inches(8), Inches(0.7))
        desc_frame = desc_box.text_frame
        desc_frame.word_wrap = True
        desc_frame.text = feature["desc"]
        desc_para = desc_frame.paragraphs[0]
        desc_para.font.size = Pt(13)
        desc_para.font.color.rgb = DARK_GRAY
        
        y_pos += Inches(1.35)
    
    # Slide 4: Results & Next Steps
    slide4 = prs.slides.add_slide(prs.slide_layouts[6])
    background = slide4.background
    fill = background.fill
    fill.solid()
    fill.fore_color.rgb = RGBColor(255, 255, 255)
    
    # Header
    header_box = slide4.shapes.add_textbox(Inches(0.5), Inches(0.3), Inches(9), Inches(0.8))
    header_frame = header_box.text_frame
    header_frame.text = "Results & Next Steps"
    header_para = header_frame.paragraphs[0]
    header_para.font.size = Pt(44)
    header_para.font.bold = True
    header_para.font.color.rgb = PRIMARY_COLOR
    
    # Left column - Current Results
    left_box = slide4.shapes.add_textbox(Inches(0.5), Inches(1.5), Inches(4.5), Inches(5.5))
    left_frame = left_box.text_frame
    left_frame.word_wrap = True
    
    p = left_frame.paragraphs[0]
    p.text = "Current Results"
    p.font.size = Pt(22)
    p.font.bold = True
    p.font.color.rgb = ACCENT_COLOR
    
    results = [
        "✓ Full CRUD Functionality",
        "✓ Gemini AI Integration",
        "✓ 9/10 Tests Passing",
        "✓ Multi-Phase Underwriting",
        "✓ Repayment Risk Validation",
        "✓ RAG Chatbot Live",
        "✓ Production-Ready Backend"
    ]
    
    for result in results:
        p = left_frame.add_paragraph()
        p.text = result
        p.font.size = Pt(14)
        p.font.color.rgb = DARK_GRAY
        p.space_before = Pt(6)
        p.level = 0
    
    # Right column - Next Steps
    right_box = slide4.shapes.add_textbox(Inches(5.2), Inches(1.5), Inches(4.3), Inches(5.5))
    right_frame = right_box.text_frame
    right_frame.word_wrap = True
    
    p = right_frame.paragraphs[0]
    p.text = "Next Steps"
    p.font.size = Pt(22)
    p.font.bold = True
    p.font.color.rgb = ACCENT_COLOR
    
    next_steps = [
        "→ Document API Endpoints",
        "→ Performance Optimization",
        "→ Security Hardening",
        "→ Compliance Audit",
        "→ Load Testing",
        "→ Production Deployment",
        "→ User Training & Support"
    ]
    
    for step in next_steps:
        p = right_frame.add_paragraph()
        p.text = step
        p.font.size = Pt(14)
        p.font.color.rgb = DARK_GRAY
        p.space_before = Pt(6)
        p.level = 0
    
    # Save presentation
    output_path = "Loan_Application_Presentation.pptx"
    prs.save(output_path)
    print(f"✓ Presentation created successfully: {output_path}")
    return output_path

if __name__ == "__main__":
    create_presentation()
