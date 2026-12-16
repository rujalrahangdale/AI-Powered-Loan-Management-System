from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor

# Load the presentation
pptx_path = r'C:\Users\RU20694468\Desktop\Loan Appliction\poc-01-loan-app\Loan_Application_Presentation.pptx'
prs = Presentation(pptx_path)

# Fix Slide 1 - Title Slide
slide1 = prs.slides[0]

# Find all text boxes and reposition them
text_boxes = []
for shape in slide1.shapes:
    if hasattr(shape, "text_frame"):
        text_boxes.append(shape)

# Clear and rebuild the subtitle area with proper spacing
for shape in list(slide1.shapes):
    if hasattr(shape, "text") and len(shape.text) > 0:
        # Check if it's NOT the main title
        if "Intelligent Loan" in shape.text and "Platform" in shape.text and shape.text.count('\n') == 0:
            # This is the main title - keep its position
            continue
        elif "Powered" in shape.text or "End-to-End" in shape.text:
            # Remove subtitle boxes - we'll recreate them
            sp = shape.element
            sp.getparent().remove(sp)

# Add proper subtitle with correct spacing
subtitle_box = slide1.shapes.add_textbox(Inches(0.5), Inches(4.3), Inches(9), Inches(0.5))
subtitle_frame = subtitle_box.text_frame
subtitle_frame.text = "Powered by AI-Driven Underwriting & Gemini Integration"
subtitle_frame.word_wrap = True

subtitle_para = subtitle_frame.paragraphs[0]
subtitle_para.alignment = 1  # CENTER
subtitle_para.font.size = Pt(22)
subtitle_para.font.color.rgb = RGBColor(200, 220, 245)  # Light blue

# Add second subtitle
subtitle2_box = slide1.shapes.add_textbox(Inches(0.5), Inches(5.0), Inches(9), Inches(0.5))
subtitle2_frame = subtitle2_box.text_frame
subtitle2_frame.text = "End-to-End Loan Management System"
subtitle2_frame.word_wrap = True

subtitle2_para = subtitle2_frame.paragraphs[0]
subtitle2_para.alignment = 1  # CENTER
subtitle2_para.font.size = Pt(20)
subtitle2_para.font.color.rgb = RGBColor(200, 220, 245)

# Save
prs.save(pptx_path)
print("✓ Fixed title slide - subtitle text is now properly positioned below title")
