
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Incident, DetectionResult, GovernmentComplaint
from app.services.gemini_service import generate_ai_response

router = APIRouter(
    prefix="/api/ai",
    tags=["Groq AI Assistant"]
)


def get_incident_data(incident_id: int, db: Session):
    # Find incident
    incident = db.query(Incident).filter(
        Incident.id == incident_id
    ).first()

    if not incident:
        raise HTTPException(
            status_code=404,
            detail="Incident not found."
        )

    # Find YOLO detection records
    detections = db.query(DetectionResult).filter(
        DetectionResult.incident_id == incident_id
    ).all()

    if not detections:
        raise HTTPException(
            status_code=400,
            detail="No YOLO detections found. Run road damage detection first."
        )

    location = incident.location

    location_data = {
        "address": location.address,
        "city": location.city,
        "state": location.state,
        "pincode": location.pincode,
        "latitude": location.latitude,
        "longitude": location.longitude
    }

    detection_data = []

    for detection in detections:
        detection_data.append({
            "detected_class": detection.detected_class,
            "confidence_score": detection.confidence_score,
            "severity": detection.severity,
            "model_name": detection.model_name
        })

    return incident, location_data, detection_data


@router.post("/analyze-incident/{incident_id}")
def analyze_incident(
    incident_id: int,
    db: Session = Depends(get_db)
):
    incident, location, detections = get_incident_data(
        incident_id, db
    )

    prompt = f"""
    Analyze this road damage incident using only the supplied data.

    INCIDENT INFORMATION:
    Incident code: {incident.incident_code}
    Hazard type: {incident.hazard_type}
    Description: {incident.description}
    Current severity: {incident.severity}
    Current status: {incident.status}

    LOCATION:
    {location}

    ACTUAL YOLO DETECTIONS:
    {detections}

    Give the response in these sections:

    1. Incident Summary
    2. Detected Road Damage
    3. Safety Risks
    4. Suggested Severity (Low, Medium, High, or Critical)
    5. Recommended Actions

    Important:
    - Use only the provided detection information.
    - Do not claim that unprovided hazards were detected.
    - Do not invent location or government information.
    - Severity is an AI suggestion and requires human verification.
    - If information is missing, clearly mention that.
    """

    try:
        answer = generate_ai_response(prompt)

        return {
            "success": True,
            "model": "Groq",
            "incident_id": incident.id,
            "incident_code": incident.incident_code,
            "current_severity": incident.severity,
            "ai_analysis": answer,
            "human_verification_required": True
        }

    except RuntimeError as error:
        raise HTTPException(
            status_code=502,
            detail=str(error)
        )


@router.post("/generate-complaint/{incident_id}")
def generate_complaint(
    incident_id: int,
    db: Session = Depends(get_db)
):
    incident, location, detections = get_incident_data(
        incident_id, db
    )

    prompt = f"""
    Create a formal government road damage complaint draft.

    INCIDENT CODE: {incident.incident_code}
    HAZARD TYPE: {incident.hazard_type}
    DESCRIPTION: {incident.description}
    SEVERITY: {incident.severity}

    LOCATION DETAILS:
    {location}

    ACTUAL YOLO DETECTIONS:
    {detections}

    Write a professional complaint containing:

    1. Subject
    2. Description of the road damage
    3. Exact available location details
    4. Safety concerns for road users
    5. Request for inspection and necessary repairs
    6. Polite closing

    Rules:
    - Do not invent a government department or official name.
    - Do not invent a complaint reference number.
    - Do not claim the complaint has been submitted.
    - Use only the supplied information.
    - If a detail is missing, do not make it up.
    """

    try:
        complaint_text = generate_ai_response(prompt)

        # Save the generated draft in the database
        complaint = GovernmentComplaint(
            incident_id=incident.id,
            complaint_text=complaint_text,
            status="Complaint Drafted",
            submission_method="manual"
        )

        db.add(complaint)
        db.commit()
        db.refresh(complaint)

        return {
            "success": True,
            "model": "Groq",
            "incident_id": incident.id,
            "complaint_id": complaint.id,
            "status": complaint.status,
            "complaint_text": complaint.complaint_text,
            "message": "Complaint draft generated and saved. It has not been submitted."
        }

    except RuntimeError as error:
        db.rollback()
        raise HTTPException(
            status_code=502,
            detail=str(error)
        )

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Could not save the complaint draft."
        )
