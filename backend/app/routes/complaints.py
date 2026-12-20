
from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    Incident,
    GovernmentComplaint,
    ComplaintUpdate
)

router = APIRouter(
    prefix="/api/complaints",
    tags=["Government Complaint Management"]
)

# Response deadline after actual submission
RESPONSE_DEADLINE_DAYS = 7


# -------------------------------
# REQUEST SCHEMAS
# -------------------------------

class ComplaintCreateRequest(BaseModel):
    incident_id: int
    authority_name: Optional[str] = None
    department: Optional[str] = None
    complaint_text: str = Field(min_length=10)
    official_portal_url: Optional[str] = None


class ComplaintSubmissionRequest(BaseModel):
    complaint_reference: str = Field(min_length=1)
    submission_method: str = "manual"
    remarks: Optional[str] = None


class ComplaintStatusRequest(BaseModel):
    new_status: str
    remarks: Optional[str] = None


ALLOWED_STATUSES = {
    "Complaint Drafted",
    "Submitted",
    "Acknowledged",
    "In Progress",
    "Resolved",
    "Rejected"
}


def is_overdue(complaint):
    if not complaint.due_date:
        return False

    if complaint.status in ["Resolved", "Rejected"]:
        return False

    return datetime.now() > complaint.due_date


def overdue_days(complaint):
    if not is_overdue(complaint):
        return 0

    return max(
        0,
        (datetime.now() - complaint.due_date).days
    )


# -------------------------------
# CREATE COMPLAINT DRAFT
# -------------------------------

@router.post("/")
def create_complaint(
    request: ComplaintCreateRequest,
    db: Session = Depends(get_db)
):
    incident = db.query(Incident).filter(
        Incident.id == request.incident_id
    ).first()

    if not incident:
        raise HTTPException(
            status_code=404,
            detail="Incident not found."
        )

    complaint = GovernmentComplaint(
        incident_id=request.incident_id,
        authority_name=request.authority_name,
        department=request.department,
        complaint_text=request.complaint_text,
        official_portal_url=request.official_portal_url,
        status="Complaint Drafted",
        submission_method="manual"
    )

    db.add(complaint)
    db.commit()
    db.refresh(complaint)

    return {
        "success": True,
        "message": "Complaint draft saved successfully.",
        "complaint_id": complaint.id,
        "incident_id": complaint.incident_id,
        "status": complaint.status
    }


# -------------------------------
# GET ALL COMPLAINTS
# -------------------------------

@router.get("/")
def get_all_complaints(
    db: Session = Depends(get_db)
):
    complaints = db.query(GovernmentComplaint).order_by(
        GovernmentComplaint.created_at.desc()
    ).all()

    return {
        "total_complaints": len(complaints),
        "complaints": [
            {
                "id": item.id,
                "incident_id": item.incident_id,
                "complaint_reference": item.complaint_reference,
                "authority_name": item.authority_name,
                "department": item.department,
                "complaint_text": item.complaint_text,
                "status": item.status,
                "submitted_at": item.submitted_at,
                "due_date": item.due_date,
                "is_overdue": is_overdue(item),
                "overdue_days": overdue_days(item),
                "submission_method": item.submission_method,
                "created_at": item.created_at
            }
            for item in complaints
        ]
    }


# -------------------------------
# GET OVERDUE COMPLAINTS
# -------------------------------

@router.get("/overdue")
def get_overdue_complaints(
    db: Session = Depends(get_db)
):
    complaints = db.query(GovernmentComplaint).filter(
        GovernmentComplaint.due_date.isnot(None),
        GovernmentComplaint.status.notin_(
            ["Resolved", "Rejected"]
        )
    ).order_by(
        GovernmentComplaint.due_date.asc()
    ).all()

    overdue = [
        {
            "id": item.id,
            "incident_id": item.incident_id,
            "complaint_reference": item.complaint_reference,
            "authority_name": item.authority_name,
            "department": item.department,
            "status": item.status,
            "submitted_at": item.submitted_at,
            "due_date": item.due_date,
            "overdue_days": overdue_days(item)
        }
        for item in complaints
        if is_overdue(item)
    ]

    return {
        "total_overdue": len(overdue),
        "complaints": overdue
    }


# -------------------------------
# GET SINGLE COMPLAINT
# -------------------------------

@router.get("/{complaint_id}")
def get_complaint(
    complaint_id: int,
    db: Session = Depends(get_db)
):
    complaint = db.query(GovernmentComplaint).filter(
        GovernmentComplaint.id == complaint_id
    ).first()

    if not complaint:
        raise HTTPException(
            status_code=404,
            detail="Complaint not found."
        )

    updates = db.query(ComplaintUpdate).filter(
        ComplaintUpdate.complaint_id == complaint_id
    ).order_by(ComplaintUpdate.created_at.asc()).all()

    return {
        "complaint": {
            "id": complaint.id,
            "incident_id": complaint.incident_id,
            "complaint_reference": complaint.complaint_reference,
            "authority_name": complaint.authority_name,
            "department": complaint.department,
            "complaint_text": complaint.complaint_text,
            "official_portal_url": complaint.official_portal_url,
            "status": complaint.status,
            "submitted_at": complaint.submitted_at,
            "acknowledged_at": complaint.acknowledged_at,
            "due_date": complaint.due_date,
            "is_overdue": is_overdue(complaint),
            "overdue_days": overdue_days(complaint),
            "proof_file_path": complaint.proof_file_path,
            "submission_method": complaint.submission_method,
            "created_at": complaint.created_at
        },
        "history": [
            {
                "id": update.id,
                "old_status": update.old_status,
                "new_status": update.new_status,
                "remarks": update.remarks,
                "created_at": update.created_at
            }
            for update in updates
        ]
    }


# -------------------------------
# RECORD ACTUAL SUBMISSION
# -------------------------------

@router.post("/{complaint_id}/submit")
def mark_complaint_submitted(
    complaint_id: int,
    request: ComplaintSubmissionRequest,
    db: Session = Depends(get_db)
):
    complaint = db.query(GovernmentComplaint).filter(
        GovernmentComplaint.id == complaint_id
    ).first()

    if not complaint:
        raise HTTPException(
            status_code=404,
            detail="Complaint not found."
        )

    if complaint.status != "Complaint Drafted":
        raise HTTPException(
            status_code=400,
            detail="Only a complaint draft can be marked as submitted."
        )

    old_status = complaint.status
    submitted_time = datetime.now()

    complaint.complaint_reference = request.complaint_reference
    complaint.submission_method = request.submission_method
    complaint.submitted_at = submitted_time

    # Automatically assign the response deadline
    complaint.due_date = submitted_time + timedelta(
        days=RESPONSE_DEADLINE_DAYS
    )

    complaint.status = "Submitted"

    update = ComplaintUpdate(
        complaint_id=complaint.id,
        old_status=old_status,
        new_status="Submitted",
        remarks=request.remarks or "Citizen confirmed submission."
    )

    db.add(update)
    db.commit()
    db.refresh(complaint)

    return {
        "success": True,
        "message": "Complaint submission recorded.",
        "complaint_id": complaint.id,
        "complaint_reference": complaint.complaint_reference,
        "status": complaint.status,
        "submitted_at": complaint.submitted_at,
        "due_date": complaint.due_date,
        "response_deadline_days": RESPONSE_DEADLINE_DAYS
    }


# -------------------------------
# GENERATE ESCALATION NOTICE
# -------------------------------

@router.post("/{complaint_id}/escalate")
def escalate_complaint(
    complaint_id: int,
    db: Session = Depends(get_db)
):
    complaint = db.query(GovernmentComplaint).filter(
        GovernmentComplaint.id == complaint_id
    ).first()

    if not complaint:
        raise HTTPException(
            status_code=404,
            detail="Complaint not found."
        )

    if not is_overdue(complaint):
        raise HTTPException(
            status_code=400,
            detail="This complaint is not overdue."
        )

    # Prevent duplicate escalation notices
    existing_escalation = db.query(ComplaintUpdate).filter(
        ComplaintUpdate.complaint_id == complaint_id,
        ComplaintUpdate.remarks.like("ESCALATION:%")
    ).first()

    if existing_escalation:
        raise HTTPException(
            status_code=400,
            detail="An escalation notice has already been generated."
        )

    notice = f"""
ESCALATION NOTICE

To: {complaint.authority_name or "Concerned Government Authority"}
Department: {complaint.department or "Road Maintenance Department"}

Subject: Escalation of Pending Road Complaint

Complaint ID: {complaint.id}
Incident ID: {complaint.incident_id}
Reference Number: {complaint.complaint_reference or "Not available"}

Original Submission Date: {complaint.submitted_at}
Response Deadline: {complaint.due_date}

Current Status: {complaint.status}
Overdue Days: {overdue_days(complaint)}

This complaint remains unresolved beyond its assigned response deadline.

We request the concerned department to review this complaint
and take appropriate action as soon as possible.

Regards,
RoadGuard AI
Road Safety Reporting System
""".strip()

    history_entry = ComplaintUpdate(
        complaint_id=complaint.id,
        old_status=complaint.status,
        new_status=complaint.status,
        remarks=f"ESCALATION: {notice}"
    )

    db.add(history_entry)
    db.commit()

    return {
        "success": True,
        "message": "Escalation notice generated and saved.",
        "complaint_id": complaint.id,
        "overdue_days": overdue_days(complaint),
        "escalation_notice": notice
    }


# -------------------------------
# UPDATE COMPLAINT STATUS
# -------------------------------

@router.patch("/{complaint_id}/status")
def update_complaint_status(
    complaint_id: int,
    request: ComplaintStatusRequest,
    db: Session = Depends(get_db)
):
    complaint = db.query(GovernmentComplaint).filter(
        GovernmentComplaint.id == complaint_id
    ).first()

    if not complaint:
        raise HTTPException(
            status_code=404,
            detail="Complaint not found."
        )

    if request.new_status not in ALLOWED_STATUSES:
        raise HTTPException(
            status_code=400,
            detail="Invalid complaint status."
        )

    if request.new_status == "Submitted":
        raise HTTPException(
            status_code=400,
            detail="Use the submission endpoint to record submission."
        )

    old_status = complaint.status

    if old_status == request.new_status:
        raise HTTPException(
            status_code=400,
            detail="Complaint already has this status."
        )

    complaint.status = request.new_status

    if request.new_status == "Acknowledged":
        complaint.acknowledged_at = datetime.now()

    update = ComplaintUpdate(
        complaint_id=complaint.id,
        old_status=old_status,
        new_status=request.new_status,
        remarks=request.remarks
    )

    db.add(update)
    db.commit()
    db.refresh(complaint)

    return {
        "success": True,
        "message": "Complaint status updated successfully.",
        "complaint_id": complaint.id,
        "old_status": old_status,
        "new_status": complaint.status
    }
