
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Incident, MediaFile, DetectionResult
from app.services.road_detection import detect_image, detect_video

router = APIRouter(
    prefix="/api/detection",
    tags=["AI Road Detection"]
)

BACKEND_DIR = Path(__file__).resolve().parents[2]


def get_media_path(file_path: str):
    path = Path(file_path)

    if not path.is_absolute():
        path = BACKEND_DIR / path

    path = path.resolve()

    # Prevent paths from escaping the backend directory.
    if not path.is_relative_to(BACKEND_DIR.resolve()):
        raise ValueError("Invalid media file path.")

    if not path.is_file():
        raise FileNotFoundError("Uploaded media file not found.")

    return path


@router.post("/run/{media_id}")
def run_detection(media_id: int, confidence: float = 0.05, db: Session = Depends(get_db)):
    if not 0.05 <= confidence <= 0.95:
        raise HTTPException(
            status_code=400,
            detail="Confidence must be between 0.05 and 0.95."
        )

    media = db.query(MediaFile).filter(
        MediaFile.id == media_id
    ).first()

    if not media:
        raise HTTPException(
            status_code=404,
            detail="Media file not found."
        )

    incident = db.query(Incident).filter(
        Incident.id == media.incident_id
    ).first()

    if not incident:
        raise HTTPException(
            status_code=404,
            detail="Associated incident not found."
        )

    try:
        file_path = get_media_path(media.file_path)

        if media.file_type == "image":
            result = detect_image(
                str(file_path), confidence
            )

            detections = result["detections"]

        elif media.file_type == "video":
            result = detect_video(
                str(file_path), confidence
            )

            detections = result["detections"]

        else:
            raise HTTPException(
                status_code=400,
                detail="Unsupported media type."
            )

        saved_results = []

        for detection in detections:
            record = DetectionResult(
                incident_id=media.incident_id,
                detected_class=detection["class_name"],
                confidence_score=detection["confidence"],
                severity=None,
                bounding_box={
                    **detection["bounding_box"],
                    **(
                        {"frame_number": detection["frame_number"]}
                        if "frame_number" in detection else {}
                    )
                },
                model_name="road_damage_best.pt",
                model_version="RDD2022-YOLOv8"
            )

            db.add(record)
            db.flush()

            saved_results.append({
                "detection_id": record.id,
                "detected_class": record.detected_class,
                "confidence_score": record.confidence_score,
                "bounding_box": record.bounding_box
            })

        db.commit()

        return {
            "success": True,
            "message": "AI detection completed successfully.",
            "incident_id": media.incident_id,
            "media_id": media.id,
            "total_detections": len(saved_results),
            "results": saved_results,
            "processing_details": result
        }

    except HTTPException:
        db.rollback()
        raise

    except FileNotFoundError as error:
        db.rollback()
        raise HTTPException(status_code=404, detail=str(error))

    except ValueError as error:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(error))

    except Exception as error:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Detection failed: {str(error)}"
        )


@router.get("/incident/{incident_id}")
def get_detection_results(
    incident_id: int,
    db: Session = Depends(get_db)
):
    incident = db.query(Incident).filter(
        Incident.id == incident_id
    ).first()

    if not incident:
        raise HTTPException(
            status_code=404,
            detail="Incident not found."
        )

    records = db.query(DetectionResult).filter(
        DetectionResult.incident_id == incident_id
    ).order_by(DetectionResult.created_at.desc()).all()

    return {
        "incident_id": incident_id,
        "total_detections": len(records),
        "results": [
            {
                "id": record.id,
                "detected_class": record.detected_class,
                "confidence_score": record.confidence_score,
                "severity": record.severity,
                "bounding_box": record.bounding_box,
                "model_name": record.model_name,
                "model_version": record.model_version,
                "created_at": record.created_at
            }
            for record in records
        ]
    }
