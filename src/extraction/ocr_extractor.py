
from pathlib import Path
import json
import fitz
import pytesseract
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATASET_DIR = PROJECT_ROOT / "data" / "raw" / "aegis-dataset"
OUTPUT_DIR = PROJECT_ROOT / "data" / "processed"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "ocr_extraction.jsonl"

# Direct path to the installed Tesseract application
pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)


def extract_png_images(output):
    image_files = list(DATASET_DIR.rglob("*.png"))

    for file_path in image_files:
        print(f"OCR image: {file_path.name}")

        try:
            with Image.open(file_path) as image:
                text = pytesseract.image_to_string(
                    image,
                    lang="eng"
                )

            record = {
                "source_file": file_path.name,
                "source_path": str(file_path.relative_to(PROJECT_ROOT)),
                "file_type": "png",
                "location": "image",
                "content": text.strip(),
                "extraction_method": "tesseract_ocr",
                "extraction_status": (
                    "success" if text.strip() else "no_text_found"
                )
            }

            output.write(json.dumps(record, ensure_ascii=False) + "\n")

        except Exception as error:
            print(f"Error processing {file_path.name}: {error}")


def extract_scanned_pdfs(output):
    pdf_files = list(DATASET_DIR.rglob("*.pdf"))

    for file_path in pdf_files:
        print(f"Checking PDF: {file_path.name}")

        try:
            document = fitz.open(file_path)

            for page_number, page in enumerate(document, start=1):
                existing_text = page.get_text("text").strip()

                # OCR only pages without extractable text
                if existing_text:
                    continue

                pix = page.get_pixmap(
                    matrix=fitz.Matrix(2, 2),
                    alpha=False
                )

                image = Image.frombytes(
                    "RGB",
                    [pix.width, pix.height],
                    pix.samples
                )

                text = pytesseract.image_to_string(
                    image,
                    lang="eng"
                )

                record = {
                    "source_file": file_path.name,
                    "source_path": str(file_path.relative_to(PROJECT_ROOT)),
                    "file_type": "pdf",
                    "page_number": page_number,
                    "location": f"page {page_number}",
                    "content": text.strip(),
                    "extraction_method": "tesseract_ocr",
                    "extraction_status": (
                        "success" if text.strip() else "no_text_found"
                    )
                }

                output.write(json.dumps(record, ensure_ascii=False) + "\n")

            document.close()

        except Exception as error:
            print(f"Error processing {file_path.name}: {error}")


def main():
    with OUTPUT_FILE.open("w", encoding="utf-8") as output:
        extract_png_images(output)
        extract_scanned_pdfs(output)

    print("\nOCR extraction completed.")
    print(f"Output saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
