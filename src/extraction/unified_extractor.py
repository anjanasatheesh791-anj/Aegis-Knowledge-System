
from pathlib import Path
import json
from collections import Counter

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

OUTPUT_FILE = PROCESSED_DIR / "unified_extraction.jsonl"
SUMMARY_FILE = PROCESSED_DIR / "extraction_summary.json"

INPUT_FILES = {
    "pdf": "pdf_extraction.jsonl",
    "documents": "document_extraction.jsonl",
    "excel": "excel_extraction.jsonl",
    "images": "image_inventory.jsonl",
    "ocr": "ocr_extraction.jsonl"
}


def read_jsonl(file_path):
    records = []

    if not file_path.exists():
        print(f"WARNING: Missing file: {file_path.name}")
        return records

    with file_path.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue

            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                print(
                    f"Invalid JSON in {file_path.name}, "
                    f"line {line_number}"
                )

    return records


def get_location(record):
    if record.get("page_number"):
        return f"page {record['page_number']}"

    if record.get("sheet_name"):
        return f"sheet: {record['sheet_name']}"

    if record.get("location"):
        return record["location"]

    return "document location not specified by extractor"


def normalize_record(record, extraction_type):
    source_file = record.get("source_file", "unknown")
    source_path = record.get("source_path", source_file)

    method_defaults = {
        "pdf": "pymupdf_text",
        "documents": "format_specific_text_extraction",
        "excel": "openpyxl",
        "images": "image_metadata",
        "ocr": "tesseract_ocr"
    }

    normalized = {
        "source_file": source_file,
        "source_path": source_path,
        "file_type": record.get("file_type", ""),
        "source_location": get_location(record),
        "content": record.get("content"),
        "extraction_method": record.get(
            "extraction_method",
            method_defaults[extraction_type]
        ),
        "extraction_status": record.get(
            "extraction_status", "unknown"
        ),
        "extraction_type": extraction_type,
        "metadata": {}
    }

    # Preserve useful original fields that are not part of
    # the common structure.
    standard_fields = {
        "source_file", "source_path", "file_type",
        "content", "extraction_method", "extraction_status",
        "page_number", "sheet_name", "location"
    }

    for key, value in record.items():
        if key not in standard_fields:
            normalized["metadata"][key] = value

    if record.get("page_number"):
        normalized["page_number"] = record["page_number"]

    if record.get("sheet_name"):
        normalized["sheet_name"] = record["sheet_name"]

    return normalized


def main():
    all_records = []
    loaded_counts = {}

    for extraction_type, filename in INPUT_FILES.items():
        input_path = PROCESSED_DIR / filename
        records = read_jsonl(input_path)

        loaded_counts[filename] = len(records)

        for record in records:
            all_records.append(
                normalize_record(record, extraction_type)
            )

    # Merge OCR text into the corresponding PNG metadata
    # record instead of creating a duplicate image record.
    image_records = {
        record["source_path"]: record
        for record in all_records
        if record["extraction_type"] == "images"
    }

    merged_records = []

    for record in all_records:
        if record["extraction_type"] == "ocr":
            if record["file_type"] == "png":
                image_record = image_records.get(
                    record["source_path"]
                )

                if image_record:
                    image_record["ocr_content"] = record["content"]
                    image_record["ocr_extraction_status"] = (
                        record["extraction_status"]
                    )
                    image_record["ocr_method"] = (
                        record["extraction_method"]
                    )
                    continue

        merged_records.append(record)

    # Save unified extraction data.
    with OUTPUT_FILE.open("w", encoding="utf-8") as output:
        for record in merged_records:
            output.write(
                json.dumps(record, ensure_ascii=False) + "\n"
            )

    # Read inventory for dataset coverage information.
    inventory_path = PROCESSED_DIR / "document_inventory.json"
    inventory = []

    if inventory_path.exists():
        with inventory_path.open("r", encoding="utf-8") as file:
            inventory = json.load(file)

    extracted_paths = {
        record["source_path"]
        for record in merged_records
    }

    inventory_paths = {
        item["file_path"] for item in inventory
    }

    missing_from_extraction = sorted(
        inventory_paths - extracted_paths
    )

    type_counts = Counter(
        record["file_type"] for record in merged_records
    )

    summary = {
        "dataset_inventory_count": len(inventory),
        "unified_record_count": len(merged_records),
        "input_record_counts": loaded_counts,
        "records_by_file_type": dict(type_counts),
        "files_missing_from_extraction_records": (
            missing_from_extraction
        ),
        "output_file": str(OUTPUT_FILE.relative_to(PROJECT_ROOT)),
        "note": (
            "Image metadata is not image-content understanding. "
            "OCR text is separate from verified diagram relationships. "
            "Missing extraction outputs must be investigated."
        )
    }

    with SUMMARY_FILE.open("w", encoding="utf-8") as file:
        json.dump(summary, file, indent=4, ensure_ascii=False)

    print("\nUnified extraction completed.")
    print(f"Unified records: {len(merged_records)}")
    print(f"Dataset inventory files: {len(inventory)}")
    print(f"Files missing from extraction records: "
          f"{len(missing_from_extraction)}")
    print(f"Unified data: {OUTPUT_FILE}")
    print(f"Summary: {SUMMARY_FILE}")

    if missing_from_extraction:
        print("\nFiles requiring extraction or review:")
        for filename in missing_from_extraction:
            print(f"- {filename}")


if __name__ == "__main__":
    main()
