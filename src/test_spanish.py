"""
Test - English to Spanish only (Latin characters work without special fonts)
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from config import INPUT_DIR, OUTPUT_DIR
from translator import Translator
from pdf_translator import PDFTranslator
import logging

logging.basicConfig(level=logging.INFO)

translator = Translator(use_cache=True)
pdf_translator = PDFTranslator(translator)

input_pdf = INPUT_DIR / "9789373390529.pdf"
output_pdf = OUTPUT_DIR / "test_spanish.pdf"

print("🇪🇸 Translating to Spanish...")
pdf_translator.translate_pdf(input_pdf, output_pdf, "es")
print(f"✅ Done! Check: {output_pdf}")
