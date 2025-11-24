"""
STEP 2: Translate all extracted text
"""
import json
from pathlib import Path
from config import TEMP_DIR
from translator import Translator
import logging
from tqdm import tqdm

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def translate_text_data(text_data_path, translated_data_path, target_lang):
    """
    Read text data JSON and translate all text
    
    Args:
        text_data_path: JSON with original text
        translated_data_path: JSON with translated text
        target_lang: Target language code
    """
    # Load text data
    with open(text_data_path, 'r', encoding='utf-8') as f:
        all_pages_data = json.load(f)
    
    logger.info(f"Loaded text data from {text_data_path}")
    logger.info(f"Total pages: {len(all_pages_data)}")
    
    # Initialize translator
    translator = Translator(use_cache=True)
    
    # Translate all text
    translated_pages = []
    
    for page_num, page_data in enumerate(tqdm(all_pages_data, desc="Translating")):
        translated_page = []
        
        for text_info in page_data:
            original_text = text_info["text"]
            
            # Translate
            translated_text = translator.translate_text(
                original_text, 
                target_lang, 
                source_lang="auto"
            )
            
            # Copy all info and add translation
            translated_info = text_info.copy()
            translated_info["original_text"] = original_text
            translated_info["translated_text"] = translated_text
            
            translated_page.append(translated_info)
        
        translated_pages.append(translated_page)
        logger.info(f"Page {page_num + 1}: Translated {len(translated_page)} blocks")
    
    # Save translated data
    with open(translated_data_path, 'w', encoding='utf-8') as f:
        json.dump(translated_pages, f, indent=2, ensure_ascii=False)
    
    logger.info(f"Saved translations to {translated_data_path}")


if __name__ == "__main__":
    text_data = TEMP_DIR / "text_data.json"
    translated_data = TEMP_DIR / "translated_data.json"
    target_lang = "es"  # Spanish
    
    print("=" * 60)
    print("STEP 2: TRANSLATING TEXT")
    print("=" * 60)
    
    translate_text_data(str(text_data), str(translated_data), target_lang)
    
    print("\n✅ STEP 2 COMPLETE!")
    print(f"   - Translated data: {translated_data}")
