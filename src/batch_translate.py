"""
Batch processing script to translate PDFs to all target languages
"""
import sys
import logging
from pathlib import Path
from datetime import datetime
from typing import List

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from config import INPUT_DIR, OUTPUT_DIR, LOGS_DIR, LANGUAGES
from translator import Translator
from pdf_translator import PDFTranslator


def setup_logging():
    """Setup logging configuration"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = LOGS_DIR / f"translation_{timestamp}.log"
    
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler()
        ]
    )
    return logging.getLogger(__name__)


def get_pdf_files() -> List[Path]:
    """Get all PDF files from input directory"""
    return list(INPUT_DIR.glob("*.pdf"))


def translate_to_all_languages(input_pdf: Path, target_languages: List[str] = None):
    """
    Translate a PDF to all configured languages
    
    Args:
        input_pdf: Path to input PDF file
        target_languages: List of language codes to translate to (None = all)
    """
    logger = logging.getLogger(__name__)
    
    if target_languages is None:
        target_languages = list(LANGUAGES.keys())
    
    # Remove source language if it's English
    if "en" in target_languages:
        target_languages.remove("en")
    
    logger.info(f"Processing: {input_pdf.name}")
    logger.info(f"Target languages: {', '.join([LANGUAGES[lang] for lang in target_languages])}")
    
    # Initialize translator
    translator = Translator(use_cache=True)
    pdf_translator = PDFTranslator(translator)
    
    # Translate to each language
    success_count = 0
    failed_langs = []
    
    for lang_code in target_languages:
        lang_name = LANGUAGES[lang_code]
        output_pdf = OUTPUT_DIR / f"{input_pdf.stem}_{lang_code}.pdf"
        
        try:
            logger.info(f"\n{'='*60}")
            logger.info(f"Translating to {lang_name} ({lang_code})...")
            logger.info(f"{'='*60}")
            
            pdf_translator.translate_pdf(
                input_pdf,
                output_pdf,
                target_lang=lang_code,
                source_lang="auto"
            )
            
            success_count += 1
            logger.info(f"✓ Successfully created: {output_pdf.name}")
            
        except Exception as e:
            logger.error(f"✗ Failed to translate to {lang_name}: {e}")
            failed_langs.append(lang_name)
    
    # Summary
    logger.info(f"\n{'='*60}")
    logger.info(f"TRANSLATION SUMMARY")
    logger.info(f"{'='*60}")
    logger.info(f"Input file: {input_pdf.name}")
    logger.info(f"Successful: {success_count}/{len(target_languages)}")
    
    if failed_langs:
        logger.warning(f"Failed languages: {', '.join(failed_langs)}")
    else:
        logger.info("All translations completed successfully! ✓")
    
    logger.info(f"Output directory: {OUTPUT_DIR}")


def main():
    """Main entry point"""
    logger = setup_logging()
    
    logger.info("="*60)
    logger.info("PDF TRANSLATION - BATCH PROCESSOR")
    logger.info("="*60)
    
    # Get all PDF files
    pdf_files = get_pdf_files()
    
    if not pdf_files:
        logger.error(f"No PDF files found in {INPUT_DIR}")
        logger.error("Please add PDF files to the input directory")
        return
    
    logger.info(f"Found {len(pdf_files)} PDF file(s):")
    for pdf in pdf_files:
        logger.info(f"  - {pdf.name}")
    
    # Process each PDF
    for pdf_file in pdf_files:
        try:
            translate_to_all_languages(pdf_file)
        except Exception as e:
            logger.error(f"Error processing {pdf_file.name}: {e}")
            continue
    
    logger.info("\n" + "="*60)
    logger.info("BATCH PROCESSING COMPLETE")
    logger.info("="*60)


if __name__ == "__main__":
    main()
