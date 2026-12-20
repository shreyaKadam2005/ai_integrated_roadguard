
from pathlib import Path
from ultralytics import YOLO
import cv2
import time

BACKEND_DIR = Path(__file__).resolve().parents[2]
MODEL_PATH = BACKEND_DIR / "models" / "road_damage_best.pt"

model = None


def load_model():
    global model

    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Model not found: {MODEL_PATH}"
        )

    if model is None:
        model = YOLO(str(MODEL_PATH))

    return model


def detect_image(image_path: str, confidence: float = 0.25):
    detector = load_model()

    start_time = time.time()

    results = detector.predict(
        source=image_path,
        conf=confidence,
        imgsz=640,
        verbose=False
    )

    result = results[0]
    detections = []

    for box in result.boxes:
        class_id = int(box.cls[0].item())
        score = float(box.conf[0].item())

        x1, y1, x2, y2 = [
            round(float(value), 2)
            for value in box.xyxy[0].tolist()
        ]

        class_name = detector.names.get(
            class_id, f"Class {class_id}"
        )

        detections.append({
            "class_id": class_id,
            "class_name": str(class_name),
            "confidence": round(score, 4),
            "bounding_box": {
                "x1": x1,
                "y1": y1,
                "x2": x2,
                "y2": y2
            }
        })

    output_dir = BACKEND_DIR / "uploads" / "detections"
    output_dir.mkdir(parents=True, exist_ok=True)

    annotated_path = output_dir / (
        Path(image_path).stem + "_detected.jpg"
    )

    if not cv2.imwrite(
        str(annotated_path),
        result.plot()
    ):
        raise ValueError("Could not save annotated image.")

    return {
        "total_detections": len(detections),
        "detections": detections,
        "annotated_image": str(annotated_path),
        "inference_time_seconds": round(
            time.time() - start_time, 3
        )
    }


def detect_video(video_path: str, confidence: float = 0.25):
    detector = load_model()

    video = cv2.VideoCapture(video_path)

    if not video.isOpened():
        raise ValueError("Unable to open video.")

    try:
        total_frames = int(
            video.get(cv2.CAP_PROP_FRAME_COUNT)
        )

        if total_frames <= 0:
            raise ValueError("Video has no readable frames.")

        sample_count = min(5, total_frames)

        positions = [
            int(i * (total_frames - 1) /
                max(sample_count - 1, 1))
            for i in range(sample_count)
        ]

        output_dir = BACKEND_DIR / "uploads" / "detections"
        output_dir.mkdir(parents=True, exist_ok=True)

        all_detections = []
        processed_frames = []

        for frame_number in positions:
            video.set(cv2.CAP_PROP_POS_FRAMES, frame_number)

            success, frame = video.read()

            if not success:
                continue

            results = detector.predict(
                source=frame,
                conf=confidence,
                imgsz=640,
                verbose=False
            )

            result = results[0]

            frame_detections = []

            for box in result.boxes:
                class_id = int(box.cls[0].item())
                score = float(box.conf[0].item())

                x1, y1, x2, y2 = [
                    round(float(value), 2)
                    for value in box.xyxy[0].tolist()
                ]

                class_name = detector.names.get(
                    class_id, f"Class {class_id}"
                )

                detection = {
                    "class_id": class_id,
                    "class_name": str(class_name),
                    "confidence": round(score, 4),
                    "bounding_box": {
                        "x1": x1,
                        "y1": y1,
                        "x2": x2,
                        "y2": y2
                    },
                    "frame_number": frame_number
                }

                frame_detections.append(detection)
                all_detections.append(detection)

            annotated_path = output_dir / (
                f"{Path(video_path).stem}_frame_{frame_number}.jpg"
            )

            cv2.imwrite(
                str(annotated_path),
                result.plot()
            )

            processed_frames.append({
                "frame_number": frame_number,
                "detections": frame_detections,
                "annotated_image": str(annotated_path)
            })

        return {
            "total_frames_in_video": total_frames,
            "processed_frames": len(processed_frames),
            "total_detections": len(all_detections),
            "detections": all_detections,
            "frames": processed_frames
        }

    finally:
        video.release()
