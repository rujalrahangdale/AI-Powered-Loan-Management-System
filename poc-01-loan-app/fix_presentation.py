from pptx import Presentation
from pptx.util import Pt, Inches
import os

# Use absolute path
pptx_path = r'C:\Users\RU20694468\Desktop\Loan Appliction\poc-01-loan-app\Loan_Application_Presentation.pptx'

# Load the presentation
prs = Presentation(pptx_path)

# Get the first slide (title slide)
slide = prs.slides[0]

# Find and fix the title shape
for shape in slide.shapes:
    if hasattr(shape, "text") and "Intelligent Loan Application" in shape.text:
        # Ensure the full text is there
        if shape.has_text_frame:
            text_frame = shape.text_frame
            # Make sure word wrap is enabled
            text_frame.word_wrap = True
            
            # Resize the shape to be wider or adjust text formatting
            # Increase the width of the shape to accommodate full text
            shape.width = Inches(9.5)
            
            # Make sure text is properly set
            if len(text_frame.paragraphs) > 0:
                for paragraph in text_frame.paragraphs:
                    # Adjust font size if needed
                    for run in paragraph.runs:
                        if run.font.size and run.font.size > Pt(48):
                            run.font.size = Pt(48)
            
            print(f"Fixed title shape: {shape.text}")

# Save the corrected presentation
prs.save(pptx_path)
print("✓ Presentation corrected successfully!")
