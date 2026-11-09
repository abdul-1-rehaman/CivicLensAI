from pathlib import Path
import shutil
import csv

ROOT = Path("IMAGE_INTELLIGENCE/dataset_sources/pothole")
REPORT = ROOT / "pothole_quality_audit.csv"
REVIEW = ROOT / "quality_review"
REJECTED = Path("IMAGE_INTELLIGENCE/rejected_datasets/pothole")

DESTINATIONS = {
    "Possibly blurry": REJECTED / "blurry",
    "Low resolution": REJECTED / "low_resolution"
}

for folder in DESTINATIONS.values():
    folder.mkdir(parents=True, exist_ok=True)

moved = 0

with open(REPORT, newline="", encoding="utf-8") as file:
    reader = csv.DictReader(file)

    for row in reader:
        reasons = row["Reason"].split("; ")
        source = ROOT / row["Category"] / row["Filename"]

        for reason, destination in DESTINATIONS.items():
            if reason in reasons and source.exists():
                target = destination / f'{row["Category"]}_{source.name}'
                shutil.move(str(source), str(target))
                moved += 1
                break

print("Rejected images moved:", moved)
print("Rejected folder:", REJECTED)