"""
Single PDF translation script - Translate one PDF to selected languages
"""
import sys
import argparse
import logging
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from config import INPUT_DIR, OUTPUT_DIR, LANGUAGES
from translator import Translator
from pdf_translator import PDFTranslator


def setup_logging():
    """Setup basic logging"""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s"
    )
    return logging.getLogger(__name__)


def main():
    """Main entry point for single file translation"""
    parser = argparse.ArgumentParser(description="Translate a PDF to specified language")
    parser.add_argument("input_pdf", help="Input PDF file name (in input folder)")
    parser.add_argument("target_lang", help="Target language code (e.g., hi, fr, es)")
    parser.add_argument("--source-lang", default="auto", help="Source language code (default: auto)")
    parser.add_argument("--output-name", help="Custom output filename")
    
    args = parser.parse_args()
    
    logger = setup_logging()
    
    # Validate language code
    if args.target_lang not in LANGUAGES:
        logger.error(f"Invalid language code: {args.target_lang}")
        logger.info(f"Supported languages: {', '.join(LANGUAGES.keys())}")
        return 1
    
    # Build input path
    input_path = INPUT_DIR / args.input_pdf
    if not input_path.exists():
        logger.error(f"Input file not found: {input_path}")
        return 1
    
    # Build output path
    if args.output_name:
        output_path = OUTPUT_DIR / args.output_name
    else:
        output_path = OUTPUT_DIR / f"{input_path.stem}_{args.target_lang}.pdf"
    
    # Initialize translator
    logger.info(f"Translating {input_path.name} to {LANGUAGES[args.target_lang]}...")
    
    translator = Translator(use_cache=True)
    pdf_translator = PDFTranslator(translator)
    
    try:
        pdf_translator.translate_pdf(
            input_path,
            output_path,
            target_lang=args.target_lang,
            source_lang=args.source_lang
        )
        logger.info(f"Success! Output saved to: {output_path}")
        return 0
        
    except Exception as e:
        logger.error(f"Translation failed: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
