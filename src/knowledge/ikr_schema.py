
import math
import unittest


# Fields that every fact must contain.
REQUIRED_FIELDS = {
    "fact_id",
    "entity_id",
    "attribute",
    "value",
    "source_file",
    "source_location",
    "source_type",
    "document_revision",
    "effective_date",
    "extraction_method",
    "confidence",
    "conflict_status",
}

# Only these extraction methods are accepted.
VALID_EXTRACTION_METHODS = {
    "rule_based",
    "ocr",
    "llm",
    "manual",
}

# Preserve the existing conflict-status values.
VALID_CONFLICT_STATUSES = {
    "unchecked",
    "no_conflict",
    "conflict_detected",
    "under_review",
}


def has_meaningful_value(value):
    """
    Check whether a fact value contains actual information.

    Empty strings, None, and empty collections are rejected.
    Numbers including zero and boolean values are accepted.
    """
    if value is None:
        return False

    if isinstance(value, str):
        return bool(value.strip())

    if isinstance(value, (list, tuple, dict, set)):
        return len(value) > 0

    return True


def validate_source_location(source_type, location):
    """
    Validate structured source-location information.

    Examples:
    PDF:   {"page_number": 3}
    Excel: {"sheet_name": "Components",
            "cell_reference": "B12"}
    PPTX:  {"slide_number": 4}
    DOCX:  {"section": "Maintenance"}
    PNG:   {"image_region": "upper-left component"}
    """

    if not isinstance(location, dict) or not location:
        raise ValueError(
            "source_location must be a non-empty dictionary."
        )

    source_type = source_type.lower().strip()

    if source_type == "pdf":
        if location.get("page_number") is None:
            raise ValueError(
                "PDF source_location must include page_number."
            )

    elif source_type in {"xlsx", "xls"}:
        if not location.get("sheet_name"):
            raise ValueError(
                "Excel source_location must include sheet_name."
            )

        if not location.get("cell_reference"):
            raise ValueError(
                "Excel source_location must include cell_reference."
            )

    elif source_type == "pptx":
        if location.get("slide_number") is None:
            raise ValueError(
                "PowerPoint source_location must include slide_number."
            )

    elif source_type in {"docx", "html"}:
        if not (
            location.get("section")
            or location.get("heading")
            or location.get("paragraph_number") is not None
        ):
            raise ValueError(
                "Word/HTML source_location must include a section, "
                "heading, or paragraph_number."
            )

    elif source_type in {"png", "jpg", "jpeg"}:
        if not (
            location.get("image_region")
            or location.get("coordinates")
            or location.get("bounding_box")
        ):
            raise ValueError(
                "Image source_location must include image_region, "
                "coordinates, or bounding_box."
            )

    elif source_type == "json":
        if not location.get("key_path"):
            raise ValueError(
                "JSON source_location must include key_path."
            )


def validate_fact(fact):
    """
    Validate one IKR fact.

    Returns True if the fact is valid.
    Raises ValueError if validation fails.
    """

    if not isinstance(fact, dict):
        raise ValueError("Fact must be a dictionary.")

    # Check that every required field exists.
    missing_fields = REQUIRED_FIELDS - fact.keys()

    if missing_fields:
        raise ValueError(
            f"Missing required fields: {sorted(missing_fields)}"
        )

    # Required identifier and source fields must be non-empty strings.
    string_fields = {
        "fact_id",
        "entity_id",
        "attribute",
        "source_file",
        "source_type",
    }

    for field in string_fields:
        value = fact[field]

        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                f"{field} must be a non-empty string."
            )

    # A fact must contain a meaningful value.
    if not has_meaningful_value(fact["value"]):
        raise ValueError(
            "Fact value cannot be empty or None."
        )

    # Validate structured provenance.
    validate_source_location(
        fact["source_type"],
        fact["source_location"]
    )

    # Optional revision information may be unknown.
    for field in ("document_revision", "effective_date"):
        value = fact[field]

        if value is not None and (
            not isinstance(value, str) or not value.strip()
        ):
            raise ValueError(
                f"{field} must be a non-empty string or None."
            )

    # Validate extraction method.
    if fact["extraction_method"] not in VALID_EXTRACTION_METHODS:
        raise ValueError(
            "Invalid extraction_method. Allowed values: "
            f"{sorted(VALID_EXTRACTION_METHODS)}"
        )

    # Confidence can be unknown.
    # If provided, it must be a finite number between 0 and 1.
    confidence = fact["confidence"]

    if confidence is not None:
        if (
            isinstance(confidence, bool)
            or not isinstance(confidence, (int, float))
            or not math.isfinite(confidence)
            or not 0 <= confidence <= 1
        ):
            raise ValueError(
                "confidence must be None or a finite number "
                "between 0 and 1."
            )

    # Validate conflict status.
    if fact["conflict_status"] not in VALID_CONFLICT_STATUSES:
        raise ValueError(
            "Invalid conflict_status. Allowed values: "
            f"{sorted(VALID_CONFLICT_STATUSES)}"
        )

    # Evidence is optional, but if supplied it must be meaningful text.
    evidence = fact.get("evidence_text")

    if evidence is not None:
        if not isinstance(evidence, str) or not evidence.strip():
            raise ValueError(
                "evidence_text must be meaningful text or None."
            )

    return True


def create_fact(
    fact_id,
    entity_id,
    attribute,
    value,
    source_file,
    source_location,
    source_type,
    document_revision=None,
    effective_date=None,
    extraction_method="rule_based",
    confidence=None,
    conflict_status="unchecked",
    evidence_text=None,
):
    """
    Create and validate one IKR fact.

    Returns a validated dictionary.
    """

    fact = {
        "fact_id": fact_id,
        "entity_id": entity_id,
        "attribute": attribute,
        "value": value,
        "source_file": source_file,
        "source_location": source_location,
        "source_type": source_type,
        "document_revision": document_revision,
        "effective_date": effective_date,
        "extraction_method": extraction_method,
        "confidence": confidence,
        "conflict_status": conflict_status,
        "evidence_text": evidence_text,
    }

    validate_fact(fact)

    return fact


# -------------------------------------------------
# BASIC SCHEMA TESTS
# Run this module directly to execute these tests.
# -------------------------------------------------

class TestIKRSchema(unittest.TestCase):

    def setUp(self):
        self.valid_fact = {
            "fact_id": "F001",
            "entity_id": "E001",
            "attribute": "component_type",
            "value": "Hydraulic pump",
            "source_file": "maintenance_manual.pdf",
            "source_location": {"page_number": 5},
            "source_type": "pdf",
            "document_revision": None,
            "effective_date": None,
            "extraction_method": "rule_based",
            "confidence": None,
            "conflict_status": "unchecked",
            "evidence_text": "Hydraulic pump details...",
        }

    def test_valid_fact_creation(self):
        fact = create_fact(**self.valid_fact)
        self.assertEqual(fact["fact_id"], "F001")

    def test_missing_required_field(self):
        fact = self.valid_fact.copy()
        del fact["fact_id"]

        with self.assertRaises(ValueError):
            validate_fact(fact)

    def test_empty_essential_field(self):
        fact = self.valid_fact.copy()
        fact["entity_id"] = "   "

        with self.assertRaises(ValueError):
            validate_fact(fact)

    def test_invalid_confidence(self):
        fact = self.valid_fact.copy()
        fact["confidence"] = 1.5

        with self.assertRaises(ValueError):
            validate_fact(fact)

    def test_invalid_conflict_status(self):
        fact = self.valid_fact.copy()
        fact["conflict_status"] = "resolved_automatically"

        with self.assertRaises(ValueError):
            validate_fact(fact)

    def test_invalid_extraction_method(self):
        fact = self.valid_fact.copy()
        fact["extraction_method"] = "unknown_method"

        with self.assertRaises(ValueError):
            validate_fact(fact)

    def test_missing_optional_revision_information(self):
        fact = self.valid_fact.copy()
        fact["document_revision"] = None
        fact["effective_date"] = None

        self.assertTrue(validate_fact(fact))

    def test_pdf_source_location(self):
        fact = self.valid_fact.copy()
        fact["source_location"] = {"page_number": 5}

        self.assertTrue(validate_fact(fact))

    def test_excel_source_location(self):
        fact = self.valid_fact.copy()
        fact["source_type"] = "xlsx"
        fact["source_file"] = "component_register.xlsx"
        fact["source_location"] = {
            "sheet_name": "Components",
            "cell_reference": "B12"
        }

        self.assertTrue(validate_fact(fact))


if __name__ == "__main__":
    unittest.main(verbosity=2)
