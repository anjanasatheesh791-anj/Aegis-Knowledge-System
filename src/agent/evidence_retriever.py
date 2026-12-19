
import json
import re
from pathlib import Path
from collections import defaultdict

PROJECT_ROOT = Path(__file__).resolve().parents[2]

FACTS_FILE = PROJECT_ROOT / "data" / "processed" / "knowledge_facts.jsonl"
ENTITY_FILE = PROJECT_ROOT / "data" / "processed" / "entity_resolution.jsonl"

STOPWORDS = {
    "what", "is", "the", "a", "an", "of", "for", "in",
    "on", "to", "and", "or", "does", "do", "how", "which",
    "when", "where", "with", "by", "from", "tell", "me",
    "about", "please", "can", "be", "are", "was", "were"
}


def load_jsonl(file_path):
    """Load records from a JSONL file."""
    records = []

    with open(file_path, "r", encoding="utf-8-sig") as file:
        for line in file:
            if line.strip():
                records.append(json.loads(line))

    return records


def tokenize(text):
    """Convert text into searchable keywords."""
    words = re.findall(
        r"[a-z0-9]+(?:[-.][a-z0-9]+)*",
        str(text).lower()
    )

    return [
        word for word in words
        if word not in STOPWORDS and len(word) > 1
    ]


def build_entity_index(entity_records):
    """Connect canonical component IDs to the facts mentioning them."""
    index = defaultdict(set)

    for record in entity_records:
        if record.get("resolution_status") != "resolved":
            continue

        fact_id = record.get("fact_id")
        canonical_id = record.get("canonical_entity_id")

        if fact_id and canonical_id:
            index[canonical_id].add(fact_id)

    return index


def retrieve_evidence(question, top_k=5):
    """Retrieve relevant facts while preserving their source evidence."""

    if not question or not question.strip():
        return []

    facts = load_jsonl(FACTS_FILE)
    entity_records = load_jsonl(ENTITY_FILE)

    entity_index = build_entity_index(entity_records)

    query_words = set(tokenize(question))

    if not query_words:
        return []

    # Identify components mentioned in the question.
    matched_components = set()

    for record in entity_records:
        if record.get("resolution_status") != "resolved":
            continue

        matched_text = record.get("matched_text", "")
        canonical_id = record.get("canonical_entity_id", "")

        alias_words = set(tokenize(matched_text))
        component_words = set(tokenize(canonical_id))

        if alias_words and alias_words.issubset(query_words):
            matched_components.add(canonical_id)

        elif component_words and component_words.issubset(query_words):
            matched_components.add(canonical_id)

    # Identify facts associated with those components.
    related_fact_ids = set()

    for component in matched_components:
        related_fact_ids.update(entity_index.get(component, set()))

    results = []

    for fact in facts:
        fact_id = fact.get("fact_id", "")

        searchable_text = " ".join([
            str(fact.get("attribute", "")),
            str(fact.get("value", "")),
            str(fact.get("evidence_text", "")),
            str(fact.get("source_file", "")),
            str(fact.get("entity_id", ""))
        ])

        fact_words = set(tokenize(searchable_text))

        keyword_matches = query_words.intersection(fact_words)

        score = len(keyword_matches)

                # Prioritize explicit statements that information is not specified.
        question_text = question.lower()
        fact_text = searchable_text.lower()

        missing_information_terms = [
            "calibration interval",
            "maintenance interval",
            "replacement interval"
        ]

        if any(term in question_text for term in missing_information_terms):
            if "no calibration interval is specified" in fact_text:
                score += 10

        # Give additional relevance to facts mentioning
        # components identified in the question.
        if fact_id in related_fact_ids:
            score += 3

        if score == 0:
            continue

        results.append({
            "fact_id": fact_id,
            "score": score,
            "value": fact.get("value"),
            "attribute": fact.get("attribute"),
            "evidence_text": fact.get("evidence_text"),
            "source_file": fact.get("source_file"),
            "source_location": fact.get("source_location"),
            "document_revision": fact.get("document_revision"),
            "effective_date": fact.get("effective_date"),
            "extraction_method": fact.get("extraction_method")
        })

    results.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    return results[:top_k]


if __name__ == "__main__":
    print("Aegis Evidence Retrieval")
    print("-----------------------")

    question = input("Enter your question: ")

    results = retrieve_evidence(question)

    if not results:
        print("\nNo matching evidence found.")
    else:
        print(f"\nRetrieved {len(results)} evidence records:\n")

        for result in results:
            print("Fact ID:", result["fact_id"])
            print("Relevance score:", result["score"])
            print("Information:", result["value"])
            print("Source:", result["source_file"])
            print("Location:", result["source_location"])
            print("Evidence:", result["evidence_text"])
            print("-" * 50)
