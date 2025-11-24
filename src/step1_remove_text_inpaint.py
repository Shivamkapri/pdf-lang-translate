"""
STEP 1 (Inpaint Mode): Remove ALL text from PDF using raster inpainting so it looks like text never existed.
Generates:
  - text_data_inpaint.json : metadata about removed text spans
  - cleaned_no_text_inpaint.pdf : rasterized pages with text regions inpainted

NOTE: This approach trades vector fidelity for visual cleanliness. Pages become images.
"""
import fitz
import json
from pathlib import Path
from config import INPUT_DIR, TEMP_DIR
import logging
import numpy as np
import cv2

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def _extract_text_metadata(doc):
    all_pages = []
    for page_index in range(len(doc)):
        page = doc[page_index]
        page_data = []
        blocks = page.get_text("dict")["blocks"]
        for block in blocks:
            if block.get("type") != 0:
                continue
            for line in block.get("lines", []):
                for span in line.get("spans", []):
                    text = span.get("text", "")
                    if not text.strip():
                        continue
                    page_data.append({
                        "text": text,
                        "bbox": span["bbox"],  # [x0,y0,x1,y1]
                        "font": span.get("font"),
                        "size": span.get("size"),
                        "flags": span.get("flags"),
                        "color": span.get("color"),
                    })
        all_pages.append(page_data)
        logger.info(f"Page {page_index+1}: captured {len(page_data)} spans")
    return all_pages


def _build_text_mask(page, pix, scale):
    """Create a mask marking text regions for inpainting."""
    mask = np.zeros((pix.height, pix.width), dtype=np.uint8)
    blocks = page.get_text("dict")["blocks"]
    margin = int(4 * scale)  # expand a little to remove halos
    for block in blocks:
        if block.get("type") != 0:
            continue
        for line in block.get("lines", []):
            for span in line.get("spans", []):
                bbox = span["bbox"]  # [x0,y0,x1,y1]
                x0 = max(int(bbox[0] * scale) - margin, 0)
                y0 = max(int(bbox[1] * scale) - margin, 0)
                x1 = min(int(bbox[2] * scale) + margin, pix.width - 1)
                y1 = min(int(bbox[3] * scale) + margin, pix.height - 1)
                mask[y0:y1+1, x0:x1+1] = 255
    # Light dilation to ensure full coverage of outlines
    kernel = np.ones((3, 3), np.uint8)
    mask = cv2.dilate(mask, kernel, iterations=1)
    return mask


def _pixmap_to_numpy(pix):
    n = pix.n  # number of color components
    data = np.frombuffer(pix.samples, dtype=np.uint8)
    if n == 4:
        arr = data.reshape(pix.height, pix.width, 4)
        # PyMuPDF gives RGBA; convert to BGR for OpenCV
        arr = cv2.cvtColor(arr, cv2.COLOR_RGBA2BGR)
    elif n == 3:
        arr = data.reshape(pix.height, pix.width, 3)
        arr = cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)
    else:
        # grayscale -> convert to BGR
        arr = data.reshape(pix.height, pix.width)
        arr = cv2.cvtColor(arr, cv2.COLOR_GRAY2BGR)
    return arr


def _numpy_to_pixmap(arr_bgr):
    # Convert BGR back to RGB
    rgb = cv2.cvtColor(arr_bgr, cv2.COLOR_BGR2RGB)
    height, width, _ = rgb.shape
    return fitz.Pixmap(fitz.csRGB, width, height, rgb.tobytes())


def inpaint_remove_text(input_pdf_path, output_pdf_path, text_data_path, zoom=3.0):
    doc = fitz.open(input_pdf_path)
    logger.info(f"Opened PDF with {len(doc)} pages")
    metadata = _extract_text_metadata(doc)

    # Save metadata first
    with open(text_data_path, 'w', encoding='utf-8') as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)
    logger.info(f"Saved text metadata to {text_data_path}")

    new_doc = fitz.Document()
    matrix = fitz.Matrix(zoom, zoom)
    scale = zoom  # since coordinates scale linearly

    for page_index in range(len(doc)):
        page = doc[page_index]
        pix = page.get_pixmap(matrix=matrix, alpha=True)  # include alpha for better blending bases
        img = _pixmap_to_numpy(pix)
        mask = _build_text_mask(page, pix, scale)

        # Inpaint
        inpainted = cv2.inpaint(img, mask, 5, cv2.INPAINT_TELEA)

        # Rebuild page as image
        new_page = new_doc.new_page(width=page.rect.width, height=page.rect.height)
        final_pix = _numpy_to_pixmap(inpainted)
        # Insert image scaled back to page rectangle
        new_page.insert_image(new_page.rect, pixmap=final_pix)
        logger.info(f"Inpainted page {page_index+1}")

    new_doc.save(output_pdf_path)
    new_doc.close()
    doc.close()
    logger.info(f"Saved cleaned (inpaint) PDF to {output_pdf_path}")


if __name__ == "__main__":
    input_pdf = INPUT_DIR / "9789373390529.pdf"
    output_pdf = TEMP_DIR / "cleaned_no_text_inpaint.pdf"
    text_data = TEMP_DIR / "text_data_inpaint.json"

    print("=" * 60)
    print("STEP 1 (INPAINT MODE): REMOVING TEXT FROM PDF")
    print("=" * 60)
    inpaint_remove_text(str(input_pdf), str(output_pdf), str(text_data))
    print("\n✅ INPAINT MODE COMPLETE!")
    print(f"   - Clean PDF: {output_pdf}
   - Text data: {text_data}")
