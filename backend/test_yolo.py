
from pathlib import Path
from ultralytics import YOLO
import cv2

BASE_DIR = Path(__file__).resolve().parent

MODEL_PATH = BASE_DIR / "models" / "road_damage_best.pt"

IMAGE_PATH = (
    BASE_DIR
    / "uploads"
    / "4aaab23d50174391af19da47923990e5.jpeg"
)

OUTPUT_DIR = BASE_DIR / "uploads" / "yolo_tests"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

print("Loading YOLO model...")

model = YOLO(str(MODEL_PATH))

image = cv2.imread(str(IMAGE_PATH))

if image is None:
    raise FileNotFoundError(f"Cannot read image: {IMAGE_PATH}")

print("\nImage loaded successfully.")
print("Image dimensions:", image.shape)
print("Model classes:", model.names)

for confidence in [0.01, 0.05, 0.10, 0.25, 0.40]:

    print(f"\nTesting confidence: {confidence}")

    results = model.predict(
        source=image,
        conf=confidence,
        imgsz=640,
        verbose=False
    )

    result = results[0]

    print("Detections:", len(result.boxes))

    for box in result.boxes:
        class_id = int(box.cls[0].item())
        score = float(box.conf[0].item())

        print(
            "Class:", model.names[class_id],
            "| Confidence:", round(score, 4)
        )

    output_path = OUTPUT_DIR / f"result_{confidence}.jpg"

    cv2.imwrite(str(output_path), result.plot())

    print("Saved:", output_path)

print("\nYOLO TEST COMPLETED")
