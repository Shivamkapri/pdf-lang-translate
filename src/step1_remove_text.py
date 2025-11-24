"""
STEP 1: Remove ALL text from PDF and save text information
"""
import fitz
import json
from pathlib import Path
from config import INPUT_DIR, TEMP_DIR
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def extract_and_remove_text(input_pdf_path, output_pdf_path, text_data_path):
    """
    Extract all text information and create PDF with NO text
    
    Args:
        input_pdf_path: Original PDF
        output_pdf_path: PDF with text removed (only images/backgrounds)
        text_data_path: JSON file with all text info
    """
    doc = fitz.open(input_pdf_path)
    all_pages_data = []
    
    logger.info(f"Processing {len(doc)} pages...")
    
    for page_num in range(len(doc)):
        page = doc[page_num]
        page_data = []
        
        # Extract text with ALL details
        blocks = page.get_text("dict")["blocks"]
        
        for block in blocks:
            if block["type"] != 0:  # Skip non-text blocks
                continue
            
            for line in block["lines"]:
                for span in line["spans"]:
                    text = span["text"]
                    if not text.strip():
                        continue
                    
                    # Save ALL info
                    text_info = {
                        "text": text,
                        "bbox": span["bbox"],  # [x0, y0, x1, y1]
                        "font": span["font"],
                        "size": span["size"],
                        "flags": span["flags"],
                        "color": span["color"],
                    }
                    page_data.append(text_info)
        
        all_pages_data.append(page_data)
        logger.info(f"Page {page_num + 1}: Found {len(page_data)} text blocks")
    
    # Save text data to JSON
    with open(text_data_path, 'w', encoding='utf-8') as f:
        json.dump(all_pages_data, f, indent=2, ensure_ascii=False)
    logger.info(f"Saved text data to {text_data_path}")
    
    # Now remove ALL text from PDF with matching background colors
    logger.info("Removing all text from PDF...")
    for page_num in range(len(doc)):
        page = doc[page_num]
        
        # IMPORTANT: Get page as image first to sample background colors
        pix = page.get_pixmap(dpi=150)
        
        # Get all text blocks again
        blocks = page.get_text("dict")["blocks"]
        
        for block in blocks:
            if block["type"] != 0:
                continue
            
            for line in block["lines"]:
                for span in line["spans"]:
                    bbox = fitz.Rect(span["bbox"])
                    
                    # Expand bbox MORE to cover white outlines
                    expanded_bbox = fitz.Rect(
                        bbox.x0 - 5, 
                        bbox.y0 - 5, 
                        bbox.x1 + 5, 
                        bbox.y1 + 5
                    )
                    
                    # Sample background color from MULTIPLE points around text
                    sample_points = [
                        (int(bbox.x0 - 10), int(bbox.y0)),        # Left top
                        (int(bbox.x0 - 10), int(bbox.y1)),        # Left bottom
                        (int(bbox.x0 - 10), int((bbox.y0 + bbox.y1)/2)),  # Left center
                        (int(bbox.x1 + 10), int((bbox.y0 + bbox.y1)/2)),  # Right center
                        (int((bbox.x0 + bbox.x1)/2), int(bbox.y0 - 10)),  # Top center
                        (int((bbox.x0 + bbox.x1)/2), int(bbox.y1 + 10)),  # Bottom center
                    ]
                    
                    colors = []
                    for x, y in sample_points:
                        try:
                            if 0 <= x < pix.width and 0 <= y < pix.height:
                                pixel = pix.pixel(x, y)
                                colors.append((pixel[0]/255.0, pixel[1]/255.0, pixel[2]/255.0))
                        except:
                            pass
                    
                    # Use median color (most common background)
                    if colors:
                        # Average the sampled colors
                        avg_r = sum(c[0] for c in colors) / len(colors)
                        avg_g = sum(c[1] for c in colors) / len(colors)
                        avg_b = sum(c[2] for c in colors) / len(colors)
                        bg_color = (avg_r, avg_g, avg_b)
                    else:
                        bg_color = (1, 1, 1)  # White fallback
                    
                    # Add redaction with matching background color
                    page.add_redact_annot(expanded_bbox, fill=bg_color)
        
        # Apply redactions to this page
        page.apply_redactions()
        logger.info(f"Cleaned page {page_num + 1}")
    
    # Save cleaned PDF
    doc.save(output_pdf_path)
    doc.close()
    logger.info(f"Saved clean PDF to {output_pdf_path}")


if __name__ == "__main__":
    input_pdf = INPUT_DIR / "9789373390529.pdf"
    output_pdf = TEMP_DIR / "cleaned_no_text.pdf"
    text_data = TEMP_DIR / "text_data.json"
    
    print("=" * 60)
    print("STEP 1: REMOVING TEXT FROM PDF")
    print("=" * 60)
    
    extract_and_remove_text(str(input_pdf), str(output_pdf), str(text_data))
    
    print("\n✅ STEP 1 COMPLETE!")
    print(f"   - Clean PDF: {output_pdf}")
    print(f"   - Text data: {text_data}")
