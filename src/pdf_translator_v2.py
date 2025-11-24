"""
BETTER PDF Translator - Rebuilds pages cleanly without covering anything
"""
import fitz  # PyMuPDF
import logging
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from tqdm import tqdm

from config import PDF_SETTINGS, FONT_MAPPING
from translator import Translator

logger = logging.getLogger(__name__)


@dataclass
class TextBlock:
    """Represents a text block with its properties"""
    text: str
    bbox: Tuple[float, float, float, float]  # x0, y0, x1, y1
    font_name: str
    font_size: float
    color: Tuple[float, float, float]  # RGB
    flags: int
    page_num: int
    rotation: int = 0


class PDFTranslatorV2:
    """Improved PDF translator - creates clean output"""
    
    def __init__(self, translator: Translator):
        self.translator = translator
        logger.info("PDFTranslatorV2 initialized (clean method)")
    
    def extract_text_blocks(self, page: fitz.Page) -> List[TextBlock]:
        """Extract all text blocks with styling info"""
        text_blocks = []
        blocks = page.get_text("dict")["blocks"]
        
        for block in blocks:
            if "lines" not in block:
                continue
            
            for line in block["lines"]:
                # Detect rotation
                line_rotation = 0
                if "dir" in line:
                    direction = line["dir"]
                    if direction[0] == 0 and direction[1] == -1:
                        line_rotation = 90
                    elif direction[0] == 0 and direction[1] == 1:
                        line_rotation = 270
                    elif direction[0] == -1 and direction[1] == 0:
                        line_rotation = 180
                
                for span in line["spans"]:
                    text = span["text"].strip()
                    if not text:
                        continue
                    
                    # Extract style
                    bbox = span["bbox"]
                    font_name = span["font"]
                    font_size = span["size"]
                    color = span["color"]
                    flags = span["flags"]
                    
                    # Convert color
                    if isinstance(color, int):
                        r = (color >> 16) & 0xFF
                        g = (color >> 8) & 0xFF
                        b = color & 0xFF
                        color = (r / 255.0, g / 255.0, b / 255.0)
                    
                    text_block = TextBlock(
                        text=text,
                        bbox=bbox,
                        font_name=font_name,
                        font_size=font_size,
                        color=color,
                        flags=flags,
                        page_num=page.number,
                        rotation=line_rotation
                    )
                    text_blocks.append(text_block)
        
        logger.debug(f"Extracted {len(text_blocks)} text blocks from page {page.number}")
        return text_blocks
    
    def translate_pdf_clean(self, input_path: Path, output_path: Path,
                           target_lang: str, source_lang: str = "auto"):
        """
        Clean translation method - removes original text properly
        """
        logger.info(f"Clean translation: {input_path} to {target_lang}")
        
        try:
            from config import TEMP_DIR
            
            # STEP 1: Open original and extract all text info
            doc = fitz.open(input_path)
            total_pages = len(doc)
            all_text_blocks = []  # Store all text from all pages
            
            logger.info("Extracting text from all pages...")
            for page_num in range(total_pages):
                page = doc[page_num]
                text_blocks = self.extract_text_blocks(page)
                all_text_blocks.append(text_blocks)
            
            # STEP 2: Create clean PDF without text
            logger.info("Removing original text...")
            for page_num in range(total_pages):
                page = doc[page_num]
                
                # Get page as image BEFORE removing text (to sample background colors)
                pix = page.get_pixmap(dpi=72)
                
                for block in all_text_blocks[page_num]:
                    rect = fitz.Rect(block.bbox)
                    
                    # Sample background color at text position
                    x_center = int((rect.x0 + rect.x1) / 2)
                    y_center = int((rect.y0 + rect.y1) / 2)
                    
                    # Get pixel color from rendered page
                    try:
                        if 0 <= x_center < pix.width and 0 <= y_center < pix.height:
                            pixel = pix.pixel(x_center, y_center)
                            bg_color = (pixel[0]/255, pixel[1]/255, pixel[2]/255)
                        else:
                            bg_color = (1, 1, 1)  # Default white
                    except:
                        bg_color = (1, 1, 1)  # Default white
                    
                    # Redact with matching background color
                    page.add_redact_annot(rect, fill=bg_color)
                
                # Apply redactions for THIS page
                page.apply_redactions()
            
            # Save as temp file (redactions are now permanent)
            temp_pdf = TEMP_DIR / f"temp_clean_{target_lang}.pdf"
            doc.save(str(temp_pdf))
            doc.close()
            
            # STEP 3: Open clean PDF and add translated text
            logger.info("Adding translated text...")
            clean_doc = fitz.open(temp_pdf)
            
            for page_num in tqdm(range(total_pages), desc=f"Translating {target_lang}"):
                page = clean_doc[page_num]
                
                # Add translated text
                for block in all_text_blocks[page_num]:
                    # Translate
                    translated = self.translator.translate_text(
                        block.text, target_lang, source_lang
                    )
                    
                    # Insert translated text
                    x0, y0, x1, y1 = block.bbox
                    insert_point = fitz.Point(x0, y1 - 2)
                    
                    try:
                        page.insert_text(
                            insert_point,
                            translated,
                            fontsize=block.font_size,
                            color=block.color,
                            rotate=block.rotation
                        )
                    except Exception as e:
                        logger.warning(f"Text insertion warning: {e}")
            
            # Save final translated PDF
            output_path.parent.mkdir(parents=True, exist_ok=True)
            clean_doc.save(str(output_path), garbage=4, deflate=True)
            clean_doc.close()
            
            # Clean up temp file
            if temp_pdf.exists():
                temp_pdf.unlink()
            
            logger.info(f"Successfully created {output_path}")
            
        except Exception as e:
            logger.error(f"Translation error: {e}")
            raise


def test_clean_method():
    """Test the clean translation method"""
    from config import INPUT_DIR, OUTPUT_DIR
    import sys
    
    logging.basicConfig(level=logging.INFO)
    
    translator = Translator(use_cache=True)
    pdf_translator = PDFTranslatorV2(translator)
    
    input_pdf = INPUT_DIR / "9789373390529.pdf"
    output_pdf = OUTPUT_DIR / "test_spanish_clean.pdf"
    
    print("🧪 Testing CLEAN method (Spanish)...")
    pdf_translator.translate_pdf_clean(input_pdf, output_pdf, "es")
    print(f"✅ Done! Check: {output_pdf}")


if __name__ == "__main__":
    test_clean_method()
