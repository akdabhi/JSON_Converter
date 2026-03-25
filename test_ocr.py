from PIL import Image
import pytesseract

# Path to Tesseract
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# Load image
img = Image.open("test.jpeg")  # put your image here

# Extract text
text = pytesseract.image_to_string(img)

print(text)
