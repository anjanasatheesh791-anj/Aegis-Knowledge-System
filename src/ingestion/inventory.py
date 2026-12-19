
from pathlib import Path
import json

# Project root directory
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Original dataset location
DATASET_DIR = PROJECT_ROOT / "data" / "raw" / "aegis-dataset"

# Supported document formats
SUPPORTED_EXTENSIONS = {
    ".pdf", ".html", ".xlsx", ".docx",
    ".png", ".json", ".pptx"
}


def build_inventory():
    inventory = []

    for file_path in DATASET_DIR.rglob("*"):
        if file_path.is_file():
            inventory.append({
                "file_name": file_path.name,
                "file_path": str(file_path.relative_to(PROJECT_ROOT)),
                "extension": file_path.suffix.lower(),
                "category": file_path.parent.name,
                "supported": file_path.suffix.lower()
                in SUPPORTED_EXTENSIONS
            })

    return inventory


if __name__ == "__main__":
    documents = build_inventory()

    output_dir = PROJECT_ROOT / "data" / "processed"
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / "document_inventory.json"

    with output_file.open("w", encoding="utf-8") as file:
        json.dump(documents, file, indent=4)

    print(f"Total documents found: {len(documents)}")
    print(f"Inventory saved to: {output_file}")
