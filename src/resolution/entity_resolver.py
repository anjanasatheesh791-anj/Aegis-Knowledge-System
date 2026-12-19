
import json
import re
from pathlib import Path
from collections import Counter

from openpyxl import load_workbook


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

REGISTER_FILE = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "aegis-dataset"
    / "reference"
    / "component_register.xlsx"
)

INPUT_FILES = [
    PROJECT_ROOT / "data" / "processed" / "knowledge_facts.jsonl",
    PROJECT_ROOT / "data" / "processed" / "diagram_facts.jsonl",
]

OUTPUT_DIR = PROJECT_ROOT / "data" / "processed"

OUTPUT_FILE = OUTPUT_DIR / "entity_resolution.jsonl"
SUMMARY_FILE = OUTPUT_DIR / "entity_resolution_summary.json"


# Generic aliases must not be resolved without context.
AMBIGUOUS_ALIASES = {"controller"}


# --------------------------------------------------
# NAME NORMALIZATION
# --------------------------------------------------

def normalize_name(name):
    """
    Ignore differences in capitalization, spaces,
    hyphens, underscores and punctuation.
    """
    return re.sub(r"[^A-Z0-9]", "", str(name).upper())


def make_alias_pattern(alias):
    """
    Create a pattern that accepts formatting variations.

    Example:
        IV-21
        IV21
        IV 21
    """
    parts = re.findall(r"[A-Za-z0-9]+", alias)

    if not parts:
        return None

    expression = r"[\s._/-]*".join(
        re.escape(part) for part in parts
    )

    return re.compile(
        r"(?<![A-Za-z0-9])"
        + expression
        + r"(?![A-Za-z0-9])",
        re.IGNORECASE,
    )


# --------------------------------------------------
# LOAD VERIFIED ALIASES
# --------------------------------------------------

def load_alias_registry():
    """
    Read canonical IDs, common names and aliases
    directly from the official Component Register.
    """

    if not REGISTER_FILE.exists():
        raise FileNotFoundError(
            f"Component register not found: {REGISTER_FILE}"
        )

    workbook = load_workbook(
        REGISTER_FILE,
        read_only=True,
        data_only=True,
    )

    sheet = workbook["Components"]

    alias_registry = {}
    patterns = []

    for row_number, row in enumerate(
        sheet.iter_rows(min_row=2, values_only=True),
        start=2,
    ):
        component_id = row[0]
        common_name = row[1]
        known_aliases = row[2]

        if not component_id:
            continue

        canonical_id = str(component_id).strip()

        # Component ID and official common name.
        names = [
            (canonical_id, f"A{row_number}"),
            (str(common_name).strip(), f"B{row_number}")
            if common_name else None,
        ]

        # Explicit aliases from the register.
        if known_aliases:
            for alias in str(known_aliases).split(";"):
                alias = alias.strip()

                if alias and alias != "—":
                    names.append((alias, f"C{row_number}"))

        for item in names:
            if item is None:
                continue

            alias, evidence_cell = item
            normalized = normalize_name(alias)

            if not normalized:
                continue

            # Do not automatically resolve generic terms.
            if normalized in {
                normalize_name(x)
                for x in AMBIGUOUS_ALIASES
            }:
                continue

            entry = {
                "canonical_entity_id": canonical_id,
                "original_alias": alias,
                "register_source": "component_register.xlsx",
                "register_sheet": "Components",
                "register_cell": evidence_cell,
            }

            existing = alias_registry.get(normalized)

            if existing is None:
                alias_registry[normalized] = entry

                pattern = make_alias_pattern(alias)

                if pattern:
                    patterns.append((alias, pattern, entry))

            elif (
                existing["canonical_entity_id"]
                != canonical_id
            ):
                raise ValueError(
                    f"Alias collision: {alias} maps to multiple "
                    f"components: "
                    f"{existing['canonical_entity_id']} and "
                    f"{canonical_id}"
                )

    workbook.close()

    # Longest aliases are checked first.
    patterns.sort(
        key=lambda item: len(item[0]),
        reverse=True,
    )

    return alias_registry, patterns


# --------------------------------------------------
# RESOLVE A SINGLE NAME
# --------------------------------------------------

def resolve_name(name, alias_registry):
    """
    Resolve an exact name or identifier.

    Returns:
        resolved
        ambiguous
        unknown
    """

    normalized = normalize_name(name)

    if not normalized:
        return {
            "status": "unknown",
            "canonical_entity_id": None,
        }

    if normalized in {
        normalize_name(x)
        for x in AMBIGUOUS_ALIASES
    }:
        return {
            "status": "ambiguous",
            "canonical_entity_id": None,
            "reason": "Generic name requires context.",
        }

    entry = alias_registry.get(normalized)

    if entry is None:
        return {
            "status": "unknown",
            "canonical_entity_id": None,
        }

    return {
        "status": "resolved",
        "canonical_entity_id": entry["canonical_entity_id"],
        "evidence": entry,
    }


# --------------------------------------------------
# READ EXISTING FACTS
# --------------------------------------------------

def read_facts():
    facts = []

    for file_path in INPUT_FILES:
        if not file_path.exists():
            print(f"Warning: Missing input file: {file_path.name}")
            continue

        with file_path.open(
            "r",
            encoding="utf-8",
        ) as file:
            for line in file:
                if line.strip():
                    facts.append(json.loads(line))

    return facts


# --------------------------------------------------
# FIND ALIASES IN FACTS
# --------------------------------------------------

def process_facts(facts, patterns):
    """
    Find verified component names in existing fact fields.

    Original facts are never modified.
    """

    results = []
    seen = set()

    searchable_fields = [
        "entity_id",
        "attribute",
        "value",
        "evidence_text",
    ]

    for fact in facts:

        for field in searchable_fields:
            text = fact.get(field)

            if not isinstance(text, str) or not text:
                continue

            occupied_spans = []

            for alias, pattern, entry in patterns:

                for match in pattern.finditer(text):

                    # Avoid counting a shorter alias inside
                    # an already matched longer alias.
                    if any(
                        match.start() < end
                        and match.end() > start
                        for start, end in occupied_spans
                    ):
                        continue

                    occupied_spans.append(
                        (match.start(), match.end())
                    )

                    key = (
                        fact.get("fact_id"),
                        field,
                        match.start(),
                        entry["canonical_entity_id"],
                    )

                    if key in seen:
                        continue

                    seen.add(key)

                    results.append({
                        "fact_id": fact.get("fact_id"),
                        "original_entity_id": fact.get("entity_id"),
                        "matched_field": field,
                        "matched_text": match.group(),
                        "canonical_entity_id": (
                            entry["canonical_entity_id"]
                        ),
                        "resolution_status": "resolved",
                        "original_source_file": (
                            fact.get("source_file")
                        ),
                        "original_source_location": (
                            fact.get("source_location")
                        ),
                        "alias_evidence": {
                            "source_file": (
                                entry["register_source"]
                            ),
                            "sheet": entry["register_sheet"],
                            "cell": entry["register_cell"],
                            "canonical_entity_id": (
                                entry["canonical_entity_id"]
                            ),
                        },
                    })

    return results


# --------------------------------------------------
# TEST REQUIRED RESOLUTION CASES
# --------------------------------------------------

def run_tests(alias_registry):
    tests = [
        ("Hydraulic Unit", "HPU", "resolved"),
        ("IV21", "IV-21", "resolved"),
        ("PS-40", "PS-40", "resolved"),
        ("UNKNOWN-99", None, "unknown"),
        ("Controller", None, "ambiguous"),
    ]

    print("\n=== ENTITY RESOLUTION TESTS ===")

    passed = 0

    for input_name, expected_id, expected_status in tests:

        result = resolve_name(input_name, alias_registry)

        success = (
            result["status"] == expected_status
            and result["canonical_entity_id"] == expected_id
        )

        print(
            f"{'PASS' if success else 'FAIL'} | "
            f"{input_name} | "
            f"{result['status']} | "
            f"{result['canonical_entity_id']}"
        )

        if success:
            passed += 1

    # Explicitly test that similar identifiers stay separate.
    ps04 = resolve_name("PS-04", alias_registry)
    ps04a = resolve_name("PS-04A", alias_registry)
    ps40 = resolve_name("PS-40", alias_registry)

    separate = (
        ps04["canonical_entity_id"] == "PS-04"
        and ps04a["canonical_entity_id"] == "PS-04A"
        and ps40["canonical_entity_id"] == "PS-40"
        and len({
            ps04["canonical_entity_id"],
            ps04a["canonical_entity_id"],
            ps40["canonical_entity_id"],
        }) == 3
    )

    print(
        f"{'PASS' if separate else 'FAIL'} | "
        "PS-04 / PS-04A / PS-40 remain separate"
    )

    if separate:
        passed += 1

    print(f"\nTests passed: {passed}/6")

    if passed != 6:
        raise RuntimeError(
            "Entity resolution tests failed. "
            "Review the alias registry before proceeding."
        )


# --------------------------------------------------
# MAIN
# --------------------------------------------------

def main():

    print("Loading official component aliases...")

    alias_registry, patterns = load_alias_registry()

    print("Verified alias entries:", len(alias_registry))

    run_tests(alias_registry)

    print("\nReading existing IKR and diagram facts...")

    facts = read_facts()

    print("Input facts:", len(facts))

    results = process_facts(facts, patterns)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with OUTPUT_FILE.open(
        "w",
        encoding="utf-8",
    ) as file:
        for result in results:
            file.write(
                json.dumps(result, ensure_ascii=False) + "\n"
            )

    counts = Counter(
        result["canonical_entity_id"]
        for result in results
    )

    summary = {
        "input_fact_count": len(facts),
        "resolved_mentions": len(results),
        "resolved_components": dict(counts),
        "alias_registry_entries": len(alias_registry),
        "original_facts_modified": False,
        "alias_evidence_source": "component_register.xlsx",
        "output_file": str(OUTPUT_FILE),
    }

    SUMMARY_FILE.write_text(
        json.dumps(summary, indent=4),
        encoding="utf-8",
    )

    print("\n=== ENTITY RESOLUTION COMPLETED ===")
    print("Resolved mentions:", len(results))
    print("Output:", OUTPUT_FILE)
    print("Summary:", SUMMARY_FILE)
    print("Original facts modified: No")


if __name__ == "__main__":
    main()
