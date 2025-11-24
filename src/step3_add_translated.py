"""
STEP 3: Add translated text to clean PDF
"""
import fitz
import json
from pathlib import Path
from config import TEMP_DIR, OUTPUT_DIR
import logging
from tqdm import tqdm

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def add_translated_text_to_pdf(clean_pdf_path, translated_data_path, output_pdf_path):
    """
    Take clean PDF (no text) and add translated text
    
    Args:
        clean_pdf_path: PDF with no text
        translated_data_path: JSON with translated text and positions
        output_pdf_path: Final translated PDF
    """
    # Load translated data
    with open(translated_data_path, 'r', encoding='utf-8') as f:
        translated_pages = json.load(f)
    
    logger.info(f"Loaded translated data from {translated_data_path}")
    
    # Open clean PDF
    doc = fitz.open(clean_pdf_path)
    logger.info(f"Opened clean PDF: {clean_pdf_path}")
    
    # Add translated text to each page
    for page_num in tqdm(range(len(doc)), desc="Adding text"):
        page = doc[page_num]
        page_data = translated_pages[page_num]
        
        for text_info in page_data:
            translated_text = text_info["translated_text"]
            bbox = text_info["bbox"]
            font_size = text_info["size"]
            color_int = text_info["color"]
            
            # Convert color from integer to RGB tuple
            r = (color_int >> 16) & 0xFF
            g = (color_int >> 8) & 0xFF
            b = color_int & 0xFF
            color = (r / 255.0, g / 255.0, b / 255.0)
            
            # Position text at bottom-left of bbox
            x0, y0, x1, y1 = bbox
            insert_point = fitz.Point(x0, y1 - 2)
            
            try:
                # Insert translated text
                page.insert_text(
                    insert_point,
                    translated_text,
                    fontsize=font_size,
                    color=color
                )
            except Exception as e:
                logger.warning(f"Failed to insert text: {e}")
        
        logger.info(f"Page {page_num + 1}: Added {len(page_data)} text blocks")
    
    # Save final PDF
    doc.save(output_pdf_path, garbage=4, deflate=True)
    doc.close()
    logger.info(f"Saved final PDF to {output_pdf_path}")


if __name__ == "__main__":
    clean_pdf = TEMP_DIR / "cleaned_no_text.pdf"
    translated_data = TEMP_DIR / "translated_data.json"
    output_pdf = OUTPUT_DIR / "final_spanish.pdf"
    
    print("=" * 60)
    print("STEP 3: ADDING TRANSLATED TEXT")
    print("=" * 60)
    
    add_translated_text_to_pdf(str(clean_pdf), str(translated_data), str(output_pdf))
    
    print("\n✅ STEP 3 COMPLETE!")
    print(f"   - Final PDF: {output_pdf}")
