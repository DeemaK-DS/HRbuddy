import os
import pdfplumber
from docx import Document
from PIL import Image
import pytesseract

def read_resume(file_path):
    """
    Reads text content from resume files (.pdf, .docx, .png, .jpg, .jpeg).
    Falls back to OCR for scanned or image-based documents.
    """
    if not os.path.exists(file_path):
        print(f"⚠️ File not found: {file_path}")
        return ""

    ext = os.path.splitext(file_path)[1].lower()
    text = ""

    try:
        # -------------------
        # 📄 PDF resumes
        # -------------------
        if ext == ".pdf":
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    # Fallback: OCR if no text found
                    if not page_text or len(page_text.strip()) < 20:
                        img = page.to_image(resolution=300).original
                        page_text = pytesseract.image_to_string(img)
                    text += (page_text or "") + "\n"

        # -------------------
        # 📘 DOCX resumes
        # -------------------
        elif ext == ".docx":
            doc = Document(file_path)
            text = "\n".join([p.text for p in doc.paragraphs])

        # -------------------
        # 🖼️ Image resumes (PNG, JPG, JPEG)
        # -------------------
        elif ext in [".png", ".jpg", ".jpeg"]:
            img = Image.open(file_path)
            text = pytesseract.image_to_string(img)

        else:
            print(f"⚠️ Unsupported file format: {ext}")

    except Exception as e:
        print(f"❌ Error reading file {file_path}: {e}")

    # Clean text
    text = text.strip().replace("\n", " ").replace("  ", " ")
    if not text:
        print(f"⚠️ No text extracted from {file_path}")

    return text
