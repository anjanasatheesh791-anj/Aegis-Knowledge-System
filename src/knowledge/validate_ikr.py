
import json
from collections import Counter

from src.knowledge.ikr_schema import validate_fact

INPUT_FILE = "data/processed/knowledge_facts.jsonl"


def validate_ikr_file():
    total_facts = 0
    valid_facts = 0
    errors = []
    fact_ids = []

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue

            total_facts += 1

            try:
                fact = json.loads(line)

                # Check whether this fact follows our IKR schema.
                validate_fact(fact)

                valid_facts += 1
                fact_ids.append(fact["fact_id"])

            except Exception as error:
                errors.append(
                    f"Line {line_number}: {error}"
                )

    # Check whether any fact IDs are repeated.
    id_counts = Counter(fact_ids)
    duplicate_ids = [
        fact_id for fact_id, count in id_counts.items()
        if count > 1
    ]

    print("\nIKR VALIDATION REPORT")
    print("---------------------")
    print("Total facts:", total_facts)
    print("Valid facts:", valid_facts)
    print("Invalid facts:", len(errors))
    print("Duplicate fact IDs:", len(duplicate_ids))

    if errors:
        print("\nVALIDATION ERRORS:")
        for error in errors:
            print(error)

    if duplicate_ids:
        print("\nDUPLICATE IDs:")
        for fact_id in duplicate_ids:
            print(fact_id)

    if not errors and not duplicate_ids:
        print("\nAll facts passed structural validation.")


if __name__ == "__main__":
    validate_ikr_file()
