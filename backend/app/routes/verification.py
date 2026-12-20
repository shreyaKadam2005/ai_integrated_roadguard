
import uuid
from pathlib import Path

import cv2

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile
)
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Incident, MediaFile, IncidentVerification


router = APIRouter(
    prefix="/api/verification",
    tags=["Before and After Verification"]
)

BACKEND_DIR = Path(__file__).resolve().parents[2]
UPLOAD_DIR = BACKEND_DIR / "uploads"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

MAX_FILE_SIZE = 100 * 1024 * 1024

ALLOWED_IMAGES = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp"
}


# ========================================
# REQUEST MODELS
# ========================================

class CitizenResponse(BaseModel):
    fixed: bool
    remarks: str | None = None


class AdminReview(BaseModel):
    approved: bool
    remarks: str | None = None


# ========================================
# IMAGE COMPARISON
# ========================================

def compare_images(before_path: Path, after_path: Path):

    before = cv2.imread(str(before_path))
    after = cv2.imread(str(after_path))

    if before is None or after is None:
        raise ValueError("Could not read one or both images.")

    # Resize both images to the same dimensions.
    before = cv2.resize(before, (640, 480))
    after = cv2.resize(after, (640, 480))

    # Convert images to grayscale.
    before_gray = cv2.cvtColor(
        before,
        cv2.COLOR_BGR2GRAY
    )

    after_gray = cv2.cvtColor(
        after,
        cv2.COLOR_BGR2GRAY
    )

    # Calculate average pixel difference.
    difference = cv2.absdiff(
        before_gray,
        after_gray
    )

    average_difference = float(difference.mean())

    similarity = max(
        0.0,
        min(100.0, 100.0 - (average_difference / 255.0 * 100.0))
    )

    return round(similarity, 2)


# ========================================
# UPLOAD AFTER-REPAIR IMAGE
# ========================================

@router.post("/{incident_id}/upload-after")
async def upload_after_repair(
    incident_id: int,
    before_media_id: int = Form(...),
    file: UploadFile = File(...),
    remarks: str = Form(""),
    db: Session = Depends(get_db)
):

    saved_path = None

    try:

        # 1. Check incident.
        incident = db.query(Incident).filter(
            Incident.id == incident_id
        ).first()

        if not incident:
            raise HTTPException(
                status_code=404,
                detail="Incident not found."
            )

        if incident.is_resolved:
            raise HTTPException(
                status_code=400,
                detail="This incident is already resolved."
            )

        # 2. Check original media.
        before_media = db.query(MediaFile).filter(
            MediaFile.id == before_media_id,
            MediaFile.incident_id == incident_id,
            MediaFile.media_purpose == "original",
            MediaFile.file_type == "image"
        ).first()

        if not before_media:
            raise HTTPException(
                status_code=400,
                detail="A valid original incident image was not found."
            )

        before_path = BACKEND_DIR / before_media.file_path

        if not before_path.exists():
            raise HTTPException(
                status_code=404,
                detail="Original image file is missing."
            )

        # 3. Validate uploaded image.
        original_name = Path(file.filename or "").name
        extension = Path(original_name).suffix.lower()

        if extension not in ALLOWED_IMAGES:
            raise HTTPException(
                status_code=400,
                detail="Only JPG, JPEG, PNG and WEBP images are allowed."
            )

        if file.content_type != ALLOWED_IMAGES[extension]:
            raise HTTPException(
                status_code=400,
                detail="Image MIME type does not match its extension."
            )

        # 4. Save after-repair image.
        safe_filename = f"{uuid.uuid4().hex}{extension}"
        saved_path = UPLOAD_DIR / safe_filename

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
                detail="Uploaded image is empty."
            )

        # 5. Compare before and after images.
        similarity_score = compare_images(
            before_path,
            saved_path
        )

        # 6. Save after-repair media.
        after_media = MediaFile(
            incident_id=incident_id,
            file_name=original_name,
            file_path=str(saved_path.relative_to(BACKEND_DIR)),
            file_type="image",
            file_size=file_size,
            media_purpose="repair_after"
        )

        db.add(after_media)

        # 7. Save verification record.
        verification = IncidentVerification(
            incident_id=incident_id,
            verification_type="before_after",
            verification_status="Awaiting Citizen Confirmation",
            before_image_path=before_media.file_path,
            after_image_path=str(
                saved_path.relative_to(BACKEND_DIR)
            ),
            similarity_score=similarity_score,
            remarks=remarks
        )

        db.add(verification)

        db.commit()
        db.refresh(verification)
        db.refresh(after_media)

        return {
            "status": "success",
            "message": "After-repair image uploaded and compared.",
            "verification_id": verification.id,
            "incident_id": incident_id,
            "before_image": f"/uploads/{Path(before_media.file_path).name}",
            "after_image": f"/uploads/{safe_filename}",
            "similarity_score": similarity_score,
            "verification_status": verification.verification_status,
            "note": (
                "This score measures visual similarity only. "
                "It does not prove that the road has been repaired."
            )
        }

    except HTTPException:
        db.rollback()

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
            detail="Verification upload failed. Check backend logs."
        )

    finally:
        await file.close()


# ========================================
# GET VERIFICATION HISTORY
# ========================================

@router.get("/incident/{incident_id}")
def get_verification_history(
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

    records = db.query(IncidentVerification).filter(
        IncidentVerification.incident_id == incident_id
    ).order_by(
        IncidentVerification.created_at.desc()
    ).all()

    return {
        "incident_id": incident_id,
        "total_verifications": len(records),
        "verifications": [
            {
                "id": item.id,
                "verification_type": item.verification_type,
                "verification_status": item.verification_status,
                "before_image": (
                    f"/uploads/{Path(item.before_image_path).name}"
                    if item.before_image_path else None
                ),
                "after_image": (
                    f"/uploads/{Path(item.after_image_path).name}"
                    if item.after_image_path else None
                ),
                "similarity_score": item.similarity_score,
                "remarks": item.remarks,
                "created_at": item.created_at
            }
            for item in records
        ]
    }


# ========================================
# CITIZEN CONFIRMATION
# ========================================

@router.post("/{verification_id}/citizen-response")
def citizen_response(
    verification_id: int,
    data: CitizenResponse,
    db: Session = Depends(get_db)
):

    verification = db.query(IncidentVerification).filter(
        IncidentVerification.id == verification_id
    ).first()

    if not verification:
        raise HTTPException(
            status_code=404,
            detail="Verification record not found."
        )

    if verification.verification_status in [
        "Verified Repaired",
        "Repair Not Verified"
    ]:
        raise HTTPException(
            status_code=400,
            detail="This verification has already been reviewed."
        )

    if data.fixed:
        verification.verification_status = "Citizen Confirmed Fixed"
    else:
        verification.verification_status = "Citizen Reports Not Fixed"

    if data.remarks:
        verification.remarks = (
            f"{verification.remarks or ''}\n"
            f"Citizen remarks: {data.remarks}"
        ).strip()

    db.commit()
    db.refresh(verification)

    return {
        "status": "success",
        "verification_id": verification.id,
        "verification_status": verification.verification_status,
        "message": "Citizen response saved. Admin review is still required."
    }


# ========================================
# ADMIN REVIEW
# ========================================

@router.post("/{verification_id}/admin-review")
def admin_review(
    verification_id: int,
    data: AdminReview,
    db: Session = Depends(get_db)
):

    verification = db.query(IncidentVerification).filter(
        IncidentVerification.id == verification_id
    ).first()

    if not verification:
        raise HTTPException(
            status_code=404,
            detail="Verification record not found."
        )

    if verification.verification_status != "Citizen Confirmed Fixed":
        raise HTTPException(
            status_code=400,
            detail=(
                "Citizen must confirm the repair before "
                "admin approval."
            )
        )

    incident = db.query(Incident).filter(
        Incident.id == verification.incident_id
    ).first()

    if not incident:
        raise HTTPException(
            status_code=404,
            detail="Related incident not found."
        )

    if data.approved:

        verification.verification_status = "Verified Repaired"

        incident.is_resolved = True
        incident.status = "Resolved"

        message = "Repair approved. Incident marked as resolved."

    else:

        verification.verification_status = "Repair Not Verified"

        incident.is_resolved = False
        incident.status = "In Progress"

        message = "Repair was not approved. Incident remains unresolved."

    if data.remarks:
        verification.remarks = (
            f"{verification.remarks or ''}\n"
            f"Admin review: {data.remarks}"
        ).strip()

    db.commit()
    db.refresh(verification)
    db.refresh(incident)

    return {
        "status": "success",
        "verification_id": verification.id,
        "verification_status": verification.verification_status,
        "incident_status": incident.status,
        "is_resolved": incident.is_resolved,
        "message": message
    }
