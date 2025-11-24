"""
PDF Translator - Main module for translating PDFs while preserving layout, images, and styling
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
    rotation: int = 0  # Text rotation angle


class PDFTranslator:
    """Main class for translating PDFs while preserving layout"""
    
    def __init__(self, translator: Translator):
        self.translator = translator
        logger.info("PDFTranslator initialized")
    
    def extract_text_blocks(self, page: fitz.Page) -> List[TextBlock]:
        """
        Extract text blocks from a PDF page with position and style information
        
        Args:
            page: PyMuPDF page object
            
        Returns:
            List of TextBlock objects
        """
        text_blocks = []
        blocks = page.get_text("dict")["blocks"]
        
        for block in blocks:
            if "lines" not in block:  # Skip non-text blocks (images, etc.)
                continue
            
            for line in block["lines"]:
                # Check if line has rotation
                line_rotation = 0
                if "dir" in line:
                    # dir is a tuple (x, y) indicating text direction
                    direction = line["dir"]
                    if direction[0] == 0 and direction[1] == -1:
                        line_rotation = 90  # Vertical text (bottom to top)
                    elif direction[0] == 0 and direction[1] == 1:
                        line_rotation = 270  # Vertical text (top to bottom)
                    elif direction[0] == -1 and direction[1] == 0:
                        line_rotation = 180  # Upside down
                
                for span in line["spans"]:
                    text = span["text"].strip()
                    if not text:
                        continue
                    
                    # Extract style information
                    bbox = span["bbox"]
                    font_name = span["font"]
                    font_size = span["size"]
                    color = span["color"]
                    flags = span["flags"]
                    
                    # Convert color from integer to RGB tuple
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
    
    def get_font_for_language(self, original_font: str, target_lang: str) -> str:
        """
        Get appropriate font for target language
        
        Args:
            original_font: Original font name
            target_lang: Target language code
            
        Returns:
            Font name to use
        """
        # Try to use original font if possible
        # Otherwise, use language-specific font from mapping
        if target_lang in FONT_MAPPING:
            return FONT_MAPPING[target_lang]
        return "helv"  # Default fallback
    
    def get_background_color(self, page: fitz.Page, bbox: Tuple[float, float, float, float]) -> Tuple[float, float, float]:
        """
        Detect background color at text position
        
        Args:
            page: PyMuPDF page object
            bbox: Bounding box of text
            
        Returns:
            RGB tuple of background color
        """
        try:
            # Sample a small area behind the text
            x0, y0, x1, y1 = bbox
            # Get pixel map of the area
            pix = page.get_pixmap(clip=fitz.Rect(x0, y0, x1, y1))
            
            # Sample center pixel
            center_x = pix.width // 2
            center_y = pix.height // 2
            
            if pix.width > 0 and pix.height > 0:
                # Get pixel color at center
                pixel = pix.pixel(center_x, center_y)
                return (pixel[0] / 255.0, pixel[1] / 255.0, pixel[2] / 255.0)
        except:
            pass
        
        # Default to white if detection fails
        return (1.0, 1.0, 1.0)
    
    def replace_text_in_page(self, page: fitz.Page, text_block: TextBlock, 
                            translated_text: str, target_lang: str):
        """
        Replace text in PDF page while preserving styling - IMPROVED METHOD
        Uses redaction to cleanly remove old text without affecting background
        
        Args:
            page: PyMuPDF page object
            text_block: Original text block
            translated_text: Translated text to insert
            target_lang: Target language code
        """
        try:
            rect = fitz.Rect(text_block.bbox)
            
            # Step 1: Use redaction to properly remove text
            # This removes ONLY the text, not the background!
            page.add_redact_annot(rect, fill=None)  # None = transparent
            page.apply_redactions()
            
            # Step 2: Insert translated text with original styling
            font_name = self.get_font_for_language(text_block.font_name, target_lang)
            
            # Determine text alignment and position
            x0, y0, x1, y1 = text_block.bbox
            
            # Insert text with precise positioning
            # Calculate insertion point (baseline position)
            insert_point = fitz.Point(x0, y1 - 2)  # Slight adjustment for baseline
            
            # Try to insert with original font settings and rotation
            try:
                page.insert_text(
                    insert_point,
                    translated_text,
                    fontname=font_name,
                    fontsize=text_block.font_size,
                    color=text_block.color,
                    rotate=text_block.rotation  # Use detected rotation
                )
            except Exception as e:
                # Fallback: use simpler font insertion
                logger.warning(f"Font insertion failed, using fallback: {e}")
                page.insert_text(
                    insert_point,
                    translated_text,
                    fontsize=text_block.font_size,
                    color=text_block.color
                )
            
            logger.debug(f"Replaced text: '{text_block.text[:30]}...' -> '{translated_text[:30]}...'")
            
        except Exception as e:
            logger.error(f"Error replacing text: {e}")
    
    def translate_pdf(self, input_path: Path, output_path: Path, 
                     target_lang: str, source_lang: str = "auto"):
        """
        Translate entire PDF to target language
        
        Args:
            input_path: Path to input PDF
            output_path: Path to save translated PDF
            target_lang: Target language code
            source_lang: Source language code
        """
        logger.info(f"Translating {input_path} to {target_lang}")
        
        try:
            # Open the PDF
            doc = fitz.open(input_path)
            total_pages = len(doc)
            
            logger.info(f"Processing {total_pages} pages...")
            
            # Process each page
            for page_num in tqdm(range(total_pages), desc=f"Translating to {target_lang}"):
                page = doc[page_num]
                
                # Extract text blocks
                text_blocks = self.extract_text_blocks(page)
                
                # Translate and replace each text block
                for block in text_blocks:
                    # Translate the text
                    translated_text = self.translator.translate_text(
                        block.text, 
                        target_lang, 
                        source_lang
                    )
                    
                    # Replace in PDF
                    self.replace_text_in_page(page, block, translated_text, target_lang)
            
            # Save the translated PDF
            output_path.parent.mkdir(parents=True, exist_ok=True)
            doc.save(str(output_path), garbage=4, deflate=True)
            doc.close()
            
            logger.info(f"Successfully saved translated PDF to {output_path}")
            
        except Exception as e:
            logger.error(f"Error translating PDF: {e}")
            raise
    
    def translate_pdf_advanced(self, input_path: Path, output_path: Path,
                               target_lang: str, source_lang: str = "auto"):
        """
        Advanced translation method using text layer overlay
        This method better preserves the original PDF structure
        
        Args:
            input_path: Path to input PDF
            output_path: Path to save translated PDF
            target_lang: Target language code
            source_lang: Source language code
        """
        logger.info(f"Advanced translation: {input_path} to {target_lang}")
        
        try:
            doc = fitz.open(input_path)
            total_pages = len(doc)
            
            for page_num in tqdm(range(total_pages), desc=f"Translating {target_lang}"):
                page = doc[page_num]
                
                # Get text with detailed formatting
                text_dict = page.get_text("dict")
                
                for block in text_dict["blocks"]:
                    if block["type"] != 0:  # Skip non-text blocks
                        continue
                    
                    for line in block["lines"]:
                        for span in line["spans"]:
                            original_text = span["text"].strip()
                            if not original_text:
                                continue
                            
                            # Translate
                            translated = self.translator.translate_text(
                                original_text, target_lang, source_lang
                            )
                            
                            # Create text block object
                            text_block = TextBlock(
                                text=original_text,
                                bbox=span["bbox"],
                                font_name=span["font"],
                                font_size=span["size"],
                                color=self._int_to_rgb(span["color"]),
                                flags=span["flags"],
                                page_num=page_num
                            )
                            
                            # Replace
                            self.replace_text_in_page(page, text_block, translated, target_lang)
            
            # Save with optimization
            output_path.parent.mkdir(parents=True, exist_ok=True)
            doc.save(
                str(output_path),
                garbage=4,
                deflate=True,
                clean=True
            )
            doc.close()
            
            logger.info(f"Successfully created {output_path}")
            
        except Exception as e:
            logger.error(f"Advanced translation error: {e}")
            raise
    
    def _int_to_rgb(self, color_int: int) -> Tuple[float, float, float]:
        """Convert integer color to RGB tuple"""
        r = (color_int >> 16) & 0xFF
        g = (color_int >> 8) & 0xFF
        b = color_int & 0xFF
        return (r / 255.0, g / 255.0, b / 255.0)


def test_pdf_translation():
    """Test PDF translation functionality"""
    from config import INPUT_DIR, OUTPUT_DIR, LANGUAGES
    
    # Initialize translator
    translator = Translator(use_cache=True)
    pdf_translator = PDFTranslator(translator)
    
    # Find first PDF in input directory
    pdf_files = list(INPUT_DIR.glob("*.pdf"))
    if not pdf_files:
        print("No PDF files found in input directory")
        return
    
    input_pdf = pdf_files[0]
    print(f"Testing with: {input_pdf.name}")
    
    # Test with one language
    test_lang = "hi"
    output_pdf = OUTPUT_DIR / f"{input_pdf.stem}_{test_lang}.pdf"
    
    print(f"Translating to {LANGUAGES[test_lang]}...")
    pdf_translator.translate_pdf(input_pdf, output_pdf, test_lang)
    print(f"Done! Output: {output_pdf}")


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s"
    )
    test_pdf_translation()
