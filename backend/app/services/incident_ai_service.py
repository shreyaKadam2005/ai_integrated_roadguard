
from app.models import Incident, GovernmentComplaint
from app.services.gemini_service import generate_ai_response


def get_incident_context(db, incident_id: int):
    incident = (
        db.query(Incident)
        .filter(Incident.id == incident_id)
        .first()
    )

    if not incident:
        raise ValueError("Incident not found.")

    detections = incident.detection_results

    if not detections:
        raise ValueError(
            "No YOLO detections found. Run road damage detection first."
        )

    location = incident.location

    if location:
        location_details = {
            "address": location.address,
            "city": location.city,
            "state": location.state,
            "pincode": location.pincode,
            "latitude": location.latitude,
            "longitude": location.longitude
        }
    else:
        location_details = None

    detection_details = []

    for detection in detections:
        detection_details.append({
            "detected_class": detection.detected_class,
            "confidence_score": round(
                detection.confidence_score, 4
            ),
            "severity": detection.severity,
            "model_name": detection.model_name
        })

    return {
        "incident_id": incident.id,
        "incident_code": incident.incident_code,
        "hazard_type": incident.hazard_type,
        "description": incident.description,
        "current_severity": incident.severity,
        "status": incident.status,
        "location": location_details,
        "detections": detection_details
    }


def analyze_incident(db, incident_id: int):
    context = get_incident_context(db, incident_id)

    prompt = f"""
You are RoadGuard AI, an assistant for road safety.

Analyze the following incident using ONLY the supplied information.

INCIDENT INFORMATION:
{context}

Prepare the response using these headings:

1. Incident Summary
2. Detected Road Damage
3. Safety Risks
4. Suggested Severity (Low, Medium, High, or Critical)
5. Recommended Actions

Rules:
- Use only the supplied YOLO detections.
- Do not claim that you inspected the original image or video.
- Do not invent location details.
- Explain that the severity is an AI suggestion requiring human verification.
- If information is missing, clearly mention it.
- Use simple and professional language.
"""

    return generate_ai_response(prompt)


def generate_complaint_draft(db, incident_id: int):
    context = get_incident_context(db, incident_id)

    prompt = f"""
You are RoadGuard AI. Prepare a formal government road-damage
complaint using the following actual incident information.

INCIDENT INFORMATION:
{context}

Write a complaint containing:
- Subject
- Respected Sir/Madam
- Incident details
- Detected road damage
- Location details, only if available
- Safety concerns
- Request for inspection and necessary repair
- Thank you and closing

Important rules:
- Do not invent an authority name or government department.
- Do not invent a complaint reference number.
- Do not claim that the complaint has been submitted.
- Do not invent missing address or location information.
- Use only the supplied detections.
- Keep the language formal, clear and respectful.
- This is a draft for human review.
"""

    complaint_text = generate_ai_response(prompt)

    complaint = GovernmentComplaint(
        incident_id=incident_id,
        complaint_text=complaint_text,
        status="Complaint Drafted",
        submission_method="manual"
    )

    db.add(complaint)
    db.commit()
    db.refresh(complaint)

    return complaint
