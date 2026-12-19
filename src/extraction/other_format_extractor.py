
from pathlib import Path
import json

from bs4 import BeautifulSoup
from docx import Document
from openpyxl import load_workbook
from pptx import Presentation

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATASET_DIR = PROJECT_ROOT / "data" / "raw" / "aegis-dataset"
OUTPUT_DIR = PROJECT_ROOT / "data" / "processed"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "other_extraction.jsonl"


def save_record(output, source_path, file_type, location, content):
    content = str(content).strip()

    if not content:
        return

    record = {
        "source_file": source_path.name,
        "source_path": str(source_path.relative_to(PROJECT_ROOT)),
        "file_type": file_type,
        "location": location,
        "content": content,
        "character_count": len(content),
        "extraction_status": "success",
        "extraction_method": "deterministic"
    }

    output.write(json.dumps(record, ensure_ascii=False) + "\n")


def extract_html(path, output):
    soup = BeautifulSoup(path.read_text(encoding="utf-8", errors="replace"), "html.parser")

    for element in soup(["script", "style"]):
        element.decompose()

    save_record(
        output, path, "html", "document",
        soup.get_text(separator="\n", strip=True)
    )


def extract_docx(path, output):
    document = Document(path)

    for index, paragraph in enumerate(document.paragraphs, start=1):
        save_record(
            output, path, "docx", f"paragraph_{index}",
            paragraph.text
        )

    for table_index, table in enumerate(document.tables, start=1):
        for row_index, row in enumerate(table.rows, start=1):
            row_text = " | ".join(cell.text.strip() for cell in row.cells)

            save_record(
                output, path, "docx",
                f"table_{table_index}_row_{row_index}",
                row_text
            )


def extract_xlsx(path, output):
    workbook = load_workbook(path, read_only=True, data_only=False)

    for sheet in workbook.worksheets:
        for row_index, row in enumerate(sheet.iter_rows(values_only=True), start=1):
            values = [
                str(value) if value is not None else ""
                for value in row
            ]

            row_text = " | ".join(values)

            save_record(
                output, path, "xlsx",
                f"sheet_{sheet.title}_row_{row_index}",
                row_text
            )

    workbook.close()


def extract_json(path, output):
    data = json.loads(path.read_text(encoding="utf-8"))

    save_record(
        output, path, "json", "document",
        json.dumps(data, ensure_ascii=False, indent=2)
    )


def extract_pptx(path, output):
    presentation = Presentation(path)

    for slide_number, slide in enumerate(presentation.slides, start=1):
        for shape_index, shape in enumerate(slide.shapes, start=1):
            if shape.has_text_frame:
                save_record(
                    output, path, "pptx",
                    f"slide_{slide_number}_shape_{shape_index}",
                    shape.text
                )

            if shape.has_table:
                for row_index, row in enumerate(shape.table.rows, start=1):
                    row_text = " | ".join(
                        cell.text.strip() for cell in row.cells
                    )

                    save_record(
                        output, path, "pptx",
                        f"slide_{slide_number}_table_row_{row_index}",
                        row_text
                    )


def extract_all():
    handlers = {
        ".html": extract_html,
        ".docx": extract_docx,
        ".xlsx": extract_xlsx,
        ".json": extract_json,
        ".pptx": extract_pptx
    }

    processed_files = 0
    failed_files = 0

    with OUTPUT_FILE.open("w", encoding="utf-8") as output:
        for path in DATASET_DIR.rglob("*"):
            if not path.is_file():
                continue

            handler = handlers.get(path.suffix.lower())

            if handler is None:
                continue

            print(f"Processing: {path.name}")

            try:
                handler(path, output)
                processed_files += 1
            except Exception as error:
                failed_files += 1
                print(f"Error processing {path.name}: {error}")

    print("\nOther-format extraction completed.")
    print(f"Files processed: {processed_files}")
    print(f"Files with errors: {failed_files}")
    print(f"Output saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    extract_all()
