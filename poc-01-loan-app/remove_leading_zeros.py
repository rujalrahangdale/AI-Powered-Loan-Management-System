#!/usr/bin/env python3
"""Remove leading zeros from numbered items in PowerPoint presentation"""

from pptx import Presentation
import re

# Load the presentation
prs = Presentation('Loan_Application_Presentation.pptx')

# Pattern to find leading zeros (01, 02, 03, 04, etc.)
replacements_made = 0

for slide in prs.slides:
    for shape in slide.shapes:
        if hasattr(shape, "text"):
            original_text = shape.text
            # Replace 01-09 with 1-9, and 0X with X (for any number)
            modified_text = re.sub(r'\b0(\d)', r'\1', original_text)
            
            if modified_text != original_text:
                # Text frame exists, replace all occurrences
                if hasattr(shape, "text_frame"):
                    for paragraph in shape.text_frame.paragraphs:
                        for run in paragraph.runs:
                            new_run_text = re.sub(r'\b0(\d)', r'\1', run.text)
                            if new_run_text != run.text:
                                run.text = new_run_text
                                replacements_made += 1
                                print(f"Replaced: '{run.text}' in slide")

# Save the modified presentation
prs.save('Loan_Application_Presentation.pptx')
print(f"\n✅ Done! Removed leading zeros from {replacements_made} text items.")
print("File saved: Loan_Application_Presentation.pptx")
