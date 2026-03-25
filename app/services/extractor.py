"""
extractor.py
------------
Core extraction service using Groq API (100% FREE, no credit card needed).
Vision model: meta-llama/llama-4-scout-17b-16e-instruct (supports images + JSON mode)
"""

import io
import os
import base64
import json
import re
import pandas as pd
import fitz  # PyMuPDF
from groq import Groq
from PIL import Image


# ─────────────────────────────────────────────
# GROQ CLIENT
# ─────────────────────────────────────────────
def get_client():
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GROQ_API_KEY environment variable is not set. "
            "Get your FREE key from: https://console.groq.com/keys"
        )
    return Groq(api_key=api_key)


# Vision model with JSON mode support
VISION_MODEL = "meta-llama/llama-4-scout-17b-16e-instruct"

# ─────────────────────────────────────────────
# PROMPT
# ─────────────────────────────────────────────
INVOICE_PROMPT = """You are an expert invoice/bill data extraction assistant.
Extract ALL information from this document image and return it as valid, well-structured JSON.

STRICT RULES:
1. Return ONLY valid JSON — no markdown, no backticks, no extra text before or after.
2. Extract EVERY piece of data visible in the document. Leave nothing out.
3. Use snake_case key names.
4. Line items must be an array of objects — one object per row.
5. Monetary values must be numbers (not strings).
6. Dates in YYYY-MM-DD format if possible, otherwise keep as-is.
7. For taxes (SGST, CGST, IGST, VAT), capture both percentage and amount separately.
8. Omit fields not present — do NOT include null or empty string values.

Return JSON with this structure (adapt based on actual document):
{
  "document_type": "Purchase Invoice",
  "seller": {
    "name": "...",
    "address": "...",
    "phone": "...",
    "gst_tin": "..."
  },
  "invoice_details": {
    "bill_no": "...",
    "date": "YYYY-MM-DD",
    "po_number": "...",
    "payment_status": "..."
  },
  "vendor": {
    "name": "...",
    "contact": "..."
  },
  "line_items": [
    {
      "sr_no": 1,
      "item_name": "...",
      "hsn_code": "...",
      "batch": "...",
      "expiry": "...",
      "unit": "...",
      "mrp": 0.0,
      "quantity": 0,
      "rate": 0.0,
      "discount_percent": 0.0,
      "taxable_amount": 0.0,
      "sgst_percent": 0.0,
      "sgst_amount": 0.0,
      "cgst_percent": 0.0,
      "cgst_amount": 0.0,
      "igst_percent": 0.0,
      "igst_amount": 0.0,
      "total_amount": 0.0
    }
  ],
  "totals": {
    "taxable_amount": 0.0,
    "sgst_total": 0.0,
    "cgst_total": 0.0,
    "igst_total": 0.0,
    "net_total": 0.0
  }
}"""


# ─────────────────────────────────────────────
# HELPER: call Groq with base64 image
# ─────────────────────────────────────────────
def _call_groq_with_image(image_bytes: bytes, media_type: str = "image/png") -> dict:
    client = get_client()
    b64 = base64.standard_b64encode(image_bytes).decode("utf-8")

    response = client.chat.completions.create(
        model=VISION_MODEL,
        response_format={"type": "json_object"},
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{media_type};base64,{b64}",
                        },
                    },
                    {
                        "type": "text",
                        "text": INVOICE_PROMPT,
                    },
                ],
            }
        ],
        max_tokens=4096,
    )

    raw = response.choices[0].message.content.strip()
    # Strip markdown fences just in case
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)
    return json.loads(raw)


# ─────────────────────────────────────────────
# PDF EXTRACTOR
# ─────────────────────────────────────────────
async def _extract_pdf(contents: bytes, filename: str) -> dict:
    doc = fitz.open(stream=contents, filetype="pdf")
    total_pages = len(doc)
    pages_data = []

    for page_num in range(total_pages):
        page = doc[page_num]
        # Render at 300 DPI for high accuracy
        mat = fitz.Matrix(300 / 72, 300 / 72)
        pix = page.get_pixmap(matrix=mat)
        img_bytes = pix.tobytes("png")

        page_result = _call_groq_with_image(img_bytes, "image/png")
        pages_data.append(
            {
                "page": page_num + 1,
                "extracted_data": page_result,
            }
        )

    doc.close()

    # Single page — return flat structure
    if total_pages == 1:
        return {
            "file_type": "pdf",
            "filename": filename,
            "total_pages": total_pages,
            "data": pages_data[0]["extracted_data"],
        }

    return {
        "file_type": "pdf",
        "filename": filename,
        "total_pages": total_pages,
        "pages": pages_data,
    }


# ─────────────────────────────────────────────
# IMAGE EXTRACTOR
# ─────────────────────────────────────────────
async def _extract_image(contents: bytes, filename: str) -> dict:
    ext = filename.rsplit(".", 1)[-1].lower()
    media_type = "image/jpeg" if ext in ("jpg", "jpeg") else "image/png"

    extracted = _call_groq_with_image(contents, media_type)

    return {
        "file_type": "image",
        "filename": filename,
        "data": extracted,
    }


# ─────────────────────────────────────────────
# EXCEL / CSV EXTRACTOR
# ─────────────────────────────────────────────
async def _extract_excel(contents: bytes, filename: str) -> dict:
    if filename.endswith(".csv"):
        df = pd.read_csv(io.BytesIO(contents))
    else:
        df = pd.read_excel(io.BytesIO(contents))

    # Clean empty rows/cols
    df.dropna(how="all", inplace=True)
    df.dropna(axis=1, how="all", inplace=True)

    raw_records = df.to_dict(orient="records")

    prompt = f"""You are an expert invoice data extraction assistant.
I have extracted tabular data from an Excel/CSV file named "{filename}".
Column names: {list(df.columns)}
Raw records: {json.dumps(raw_records, default=str)}

Analyse this data and return a fully structured invoice/bill JSON.
Identify line items, totals, header info, taxes etc.
Return ONLY valid JSON — no markdown, no extra text."""

    client = get_client()
    response = client.chat.completions.create(
        model=VISION_MODEL,
        response_format={"type": "json_object"},
        messages=[{"role": "user", "content": prompt}],
        max_tokens=4096,
    )

    raw = response.choices[0].message.content.strip()
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)

    try:
        structured = json.loads(raw)
    except json.JSONDecodeError:
        structured = {
            "raw_records": raw_records,
            "note": "Could not auto-structure — raw records returned.",
        }

    return {
        "file_type": "excel",
        "filename": filename,
        "total_rows": len(df),
        "columns": list(df.columns),
        "data": structured,
    }


# ─────────────────────────────────────────────
# MAIN DISPATCHER
# ─────────────────────────────────────────────
async def extract_from_file(filename: str, contents: bytes) -> dict:
    if filename.endswith(".pdf"):
        return await _extract_pdf(contents, filename)
    elif filename.endswith((".jpg", ".jpeg", ".png")):
        return await _extract_image(contents, filename)
    elif filename.endswith((".csv", ".xls", ".xlsx")):
        return await _extract_excel(contents, filename)
    else:
        raise ValueError(f"Unsupported file type: {filename}")
