
from pathlib import Path
import json
from bs4 import BeautifulSoup
from docx import Document
from pptx import Presentation

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATASET_DIR = PROJECT_ROOT / "data" / "raw" / "aegis-dataset"
OUTPUT_DIR = PROJECT_ROOT / "data" / "processed"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "document_extraction.jsonl"


def extract_html(file_path):
    with file_path.open("r", encoding="utf-8", errors="ignore") as file:
        soup = BeautifulSoup(file.read(), "html.parser")
    return soup.get_text(separator="\n", strip=True)


def extract_docx(file_path):
    document = Document(file_path)
    return "\n".join(
        paragraph.text for paragraph in document.paragraphs
        if paragraph.text.strip()
    )


def extract_pptx(file_path):
    presentation = Presentation(file_path)
    slide_text = []

    for slide_number, slide in enumerate(presentation.slides, start=1):
        texts = [
            shape.text.strip()
            for shape in slide.shapes
            if shape.has_text_frame and shape.text.strip()
        ]

        if texts:
            slide_text.append(
                f"Slide {slide_number}:\n" + "\n".join(texts)
            )

    return "\n\n".join(slide_text)


def extract_json(file_path):
    with file_path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    return json.dumps(data, indent=2, ensure_ascii=False)


def extract_documents():
    extractors = {
        ".html": extract_html,
        ".docx": extract_docx,
        ".pptx": extract_pptx,
        ".json": extract_json
    }

    total_files = 0

    with OUTPUT_FILE.open("w", encoding="utf-8") as output:
        for extension, extractor in extractors.items():
            for file_path in DATASET_DIR.rglob(f"*{extension}"):
                print(f"Processing: {file_path.name}")

                try:
                    content = extractor(file_path)

                    record = {
                        "source_file": file_path.name,
                        "source_path": str(
                            file_path.relative_to(PROJECT_ROOT)
                        ),
                        "file_type": extension.lstrip("."),
                        "content": content,
                        "character_count": len(content),
                        "extraction_status": (
                            "success" if content else "no_text_found"
                        )
                    }

                    output.write(
                        json.dumps(record, ensure_ascii=False) + "\n"
                    )
                    total_files += 1

                except Exception as error:
                    print(f"Error processing {file_path.name}: {error}")

    print("\nDocument extraction completed.")
    print(f"Files processed: {total_files}")
    print(f"Output saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    extract_documents()
