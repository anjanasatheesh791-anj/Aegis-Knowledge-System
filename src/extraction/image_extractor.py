
from pathlib import Path
import json
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATASET_DIR = PROJECT_ROOT / "data" / "raw" / "aegis-dataset"
OUTPUT_DIR = PROJECT_ROOT / "data" / "processed"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "image_inventory.jsonl"


def extract_images():
    image_files = list(DATASET_DIR.rglob("*.png"))
    total_images = 0

    with OUTPUT_FILE.open("w", encoding="utf-8") as output:
        for file_path in image_files:
            print(f"Processing: {file_path.name}")

            try:
                with Image.open(file_path) as image:
                    record = {
                        "source_file": file_path.name,
                        "source_path": str(
                            file_path.relative_to(PROJECT_ROOT)
                        ),
                        "file_type": "png",
                        "image_width": image.width,
                        "image_height": image.height,
                        "image_format": image.format,
                        "image_mode": image.mode,
                        "extraction_method": "image_metadata",
                        "extraction_status": "success"
                    }

                output.write(
                    json.dumps(record, ensure_ascii=False) + "\n"
                )
                total_images += 1

            except Exception as error:
                print(f"Error processing {file_path.name}: {error}")

    print("\nImage inventory completed.")
    print(f"Images found: {len(image_files)}")
    print(f"Images processed: {total_images}")
    print(f"Output saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    extract_images()
