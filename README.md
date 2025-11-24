# PDF Multi-Language Translator

Translate PDF documents to 18+ languages while preserving layout, images, fonts, colors, and styling.

## 🎯 Features

- **Preserves Layout**: Images, backgrounds, and vector graphics remain intact
- **Maintains Styling**: Fonts, colors, sizes, and formatting are preserved
- **18 Languages Supported**: English, French, Hindi, Arabic, Spanish, and more
- **Batch Processing**: Translate to multiple languages automatically
- **Smart Translation**: Uses Google Translate with caching and fallback support

## 📋 Supported Languages

| Code | Language   | Code | Language   | Code | Language   |
|------|-----------|------|-----------|------|-----------|
| en   | English   | hi   | Hindi     | as   | Assamese  |
| fr   | French    | ar   | Arabic    | bn   | Bengali   |
| es   | Spanish   | gu   | Gujarati  | kn   | Kannada   |
| ml   | Malayalam | mr   | Marathi   | or   | Odia      |
| pa   | Punjabi   | ta   | Tamil     | te   | Telugu    |
| ur   | Urdu      | bho  | Bhojpuri  | sa   | Sanskrit  |

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Add Your PDF

Place your PDF file(s) in the `input/` folder.

### 3. Translate to All Languages

```bash
cd src
python batch_translate.py
```

This will create translated PDFs for all languages in the `output/` folder.

### 4. Translate to Specific Language

```bash
cd src
python translate_single.py your_file.pdf hi
```

Replace `hi` with any language code from the table above.

## 📁 Project Structure

```
3lang_translate/
├── input/              # Place your PDF files here
├── output/             # Translated PDFs will be saved here
├── temp/               # Temporary files (auto-cleaned)
├── logs/               # Translation logs
├── src/
│   ├── config.py           # Configuration settings
│   ├── translator.py       # Translation engine
│   ├── pdf_translator.py   # PDF processing engine
│   ├── batch_translate.py  # Batch process all languages
│   └── translate_single.py # Translate to one language
├── requirements.txt    # Python dependencies
└── README.md          # This file
```

## 💻 Usage Examples

### Batch Translation (All Languages)

```bash
cd src
python batch_translate.py
```

### Single Language Translation

```bash
cd src
python translate_single.py 9789373390529.pdf hi        # Hindi
python translate_single.py 9789373390529.pdf fr        # French
python translate_single.py 9789373390529.pdf ar        # Arabic
```

### Custom Output Name

```bash
cd src
python translate_single.py input.pdf hi --output-name "my_hindi_doc.pdf"
```

## 🔧 Configuration

Edit `src/config.py` to customize:

- **Font Mapping**: Adjust fonts for different languages
- **PDF Settings**: Resolution, overlay methods
- **Translation Settings**: Chunk size, retry attempts, caching

## 📝 How It Works

1. **Extract**: Reads PDF and extracts text with exact position, font, size, and color
2. **Translate**: Translates text using Google Translate with smart caching
3. **Replace**: Covers old text with white rectangle and overlays translated text
4. **Preserve**: All images, backgrounds, and non-text elements remain untouched

## ⚠️ Troubleshooting

### Issue: "No module named 'fitz'"

```bash
pip install PyMuPDF
```

### Issue: Translation fails or times out

The script has built-in retry logic. Check logs in `logs/` folder for details.

### Issue: Fonts look wrong

Some languages require specific fonts. The system uses Noto Sans fonts as fallback. You can customize font mapping in `src/config.py`.

### Issue: Text overlaps or gets cut off

This can happen with very different text lengths. You may need to adjust font size manually in `config.py` or use the advanced translation method.

## 🎨 Advanced Features

### Using Cache

Translation cache is enabled by default to speed up repeated translations and save API calls.

### Processing Multiple PDFs

Just add multiple PDF files to the `input/` folder and run batch_translate.py. All PDFs will be processed.

### Logs

Check `logs/` folder for detailed translation logs including:
- Success/failure status
- Translation time
- Any errors or warnings

## 📊 Output

Translated PDFs are saved as:
```
output/
├── filename_hi.pdf      # Hindi
├── filename_fr.pdf      # French
├── filename_ar.pdf      # Arabic
└── ...
```

## 🤝 Support

If you encounter issues:
1. Check the logs in `logs/` folder
2. Verify your PDF is not password-protected
3. Ensure you have internet connection for translation API
4. Try translating to one language first to test

## 📜 License

This project is for educational and personal use.

---

**Made with ❤️ for multilingual PDF translation**
