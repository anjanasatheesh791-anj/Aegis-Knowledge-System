
from pathlib import Path
import json
from openpyxl import load_workbook

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATASET_DIR = PROJECT_ROOT / "data" / "raw" / "aegis-dataset"
OUTPUT_DIR = PROJECT_ROOT / "data" / "processed"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "excel_extraction.jsonl"


def extract_excel_files():
    excel_files = list(DATASET_DIR.rglob("*.xlsx"))
    total_sheets = 0

    with OUTPUT_FILE.open("w", encoding="utf-8") as output:
        for file_path in excel_files:
            print(f"Processing: {file_path.name}")

            try:
                workbook = load_workbook(
                    file_path,
                    data_only=False,
                    read_only=True
                )

                for sheet in workbook.worksheets:
                    rows = []

                    for row in sheet.iter_rows(values_only=True):
                        values = [
                            str(value) if value is not None else ""
                            for value in row
                        ]

                        if any(value.strip() for value in values):
                            rows.append(values)

                    record = {
                        "source_file": file_path.name,
                        "source_path": str(
                            file_path.relative_to(PROJECT_ROOT)
                        ),
                        "file_type": "xlsx",
                        "sheet_name": sheet.title,
                        "content": rows,
                        "row_count": len(rows),
                        "extraction_status": (
                            "success" if rows else "no_data_found"
                        )
                    }

                    output.write(
                        json.dumps(record, ensure_ascii=False) + "\n"
                    )

                    total_sheets += 1

                workbook.close()

            except Exception as error:
                print(f"Error processing {file_path.name}: {error}")

    print("\nExcel extraction completed.")
    print(f"Excel files found: {len(excel_files)}")
    print(f"Sheets processed: {total_sheets}")
    print(f"Output saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    extract_excel_files()
