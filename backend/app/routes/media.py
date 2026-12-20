
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Incident, MediaFile
from app.services.media_processing import process_media


router = APIRouter(
    prefix="/api/media",
    tags=["Media Upload and Processing"]
)

BACKEND_DIR = Path(__file__).resolve().parents[2]
UPLOAD_DIR = BACKEND_DIR / "uploads"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

MAX_FILE_SIZE = 100 * 1024 * 1024  # 100 MB

ALLOWED_FILES = {
    ".jpg": ("image", "image/jpeg"),
    ".jpeg": ("image", "image/jpeg"),
    ".png": ("image", "image/png"),
    ".webp": ("image", "image/webp"),
    ".mp4": ("video", "video/mp4"),
    ".avi": ("video", "video/x-msvideo"),
    ".mov": ("video", "video/quicktime"),
    ".mkv": ("video", "video/x-matroska")
}


@router.post("/upload/{incident_id}")
async def upload_media(
    incident_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    saved_path = None

    try:
        # 1. Check incident
        incident = db.query(Incident).filter(
            Incident.id == incident_id
        ).first()

        if not incident:
            raise HTTPException(
                status_code=404,
                detail="Incident not found."
            )

        # 2. Validate extension
        original_name = Path(file.filename or "").name
        extension = Path(original_name).suffix.lower()

        if extension not in ALLOWED_FILES:
            raise HTTPException(
                status_code=400,
                detail="Unsupported file extension."
            )

        media_type, expected_mime = ALLOWED_FILES[extension]

        # 3. Validate MIME type
        if file.content_type != expected_mime:
            raise HTTPException(
                status_code=400,
                detail="File MIME type does not match its extension."
            )

        # 4. Generate safe filename
        safe_filename = f"{uuid.uuid4().hex}{extension}"
        saved_path = UPLOAD_DIR / safe_filename

        # 5. Save file with size validation
        file_size = 0

        with saved_path.open("wb") as output:
            while True:
                chunk = await file.read(1024 * 1024)

                if not chunk:
                    break

                file_size += len(chunk)

                if file_size > MAX_FILE_SIZE:
                    raise HTTPException(
                        status_code=413,
                        detail="Maximum upload size is 100 MB."
                    )

                output.write(chunk)

        if file_size == 0:
            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty."
            )

        # 6. Process using OpenCV
        processing_info = process_media(
            str(saved_path),
            media_type
        )

        # 7. Save media information in MySQL
        media_record = MediaFile(
            incident_id=incident_id,
            file_name=original_name,
            file_path=str(saved_path.relative_to(BACKEND_DIR)),
            file_type=media_type,
            file_size=file_size,
            media_purpose="original"
        )

        db.add(media_record)
        db.commit()
        db.refresh(media_record)

        return {
            "status": "success",
            "message": "Media uploaded and processed successfully.",
            "media_id": media_record.id,
            "incident_id": incident_id,
            "file_name": original_name,
            "file_type": media_type,
            "file_size": file_size,
            "processing": processing_info,
            "detection_status": "Not performed - Phase 3"
        }

    except HTTPException:
        if saved_path and saved_path.exists():
            saved_path.unlink(missing_ok=True)
        raise

    except ValueError as error:
        db.rollback()

        if saved_path and saved_path.exists():
            saved_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

    except Exception:
        db.rollback()

        if saved_path and saved_path.exists():
            saved_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=500,
            detail="Media processing failed. Check backend logs."
        )

    finally:
        await file.close()


@router.get("/incident/{incident_id}")
def get_incident_media(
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

    media = db.query(MediaFile).filter(
        MediaFile.incident_id == incident_id
    ).order_by(MediaFile.uploaded_at.desc()).all()

    return {
        "incident_id": incident_id,
        "total_files": len(media),
        "media": [
            {
                "id": item.id,
                "file_name": item.file_name,
                "file_path": item.file_path,
                "file_type": item.file_type,
                "file_size": item.file_size,
                "media_purpose": item.media_purpose,
                "uploaded_at": item.uploaded_at
            }
            for item in media
        ]
    }
