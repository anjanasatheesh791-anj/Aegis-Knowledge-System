
from pathlib import Path
import json
import fitz

# Project root
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Dataset directory
DATASET_DIR = PROJECT_ROOT / "data" / "raw" / "aegis-dataset"

# Output directory
OUTPUT_DIR = PROJECT_ROOT / "data" / "processed"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "pdf_extraction.jsonl"


def extract_pdfs():
    pdf_files = list(DATASET_DIR.rglob("*.pdf"))

    total_pages = 0
    empty_pages = 0

    with OUTPUT_FILE.open("w", encoding="utf-8") as output:

        for pdf_path in pdf_files:
            print(f"Processing: {pdf_path.name}")

            try:
                document = fitz.open(pdf_path)

                for page_number, page in enumerate(document, start=1):
                    text = page.get_text("text").strip()

                    record = {
                        "source_file": pdf_path.name,
                        "source_path": str(
                            pdf_path.relative_to(PROJECT_ROOT)
                        ),
                        "file_type": "pdf",
                        "page_number": page_number,
                        "content": text,
                        "character_count": len(text),
                        "extraction_status": (
                            "success" if text else "no_text_found"
                        )
                    }

                    output.write(
                        json.dumps(record, ensure_ascii=False) + "\n"
                    )

                    total_pages += 1

                    if not text:
                        empty_pages += 1

                document.close()

            except Exception as error:
                print(f"Error processing {pdf_path.name}: {error}")

    print("\nPDF extraction completed.")
    print(f"PDF files found: {len(pdf_files)}")
    print(f"Pages processed: {total_pages}")
    print(f"Pages without extractable text: {empty_pages}")
    print(f"Output saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    extract_pdfs()
