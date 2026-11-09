from pathlib import Path
import csv
import shutil

ROOT = Path("IMAGE_INTELLIGENCE/dataset_sources/pothole")

REPORT = ROOT / "pothole_quality_audit.csv"
REVIEW = ROOT / "quality_review"

folders = {
    "Possibly blurry": REVIEW / "blurry",
    "Low resolution": REVIEW / "low_resolution"
}

for folder in folders.values():
    folder.mkdir(parents=True, exist_ok=True)

copied = set()

with open(REPORT, newline="", encoding="utf-8") as file:
    reader = csv.DictReader(file)

    for row in reader:
        reasons = row["Reason"].split("; ")

        for reason, destination in folders.items():
            if reason in reasons:
                source = ROOT / row["Category"] / row["Filename"]

                if source.exists() and source not in copied:
                    shutil.copy2(
                        source,
                        destination / f'{row["Category"]}_{source.name}'
                    )
                    copied.add(source)

print("Review preparation completed!")
print("Images copied:", len(copied))
print("Blurry folder:", folders["Possibly blurry"])
print("Low-resolution folder:", folders["Low resolution"])