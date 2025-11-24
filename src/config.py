"""
Configuration file for PDF translation project
"""
import os
from pathlib import Path

# Base directories
BASE_DIR = Path(__file__).parent.parent
INPUT_DIR = BASE_DIR / "input"
OUTPUT_DIR = BASE_DIR / "output"
TEMP_DIR = BASE_DIR / "temp"
LOGS_DIR = BASE_DIR / "logs"

# Ensure directories exist
for directory in [INPUT_DIR, OUTPUT_DIR, TEMP_DIR, LOGS_DIR]:
    directory.mkdir(exist_ok=True)

# Supported languages with their codes and names
LANGUAGES = {
    "en": "English",
    "fr": "French",
    "hi": "Hindi",
    "ar": "Arabic",
    "es": "Spanish",
    "as": "Assamese",
    "bn": "Bengali",
    "gu": "Gujarati",
    "kn": "Kannada",
    "ml": "Malayalam",
    "mr": "Marathi",
    "or": "Odia",
    "pa": "Punjabi",
    "ta": "Tamil",
    "te": "Telugu",
    "ur": "Urdu",
    "bho": "Bhojpuri",
    "sa": "Sanskrit"
}

# Font mapping for different languages (fallback fonts)
FONT_MAPPING = {
    "hi": "NotoSansDevanagari",
    "ar": "NotoSansArabic",
    "as": "NotoSansDevanagari",
    "bn": "NotoSansBengali",
    "gu": "NotoSansGujarati",
    "kn": "NotoSansKannada",
    "ml": "NotoSansMalayalam",
    "mr": "NotoSansDevanagari",
    "or": "NotoSansOriya",
    "pa": "NotoSansGurmukhi",
    "ta": "NotoSansTamil",
    "te": "NotoSansTelugu",
    "ur": "NotoNastaliqUrdu",
    "bho": "NotoSansDevanagari",
    "sa": "NotoSansDevanagari",
    "en": "Helvetica",
    "fr": "Helvetica",
    "es": "Helvetica"
}

# PDF processing settings
PDF_SETTINGS = {
    "dpi": 150,  # Resolution for rendering
    "preserve_images": True,
    "preserve_vectors": True,
    "text_overlay_method": "replace",  # "replace" or "overlay"
}

# Translation settings
TRANSLATION_SETTINGS = {
    "chunk_size": 500,  # Characters per translation chunk
    "retry_attempts": 3,
    "timeout": 10,
    "use_cache": True
}

# Logging settings
LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
