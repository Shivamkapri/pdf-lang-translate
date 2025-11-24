"""
STEP 1 (Stream Mode): Remove ALL text objects so the PDF looks like it never had text.
Produces:
  - text_data_stream.json : captured text spans metadata
  - cleaned_no_text_stream.pdf : original PDF with all BT..ET text objects removed

Approach:
 1. Extract text metadata (same as existing span logic)
 2. For each page content stream, strip all sequences between 'BT' and 'ET' (Begin/End Text objects)
 3. Save modified PDF

Notes:
 - Leaves images, vector drawings, backgrounds intact.
 - Does not rasterize pages; preserves original quality.
 - If some text resides inside Form XObjects, that will remain (can be added later if needed).
"""
import fitz
import json
import re
from pathlib import Path
from config import INPUT_DIR, TEMP_DIR
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BT_ET_PATTERN = re.compile(rb'BT[\r\n\s].*?ET', re.DOTALL)

def extract_text_metadata(doc):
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
                    txt = span.get("text", "")
                    if not txt.strip():
                        continue
                    page_data.append({
                        "text": txt,
                        "bbox": span["bbox"],
                        "font": span.get("font"),
                        "size": span.get("size"),
                        "flags": span.get("flags"),
                        "color": span.get("color"),
                    })
        all_pages.append(page_data)
        logger.info(f"Page {page_index+1}: captured {len(page_data)} spans")
    return all_pages


def remove_text_streams(doc):
    removed_counts = []
    for page_index in range(len(doc)):
        page = doc[page_index]
        contents = page.get_contents()
        if not contents:
            removed_counts.append(0)
            continue
        if isinstance(contents, int):
            xrefs = [contents]
        else:
            xrefs = contents
        total_removed = 0
        for xref in xrefs:
            try:
                stream = doc.xref_stream(xref)
            except Exception as e:
                logger.warning(f"Could not read stream xref {xref}: {e}")
                continue
            # Remove BT..ET blocks
            new_stream, count = BT_ET_PATTERN.subn(b'', stream)
            if count > 0:
                doc.update_stream(xref, new_stream)
                total_removed += count
        removed_counts.append(total_removed)
        logger.info(f"Page {page_index+1}: removed {total_removed} text blocks")
    return removed_counts


def _detect_white_outlines_and_cleanup(doc, metadata, dpi=150, white_thresh=240, ratio_thresh=0.01):
    """
    For each page, render a pixmap and check former text bbox regions for leftover
    white outline pixels. If present and the surrounding background is fairly uniform,
    add a redaction filled with sampled background color to hide the outlines.
    """
    for page_index in range(len(doc)):
        page = doc[page_index]
        page_meta = metadata[page_index] if page_index < len(metadata) else []
        if not page_meta:
            continue
        pix = page.get_pixmap(dpi=dpi)
        x_scale = pix.width / page.rect.width
        y_scale = pix.height / page.rect.height

        to_redact = []
        for span in page_meta:
            bbox = fitz.Rect(span["bbox"])  # page coordinates
            # expand slightly to capture outlines
            expanded = fitz.Rect(bbox.x0 - 2, bbox.y0 - 2, bbox.x1 + 2, bbox.y1 + 2)

            # Map to pixel coordinates (clamped)
            x0 = max(0, min(pix.width - 1, int(expanded.x0 * x_scale)))
            y0 = max(0, min(pix.height - 1, int(expanded.y0 * y_scale)))
            x1 = max(0, min(pix.width - 1, int(expanded.x1 * x_scale)))
            y1 = max(0, min(pix.height - 1, int(expanded.y1 * y_scale)))
            if x1 <= x0 or y1 <= y0:
                continue

            # Sample a sparse grid to estimate white pixel ratio
            white_pixels = 0
            total_samples = 0
            step_x = max(1, (x1 - x0) // 20)
            step_y = max(1, (y1 - y0) // 10)
            for yy in range(y0, y1, step_y):
                for xx in range(x0, x1, step_x):
                    try:
                        r, g, b = pix.pixel(xx, yy)[:3]
                    except Exception:
                        continue
                    total_samples += 1
                    if r >= white_thresh and g >= white_thresh and b >= white_thresh:
                        white_pixels += 1
            if total_samples == 0:
                continue
            ratio = white_pixels / total_samples
            if ratio < ratio_thresh:
                continue  # no significant white outlines here

            # Sample background color just outside the bbox (left/right/top/bottom centers)
            def sample_point(px, py):
                if 0 <= px < pix.width and 0 <= py < pix.height:
                    try:
                        r, g, b = pix.pixel(px, py)[:3]
                        return (r / 255.0, g / 255.0, b / 255.0)
                    except Exception:
                        return None
                return None

            cx = int(((x0 + x1) / 2))
            cy = int(((y0 + y1) / 2))
            margin_px = max(3, int(4 * (dpi / 72)))
            samples = [
                sample_point(x0 - margin_px, cy),
                sample_point(x1 + margin_px, cy),
                sample_point(cx, y0 - margin_px),
                sample_point(cx, y1 + margin_px),
            ]
            colors = [c for c in samples if c is not None]
            if not colors:
                continue
            avg_r = sum(c[0] for c in colors) / len(colors)
            avg_g = sum(c[1] for c in colors) / len(colors)
            avg_b = sum(c[2] for c in colors) / len(colors)
            bg = (avg_r, avg_g, avg_b)

            to_redact.append((expanded, bg))

        # Apply redactions if any
        if to_redact:
            for rect, color in to_redact:
                page.add_redact_annot(rect, fill=color)
            page.apply_redactions()


def process(input_pdf_path, output_pdf_path, text_data_path, cleanup_outlines=True):
    doc = fitz.open(input_pdf_path)
    logger.info(f"Opened PDF with {len(doc)} pages")
    metadata = extract_text_metadata(doc)
    with open(text_data_path, 'w', encoding='utf-8') as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)
    logger.info(f"Saved text metadata to {text_data_path}")

    remove_text_streams(doc)
    if cleanup_outlines:
        _detect_white_outlines_and_cleanup(doc, metadata)
    doc.save(output_pdf_path)
    doc.close()
    logger.info(f"Saved cleaned PDF to {output_pdf_path}")


if __name__ == "__main__":
    input_pdf = INPUT_DIR / "9789373390529.pdf"
    output_pdf = TEMP_DIR / "cleaned_no_text_stream.pdf"
    text_data = TEMP_DIR / "text_data_stream.json"

    print("=" * 60)
    print("STEP 1 (STREAM MODE): REMOVING TEXT OBJECTS")
    print("=" * 60)
    process(str(input_pdf), str(output_pdf), str(text_data))
    print("\n✅ STREAM MODE COMPLETE!")
    print(f"   - Clean PDF: {output_pdf}\n   - Text data: {text_data}")
