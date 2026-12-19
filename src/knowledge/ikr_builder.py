
import json
import re
from pathlib import Path
from collections import Counter

from src.knowledge.ikr_schema import create_fact


PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = PROJECT_ROOT / "data" / "processed" / "unified_extraction.jsonl"
OUTPUT_FILE = PROJECT_ROOT / "data" / "processed" / "knowledge_facts.jsonl"
SUMMARY_FILE = PROJECT_ROOT / "data" / "processed" / "ikr_summary.json"


def make_fact_id(number):
    """Create a predictable, unique ID for each generated fact."""
    return f"F{number:05d}"


def clean_attribute(value):
    """Convert a source field name into a consistent attribute name."""
    value = str(value).strip().lower()
    value = re.sub(r"[^a-z0-9]+", "_", value)
    return value.strip("_")


def excel_column_name(number):
    """Convert a column number into an Excel column name."""
    result = ""

    while number:
        number, remainder = divmod(number - 1, 26)
        result = chr(65 + remainder) + result

    return result


def read_unified_records():
    """Read all extracted document records from the JSONL file."""
    records = []

    with INPUT_FILE.open("r", encoding="utf-8") as file:
        for line in file:
            if line.strip():
                records.append(json.loads(line))

    return records


def add_fact(
    facts,
    source_record,
    entity_id,
    attribute,
    value,
    source_location,
    extraction_method,
    evidence_text,
    document_revision=None,
    effective_date=None,
    source_trust="normal",
):
    """Create and validate one IKR fact."""

    fact = create_fact(
        fact_id=make_fact_id(len(facts) + 1),
        entity_id=str(entity_id),
        attribute=attribute,
        value=value,
        source_file=source_record["source_file"],
        source_location=source_location,
        source_type=source_record["file_type"],
        document_revision=document_revision,
        effective_date=effective_date,
        extraction_method=extraction_method,
        confidence=None,
        conflict_status="unchecked",
        evidence_text=evidence_text,
    )

    # Preserve the original extraction information.
    fact["source_extraction_method"] = (
        source_record.get("ocr_method")
        or source_record.get("extraction_method")
    )
    fact["source_path"] = source_record.get("source_path")
    fact["source_trust"] = source_trust

    facts.append(fact)


def process_excel_record(record, facts):
    """Convert Excel rows into facts with exact cell locations."""

    content = record.get("content")

    if isinstance(content, str):
        content = json.loads(content)

    if not isinstance(content, list) or not content:
        return

    headers = content[0]
    source_file = record["source_file"]

    sheet_name = str(record.get("source_location", ""))
    sheet_name = sheet_name.replace("sheet:", "").strip()

    for row_number, row in enumerate(content[1:], start=2):

        if not isinstance(row, list) or not row:
            continue

        identifier = row[0]

        if identifier is None or not str(identifier).strip():
            continue

        if source_file == "component_register.xlsx":
            entity_id = str(identifier)

        elif source_file == "revision_history.xlsx":
            entity_id = f"REV:{identifier}"

        else:
            entity_id = f"ROW:{source_file}:{row_number}"

        for column_index, value in enumerate(row):

            if column_index == 0 or value is None:
                continue

            if column_index >= len(headers):
                continue

            header = headers[column_index]

            if header is None:
                continue

            attribute = clean_attribute(header)

            cell_reference = (
                f"{excel_column_name(column_index + 1)}{row_number}"
            )

            add_fact(
                facts=facts,
                source_record=record,
                entity_id=entity_id,
                attribute=attribute,
                value=value,
                source_location={
                    "sheet_name": sheet_name,
                    "cell_reference": cell_reference,
                },
                extraction_method="rule_based",
                evidence_text=f"{header}: {value}",
            )


def process_json_record(record, facts):
    """Convert JSON leaf values into facts with exact key paths."""

    content = record.get("content")

    if isinstance(content, str):
        content = json.loads(content)

    def walk_json(value, path_parts):

        if isinstance(value, dict):

            for key, child in value.items():
                walk_json(child, path_parts + [str(key)])

        elif isinstance(value, list):

            for index, child in enumerate(value):
                walk_json(child, path_parts + [str(index)])

        else:

            if value is None:
                return

            key_path = ".".join(path_parts)
            parent_path = ".".join(path_parts[:-1])

            # Preserve alarm identifiers as printed in the JSON.
            alarm_id = next(
                (
                    part for part in path_parts
                    if re.fullmatch(r"A\d+", part)
                ),
                None,
            )

            if alarm_id:
                entity_id = f"ALARM:{alarm_id}"
            else:
                entity_id = f"JSON:{parent_path or 'root'}"

            attribute = clean_attribute(key_path)

            add_fact(
                facts=facts,
                source_record=record,
                entity_id=entity_id,
                attribute=attribute,
                value=value,
                source_location={"key_path": key_path},
                extraction_method="rule_based",
                evidence_text=f"{key_path}: {value}",
            )

    walk_json(content, [])


def process_text_record(record, facts):
    """Convert extracted text lines into evidence statements."""

    content = record.get("content")

    # Image OCR text is stored separately from normal document text.
    if not isinstance(content, str) or not content.strip():
        content = record.get("ocr_content")

    if not isinstance(content, str) or not content.strip():
        return

    file_type = record["file_type"]
    source_file = record["source_file"]

    # PowerPoint extraction includes Slide N markers.
    if file_type == "pptx":

        current_slide = None

        for line in content.splitlines():

            line = line.strip()

            if not line:
                continue

            slide_match = re.match(
                r"Slide\s+(\d+):",
                line,
                re.IGNORECASE,
            )

            if slide_match:
                current_slide = int(slide_match.group(1))
                continue

            if current_slide is None:
                continue

            add_fact(
                facts=facts,
                source_record=record,
                entity_id=f"DOC:{source_file}:SLIDE:{current_slide}",
                attribute="statement",
                value=line,
                source_location={"slide_number": current_slide},
                extraction_method="rule_based",
                evidence_text=line,
            )

        return

    # Identify the original extraction method.
    original_method = str(
        record.get("ocr_method")
        or record.get("extraction_method")
        or ""
    ).lower()

    # Process other documents line by line.
    for paragraph_number, line in enumerate(
        content.splitlines(),
        start=1,
    ):

        line = line.strip()

        if not line:
            continue

        if file_type == "pdf":

            page_number = record.get("page_number")

            if page_number is None:
                continue

            source_location = {
                "page_number": int(page_number)
            }

            entity_id = (
                f"DOC:{source_file}:PAGE:{page_number}"
            )

        elif file_type in {"docx", "html"}:

            source_location = {
                "paragraph_number": paragraph_number
            }

            entity_id = (
                f"DOC:{source_file}:PARAGRAPH:{paragraph_number}"
            )

        elif file_type in {"png", "jpg", "jpeg"}:

            source_location = {
                "image_region": "full image; OCR text"
            }

            entity_id = f"IMAGE:{source_file}"

        else:
            continue

        # Identify whether this fact was extracted using OCR.
        if (
            file_type in {"png", "jpg", "jpeg"}
            or "ocr" in original_method
        ):
            extraction_method = "ocr"
        else:
            extraction_method = "rule_based"

        # Preserve low trust for unreviewed survey observations.
        source_trust = (
            "low"
            if source_file == "site_survey_notes.docx"
            else "normal"
        )

        add_fact(
            facts=facts,
            source_record=record,
            entity_id=entity_id,
            attribute="statement",
            value=line,
            source_location=source_location,
            extraction_method=extraction_method,
            evidence_text=line,
            source_trust=source_trust,
        )


def build_knowledge_facts():
    """Run the IKR-building pipeline and save the generated facts."""

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Unified extraction file not found: {INPUT_FILE}"
        )

    records = read_unified_records()
    facts = []

    # Process each extracted record according to its file type.
    for record in records:

        file_type = record.get("file_type")

        if file_type in {"xlsx", "xls"}:

            process_excel_record(record, facts)

        elif file_type == "json":

            process_json_record(record, facts)

        else:

            process_text_record(record, facts)

    # Save one JSON object per line.
    with OUTPUT_FILE.open("w", encoding="utf-8") as file:

        for fact in facts:

            file.write(
                json.dumps(
                    fact,
                    ensure_ascii=False,
                    default=str,
                ) + "\n"
            )

    # Calculate summary statistics.
    facts_by_type = Counter(
        fact["source_type"] for fact in facts
    )

    facts_by_method = Counter(
        fact["extraction_method"] for fact in facts
    )

    low_trust_count = sum(
        fact["source_trust"] == "low"
        for fact in facts
    )

    summary = {
        "input_record_count": len(records),
        "total_fact_count": len(facts),
        "facts_by_source_type": dict(facts_by_type),
        "facts_by_extraction_method": dict(facts_by_method),
        "low_trust_fact_count": low_trust_count,
        "output_file": str(
            OUTPUT_FILE.relative_to(PROJECT_ROOT)
        ),
        "note": (
            "Facts are preserved separately. This stage does not "
            "perform entity resolution or conflict resolution."
        ),
    }

    with SUMMARY_FILE.open("w", encoding="utf-8") as file:

        json.dump(
            summary,
            file,
            indent=4,
            ensure_ascii=False,
        )

    print("\nIKR building completed.")
    print("Input records:", len(records))
    print("Generated facts:", len(facts))
    print("Facts by source type:", dict(facts_by_type))
    print("Facts by extraction method:", dict(facts_by_method))
    print("Low-trust facts:", low_trust_count)
    print("Facts saved to:", OUTPUT_FILE)
    print("Summary saved to:", SUMMARY_FILE)


if __name__ == "__main__":
    build_knowledge_facts()
