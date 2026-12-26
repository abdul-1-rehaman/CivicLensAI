
from pathlib import Path
import json
import io

import numpy as np
import tensorflow as tf
from PIL import Image, UnidentifiedImageError
from flask import Flask, request, jsonify

# ==========================================
# PATHS AND CONFIGURATION
# ==========================================

ROOT = Path(__file__).resolve().parent
MODEL_PATH = ROOT / "models" / "civicresolve_mobilenetv3_11class.keras"
CLASSES_PATH = ROOT / "models" / "class_names_11class.json"

IMAGE_SIZE = (224, 224)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

# ==========================================
# LOAD MODEL ONCE
# ==========================================

print("Loading CivicResolve AI model...")

model = tf.keras.models.load_model(
    MODEL_PATH,
    compile=False
)

with open(CLASSES_PATH, "r", encoding="utf-8") as file:
    class_names = json.load(file)

if len(class_names) != model.output_shape[-1]:
    raise ValueError("Model output and class mapping do not match.")

print("Model loaded successfully!")
print("Classes:", class_names)


# ==========================================
# IMAGE PREPROCESSING
# ==========================================

def preprocess_image(file_bytes):
    image = Image.open(io.BytesIO(file_bytes))
    image = image.convert("RGB")
    image = image.resize(IMAGE_SIZE)

    image_array = np.asarray(image, dtype=np.float32)
    image_array = np.expand_dims(image_array, axis=0)

    return image_array


# ==========================================
# HEALTH CHECK
# ==========================================

@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "running",
        "model": "MobileNetV3Small",
        "classes": len(class_names)
    })


# ==========================================
# IMAGE PREDICTION
# ==========================================

@app.route("/predict", methods=["POST"])
def predict():

    if "image" not in request.files:
        return jsonify({
            "error": "No image uploaded."
        }), 400

    uploaded_file = request.files["image"]

    if not uploaded_file.filename:
        return jsonify({
            "error": "Empty filename."
        }), 400

    try:
        image_bytes = uploaded_file.read()

        image_array = preprocess_image(image_bytes)

        predictions = model.predict(
            image_array,
            verbose=0
        )[0]


        predicted_index = int(np.argmax(predictions))
        confidence = float(predictions[predicted_index])

        predicted_category = class_names[predicted_index]

        # Reject images classified as non-civic
        if predicted_category == "Not_Civic_Issue":
            return jsonify({
                "success": False,
                "rejected": True,
                "category": "Not_Civic_Issue",
                "error": "This image does not appear to show a civic issue. Please upload a relevant image.",
                "confidence": round(confidence * 100, 2)
            }), 200

        return jsonify({
            "success": True,
            "category": predicted_category,
            "confidence": round(confidence * 100, 2)
        })


    except (UnidentifiedImageError, OSError, ValueError):
        return jsonify({
            "error": "Invalid or unsupported image."
        }), 400

    except Exception:
        app.logger.exception("Prediction failed")
        return jsonify({
            "error": "Prediction service failed."
        }), 500


# ==========================================
# START SERVICE
# ==========================================

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5001,
        debug=False
    )
