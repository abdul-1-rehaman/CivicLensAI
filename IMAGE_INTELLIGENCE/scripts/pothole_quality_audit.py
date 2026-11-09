
from pathlib import Path
from PIL import Image
import cv2
import numpy as np
import csv

ROOT = Path("IMAGE_INTELLIGENCE/dataset_sources/pothole")

FOLDERS = {
    "potholes": ROOT / "potholes",
    "normal": ROOT / "normal"
}

REPORT = ROOT / "pothole_quality_audit.csv"
REVIEW_DIR = ROOT / "quality_review"

# Thresholds for flagging images for manual review
MIN_WIDTH = 200
MIN_HEIGHT = 150
BLUR_THRESHOLD = 40
DARK_THRESHOLD = 35
BRIGHT_THRESHOLD = 235

results = []

for category, folder in FOLDERS.items():

    for path in folder.glob("*"):

        if not path.is_file():
            continue

        reasons = []

        try:
            with Image.open(path) as img:
                img.verify()

            with Image.open(path) as img:
                width, height = img.size
                img = img.convert("RGB")
                image = np.array(img)

            # Resolution check
            if width < MIN_WIDTH or height < MIN_HEIGHT:
                reasons.append("Low resolution")

            # Convert to grayscale
            gray = cv2.cvtColor(
                image, cv2.COLOR_RGB2GRAY
            )

            # Blur check
            blur_score = cv2.Laplacian(
                gray, cv2.CV_64F
            ).var()

            if blur_score < BLUR_THRESHOLD:
                reasons.append("Possibly blurry")

            # Brightness check
            brightness = float(np.mean(gray))

            if brightness < DARK_THRESHOLD:
                reasons.append("Too dark")

            elif brightness > BRIGHT_THRESHOLD:
                reasons.append("Possibly overexposed")

            status = "REVIEW" if reasons else "OK"

            results.append([
                category,
                path.name,
                width,
                height,
                round(blur_score, 2),
                round(brightness, 2),
                status,
                "; ".join(reasons)
            ])

        except Exception as error:
            results.append([
                category,
                path.name,
                0,
                0,
                0,
                0,
                "INVALID",
                str(error)
            ])

# Save audit report
with open(REPORT, "w", newline="", encoding="utf-8") as file:
    writer = csv.writer(file)

    writer.writerow([
        "Category",
        "Filename",
        "Width",
        "Height",
        "Blur Score",
        "Brightness",
        "Status",
        "Reason"
    ])

    writer.writerows(results)

# Summary
print("\n===== POTHOLE QUALITY AUDIT =====")

from collections import Counter

counts = Counter(row[6] for row in results)

print("Images inspected:", len(results))
print("Good images:", counts["OK"])
print("Images needing review:", counts["REVIEW"])
print("Invalid images:", counts["INVALID"])

print("\nReview reasons:")

reason_counts = Counter()

for row in results:
    if row[7]:
        for reason in row[7].split("; "):
            reason_counts[reason] += 1

for reason, count in reason_counts.items():
    print(f"{reason}: {count}")

print("\nReport saved:", REPORT)
print("No original images were deleted or moved.")
