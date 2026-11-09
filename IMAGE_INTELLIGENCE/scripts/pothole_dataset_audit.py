from pathlib import Path
from PIL import Image
from collections import Counter
import hashlib
import csv

ROOT = Path("IMAGE_INTELLIGENCE/dataset_sources/pothole")

folders = {
    "potholes": ROOT / "potholes",
    "normal": ROOT / "normal"
}

results = []
hashes = {}
corrupt = []
duplicates = []

for category, folder in folders.items():
    for path in folder.glob("*"):
        if not path.is_file():
            continue

        try:
            with Image.open(path) as img:
                img.verify()

            with Image.open(path) as img:
                width, height = img.size
                image_format = img.format

            digest = hashlib.sha256(path.read_bytes()).hexdigest()

            if digest in hashes:
                duplicates.append((str(path), hashes[digest]))
            else:
                hashes[digest] = str(path)

            results.append([
                category, path.name, width, height,
                image_format, digest
            ])

        except Exception:
            corrupt.append(str(path))

output = ROOT / "pothole_audit_report.csv"

with open(output, "w", newline="", encoding="utf-8") as file:
    writer = csv.writer(file)
    writer.writerow([
        "category", "filename", "width", "height",
        "format", "sha256"
    ])
    writer.writerows(results)

print("Images inspected:", len(results))
print("Corrupt images:", len(corrupt))
print("Duplicate copies:", len(duplicates))
print("Audit report:", output)

print("\nDUPLICATE IMAGE DETAILS")

for duplicate, original in duplicates:
    print("Duplicate:", duplicate)
    print("Original: ", original)
    print("-" * 50)