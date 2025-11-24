"""
Translation module supporting multiple translation services
"""
import time
import logging
from typing import Dict, List, Optional
from deep_translator import GoogleTranslator

logger = logging.getLogger(__name__)


class TranslationCache:
    """Simple in-memory cache for translations"""
    def __init__(self):
        self.cache: Dict[str, Dict[str, str]] = {}
    
    def get(self, text: str, target_lang: str) -> Optional[str]:
        if text in self.cache and target_lang in self.cache[text]:
            return self.cache[text][target_lang]
        return None
    
    def set(self, text: str, target_lang: str, translation: str):
        if text not in self.cache:
            self.cache[text] = {}
        self.cache[text][target_lang] = translation


class Translator:
    """Multi-service translator with fallback support"""
    
    def __init__(self, use_cache: bool = True):
        self.use_cache = use_cache
        self.cache = TranslationCache() if use_cache else None
        logger.info("Translator initialized with cache support")
    
    def translate_text(self, text: str, target_lang: str, source_lang: str = "auto", 
                      retry_attempts: int = 3) -> str:
        """
        Translate text to target language with retry logic
        
        Args:
            text: Text to translate
            target_lang: Target language code
            source_lang: Source language code (auto-detect by default)
            retry_attempts: Number of retry attempts on failure
            
        Returns:
            Translated text
        """
        if not text or not text.strip():
            return text
        
        # Check cache
        if self.cache:
            cached = self.cache.get(text, target_lang)
            if cached:
                logger.debug(f"Cache hit for: {text[:50]}...")
                return cached
        
        # Try translation with retries
        for attempt in range(retry_attempts):
            try:
                # Primary method: deep-translator
                translated = self._translate_deep_translator(text, target_lang, source_lang)
                
                # Cache result
                if self.cache and translated:
                    self.cache.set(text, target_lang, translated)
                
                logger.debug(f"Translated: '{text[:50]}...' -> '{translated[:50]}...'")
                return translated
                
            except Exception as e:
                logger.warning(f"Translation attempt {attempt + 1} failed: {e}")
                
                if attempt < retry_attempts - 1:
                    time.sleep(1 * (attempt + 1))  # Exponential backoff
        
        logger.error(f"All translation attempts failed for: {text[:50]}...")
        return text  # Return original text if all attempts fail
    
    def _translate_deep_translator(self, text: str, target_lang: str, source_lang: str) -> str:
        """Translate using deep-translator library"""
        translator = GoogleTranslator(source=source_lang, target=target_lang)
        return translator.translate(text)
    
    def translate_batch(self, texts: List[str], target_lang: str, 
                       source_lang: str = "auto") -> List[str]:
        """
        Translate multiple texts
        
        Args:
            texts: List of texts to translate
            target_lang: Target language code
            source_lang: Source language code
            
        Returns:
            List of translated texts
        """
        translations = []
        for text in texts:
            translated = self.translate_text(text, target_lang, source_lang)
            translations.append(translated)
        return translations


def test_translation():
    """Test translation functionality"""
    translator = Translator()
    
    test_cases = [
        ("Hello, World!", "hi"),
        ("This is a test.", "fr"),
        ("Good morning", "es"),
    ]
    
    print("Testing translation service...")
    for text, lang in test_cases:
        try:
            result = translator.translate_text(text, lang)
            print(f"{text} -> [{lang}] -> {result}")
        except Exception as e:
            print(f"Error translating '{text}': {e}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    test_translation()
