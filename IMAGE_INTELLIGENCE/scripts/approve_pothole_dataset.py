
from pathlib import Path
import shutil

ROOT = Path("IMAGE_INTELLIGENCE/dataset_sources/pothole")
FINAL = Path("IMAGE_INTELLIGENCE/AI_FINAL/Pothole")

categories = {
    "potholes": FINAL / "potholes",
    "normal": FINAL / "normal"
}

for source_name, destination in categories.items():
    source = ROOT / source_name
    destination.mkdir(parents=True, exist_ok=True)

    copied = 0

    for image in source.glob("*"):
        if image.is_file() and image.suffix.lower() in [".jpg", ".jpeg", ".png"]:
            shutil.copy2(image, destination / image.name)
            copied += 1

    print(f"{source_name}: {copied} images copied")

print("\nPOTHOLE DATASET APPROVED FOR TRAINING")
