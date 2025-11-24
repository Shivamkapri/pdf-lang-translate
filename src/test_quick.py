"""
Quick test - translate just 1 page to 1 language
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from config import INPUT_DIR, OUTPUT_DIR
from translator import Translator
from pdf_translator import PDFTranslator
import logging

logging.basicConfig(level=logging.INFO)

# Test with first 1 page only
translator = Translator(use_cache=True)
pdf_translator = PDFTranslator(translator)

input_pdf = INPUT_DIR / "9789373390529.pdf"
output_pdf = OUTPUT_DIR / "test_hi.pdf"

print("🧪 Testing translation on 1 language (Hindi)...")
pdf_translator.translate_pdf(input_pdf, output_pdf, "hi")
print(f"✅ Done! Check: {output_pdf}")
