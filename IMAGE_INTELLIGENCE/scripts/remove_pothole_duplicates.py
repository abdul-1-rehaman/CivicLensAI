from pathlib import Path
import shutil

root = Path("IMAGE_INTELLIGENCE/dataset_sources/pothole")

duplicate_files = [
    root / "potholes/220.jpg",
    root / "potholes/66.jpg",
    root / "normal/190.jpg",
    root / "normal/303.jpg",
    root / "normal/57.jpg",
]

quarantine = root / "duplicate_quarantine"
quarantine.mkdir(exist_ok=True)

for file in duplicate_files:
    if file.exists():
        shutil.move(str(file), str(quarantine / f"{file.parent.name}_{file.name}"))
        print("Moved:", file.name)

print("Duplicate quarantine completed.")