import re
import cv2
import numpy as np
import pytesseract
from PIL import Image
import easyocr

# OCR Reader
reader = easyocr.Reader(["en"])


# -------------------------------
# 🔥 IMAGE PREPROCESSING
# -------------------------------
def preprocess_image(image):
    img = np.array(image)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    thresh = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY)[1]
    return thresh


# -------------------------------
# 🔥 OCR FUNCTION
# -------------------------------
def extract_text(image):
    processed = preprocess_image(image)

    # EasyOCR (better)
    results = reader.readtext(processed)
    text = " ".join([res[1] for res in results])

    return text


# -------------------------------
# 🔥 SMART PARSER
# -------------------------------
def parse_invoice(text):
    data = {}

    lines = text.split("\n")

    # Basic Fields
    for line in lines:
        line = line.strip()

        if "hospital" in line.lower():
            data["company"] = line

        if "road" in line.lower() or "address" in line.lower():
            data["address"] = line

        if "tel" in line.lower():
            data["phone"] = re.sub(r"[^\d+]", "", line)

        if "bill" in line.lower():
            nums = re.findall(r"\d+", line)
            if nums:
                data["bill_no"] = nums[0]

        if "date" in line.lower():
            match = re.search(r"\d{2}-\d{2}-\d{4}", line)
            if match:
                data["date"] = match.group()

        if "cash" in line.lower():
            data["payment"] = "Cash"

    # -------------------------------
    # 📌 ITEMS
    # -------------------------------
    items = []

    for line in lines:
        parts = line.split()

        if len(parts) >= 4:
            numbers = [p for p in parts if re.match(r"\d+(\.\d+)?", p)]

            if len(numbers) >= 2:
                try:
                    items.append(
                        {
                            "item": " ".join(parts[:-3]),
                            "qty": int(float(numbers[0])),
                            "rate": float(numbers[1]),
                            "amount": float(numbers[-1]),
                        }
                    )
                except:
                    pass

    data["items"] = items

    # -------------------------------
    # 📌 TOTAL
    # -------------------------------
    for line in lines:
        if "total" in line.lower():
            nums = re.findall(r"\d+(\.\d+)?", line)
            if nums:
                data["total"] = float(nums[-1])

    return data
