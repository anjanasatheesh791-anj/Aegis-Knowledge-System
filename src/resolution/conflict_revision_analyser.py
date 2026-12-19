import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "processed"

FACT_FILES = [
    DATA / "knowledge_facts.jsonl",
    DATA / "diagram_facts.jsonl",
]

def read_facts():
    facts = []
    for path in FACT_FILES:
        if path.exists():
            with path.open("r", encoding="utf-8") as file:
                facts.extend(json.loads(line) for line in file if line.strip())
    return facts


def write_jsonl(path, records):
    with path.open("w", encoding="utf-8") as file:
        for record in records:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")


def source_details(fact):
    return {
        "fact_id": fact.get("fact_id"),
        "source_file": fact.get("source_file"),
        "source_location": fact.get("source_location"),
        "evidence_text": fact.get("evidence_text"),
    }


def analyze_revisions(facts):
    revisions = defaultdict(dict)

    for fact in facts:
        entity_id = fact.get("entity_id", "")
        if not entity_id.startswith("REV:"):
            continue

        revision = entity_id.replace("REV:", "", 1)
        revisions[revision][fact.get("attribute")] = fact

    events = []

    for revision, fields in sorted(
        revisions.items(),
        key=lambda item: tuple(
            int(part) for part in item[0].split(".")
        ),
    ):
        summary_fact = fields.get("summary_of_changes")
        date_fact = fields.get("release_date")
        documents_fact = fields.get("related_documents")

        summary = str(summary_fact.get("value", "")) if summary_fact else ""
        date = str(date_fact.get("value", "")) if date_fact else ""

        if "planned" in date.lower() or "scheduled:" in summary.lower():
            status = "planned_not_confirmed_released"
        else:
            status = "released_as_recorded_in_revision_history"

        events.append({
            "revision": revision,
            "release_date": date,
            "status": status,
            "summary": summary,
            "related_documents": (
                documents_fact.get("value") if documents_fact else None
            ),
            "evidence": [
                source_details(f)
                for f in (date_fact, summary_fact, documents_fact)
                if f
            ],
        })

    return events


def analyze_known_revision_changes(facts):
    by_id = {fact.get("fact_id"): fact for fact in facts}
    findings = []

    def add_finding(category, description, fact_ids):
        evidence = [
            source_details(by_id[fact_id])
            for fact_id in fact_ids
            if fact_id in by_id
        ]
        findings.append({
            "category": category,
            "description": description,
            "fact_ids": [item["fact_id"] for item in evidence],
            "evidence": evidence,
        })

    # PS-04 was replaced by PS-04A at software revision 3.2.
    add_finding(
        "revision_dependent_change",
        (
            "The 180 bar PS-04 value applies before firmware 3.2. "
            "The PS-04A configuration uses 200 bar from firmware 3.2. "
            "These values describe different revision applicability and "
            "must not be reported as a direct conflict."
        ),
        ["F00369", "F00382", "F00383", "F00384", "F00452"],
    )

    # Revision 3.2.1 changed documentation, not alarm thresholds.
    add_finding(
        "documentation_correction",
        (
            "Revision 3.2.1 corrected Alarm A17 wording so it does not "
            "name one specific sensor. The revision history explicitly "
            "states that alarm thresholds were unchanged."
        ),
        ["F00455", "F00456"],
    )

    # Revision 3.3 is planned, not confirmed as released.
    add_finding(
        "planned_revision",
        (
            "Revision 3.3 is marked planned in the revision history. "
            "Its proposed diagnostics changes must not be treated as "
            "released system requirements."
        ),
        ["F00457", "F00458", "F00459"],
    )

    return findings


def detect_possible_conflicts(facts):
    groups = defaultdict(list)

    # These attributes can legitimately contain multiple values.
    excluded_attributes = {
        "statement",
        "wiring_connection",
    }

    for fact in facts:
        entity_id = fact.get("entity_id")
        attribute = fact.get("attribute")

        if not entity_id or not attribute:
            continue

        if attribute in excluded_attributes:
            continue

        groups[(entity_id, attribute)].append(fact)

    results = []

    for (entity_id, attribute), group in groups.items():
        distinct_values = {
            json.dumps(
                fact.get("value"),
                sort_keys=True,
                ensure_ascii=False
            )
            for fact in group
        }

        if len(distinct_values) <= 1:
            continue

        results.append({
            "status": "under_review",
            "classification": "possible_same_scope_disagreement",
            "entity_id": entity_id,
            "attribute": attribute,
            "values": [
                {
                    "value": fact.get("value"),
                    **source_details(fact),
                }
                for fact in group
            ],
            "reason": (
                "Different values were found for the same entity "
                "and attribute. Revision applicability and document "
                "authority must be checked before confirming a conflict."
            ),
        })

    return results


def main():
    facts = read_facts()

    revision_events = analyze_revisions(facts)
    revision_findings = analyze_known_revision_changes(facts)
    possible_conflicts = detect_possible_conflicts(facts)

    write_jsonl(DATA / "revision_events.jsonl", revision_events)
    write_jsonl(DATA / "revision_findings.jsonl", revision_findings)
    write_jsonl(DATA / "conflict_analysis.jsonl", possible_conflicts)

    summary = {
        "input_facts": len(facts),
        "revision_events": len(revision_events),
        "known_revision_findings": len(revision_findings),
        "possible_conflicts_for_review": len(possible_conflicts),
        "original_facts_modified": False,
        "outputs": [
            "revision_events.jsonl",
            "revision_findings.jsonl",
            "conflict_analysis.jsonl",
        ],
    }

    (DATA / "conflict_revision_summary.json").write_text(
        json.dumps(summary, indent=4, ensure_ascii=False),
        encoding="utf-8",
    )

    print("Conflict and revision analysis completed.")
    print(json.dumps(summary, indent=4))


if __name__ == "__main__":
    main()