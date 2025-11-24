"""
RUN ALL 3 STEPS TOGETHER
"""
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from step1_remove_text import extract_and_remove_text
from step2_translate_text import translate_text_data
from step3_add_translated import add_translated_text_to_pdf
from config import INPUT_DIR, TEMP_DIR, OUTPUT_DIR

print("\n" + "="*70)
print(" PDF TRANSLATION - 3 STEP PROCESS ")
print("="*70)

# File paths
input_pdf = INPUT_DIR / "9789373390529.pdf"
clean_pdf = TEMP_DIR / "cleaned_no_text.pdf"
text_data = TEMP_DIR / "text_data.json"
translated_data = TEMP_DIR / "translated_data.json"
output_pdf = OUTPUT_DIR / "final_spanish.pdf"
target_lang = "es"

print(f"\n📄 Input: {input_pdf.name}")
print(f"🌍 Target language: Spanish (es)")
print(f"📁 Output: {output_pdf.name}")

# STEP 1
print("\n" + "─"*70)
print("STEP 1: REMOVING TEXT FROM PDF")
print("─"*70)
extract_and_remove_text(str(input_pdf), str(clean_pdf), str(text_data))
print("✅ Text removed and saved")

# STEP 2
print("\n" + "─"*70)
print("STEP 2: TRANSLATING TEXT")
print("─"*70)
translate_text_data(str(text_data), str(translated_data), target_lang)
print("✅ Text translated")

# STEP 3
print("\n" + "─"*70)
print("STEP 3: ADDING TRANSLATED TEXT TO PDF")
print("─"*70)
add_translated_text_to_pdf(str(clean_pdf), str(translated_data), str(output_pdf))
print("✅ Translated text added")

print("\n" + "="*70)
print("🎉 TRANSLATION COMPLETE!")
print("="*70)
print(f"\n📂 Check your output: {output_pdf}")
print(f"📊 Temp files saved in: {TEMP_DIR}")
