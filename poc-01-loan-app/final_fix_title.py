from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor

# Load the presentation
pptx_path = r'C:\Users\RU20694468\Desktop\Loan Appliction\poc-01-loan-app\Loan_Application_Presentation.pptx'
prs = Presentation(pptx_path)

# Get Slide 1
slide1 = prs.slides[0]

# COMPLETELY CLEAR ALL SHAPES from slide 1
for shape in list(slide1.shapes):
    sp = shape.element
    sp.getparent().remove(sp)

# Set background to dark blue
background = slide1.background
fill = background.fill
fill.solid()
fill.fore_color.rgb = RGBColor(0, 51, 102)

# ADD MAIN TITLE - positioned higher
title_box = slide1.shapes.add_textbox(Inches(0.5), Inches(2.2), Inches(9), Inches(1.5))
title_frame = title_box.text_frame
title_frame.text = "Intelligent Loan Application Platform"
title_frame.word_wrap = True
title_frame.vertical_anchor = 1  # Middle

title_para = title_frame.paragraphs[0]
title_para.alignment = 1  # CENTER
title_para.font.size = Pt(56)
title_para.font.bold = True
title_para.font.color.rgb = RGBColor(255, 255, 255)

# ADD FIRST SUBTITLE - positioned below title with gap
subtitle1_box = slide1.shapes.add_textbox(Inches(0.5), Inches(3.9), Inches(9), Inches(0.6))
subtitle1_frame = subtitle1_box.text_frame
subtitle1_frame.text = "Powered by AI-Driven Underwriting & Gemini Integration"
subtitle1_frame.word_wrap = True

subtitle1_para = subtitle1_frame.paragraphs[0]
subtitle1_para.alignment = 1  # CENTER
subtitle1_para.font.size = Pt(20)
subtitle1_para.font.color.rgb = RGBColor(200, 220, 245)

# ADD SECOND SUBTITLE - positioned below first subtitle
subtitle2_box = slide1.shapes.add_textbox(Inches(0.5), Inches(4.6), Inches(9), Inches(0.6))
subtitle2_frame = subtitle2_box.text_frame
subtitle2_frame.text = "End-to-End Loan Management System"
subtitle2_frame.word_wrap = True

subtitle2_para = subtitle2_frame.paragraphs[0]
subtitle2_para.alignment = 1  # CENTER
subtitle2_para.font.size = Pt(18)
subtitle2_para.font.color.rgb = RGBColor(200, 220, 245)

# Save
prs.save(pptx_path)
print("✓ Title slide completely rebuilt - ALL text boxes removed and recreated")
print("✓ Proper spacing ensured between title and subtitles")
print("✓ NO overlapping text")
